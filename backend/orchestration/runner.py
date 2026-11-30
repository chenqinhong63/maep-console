"""Execute a task through the LangGraph pipeline and persist results."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.agents.registry import registry
from backend.database.models import Agent, AgentMessage, AgentRun, Subtask, Task
from backend.monitoring.langfuse_adapter import get_langfuse_adapter
from backend.monitoring.service import MonitoringService
from backend.orchestration.checkpointer import open_checkpointer
from backend.orchestration.context import knowledge_tool_var, memory_tool_var
from backend.orchestration.graph import build_graph
from backend.services.audit import write_audit
from backend.tools.knowledge_tool import KnowledgeTool
from backend.tools.memory_tool import MemoryTool


def _agent_id_by_role(db: Session, organization_id: UUID, role_key: str) -> UUID | None:
    return db.scalar(
        select(Agent.id).where(
            Agent.organization_id == organization_id, Agent.role_key == role_key
        )
    )


def _record_run(
    db: Session,
    *,
    task: Task,
    subtask: Subtask | None,
    role: str,
    status: str,
    output: dict[str, Any] | None = None,
    error: str | None = None,
    trace: dict[str, Any] | None = None,
    adapter: Any | None = None,
) -> AgentRun:
    agent_id = _agent_id_by_role(db, task.organization_id, role)
    if agent_id is None:
        agent = Agent(
            organization_id=task.organization_id,
            name=role.title(),
            role_key=role,
            status="idle",
            enabled=True,
        )
        db.add(agent)
        db.flush()
        agent_id = agent.id

    metrics: dict[str, Any] = {"role": role}
    langfuse_trace_id = None
    if trace is not None and adapter is not None:
        span = adapter.add_span(
            trace,
            name=f"agent:{role}",
            input_payload={"goal": task.goal, "title": task.title, "role": role},
            output_payload=output or ({"error": error} if error else {}),
            status="ok" if status == "COMPLETED" else "error",
        )
        metrics.update(
            {
                "token_usage": span.get("token_usage"),
                "cost_usd": span.get("cost_usd"),
                "model": span.get("model"),
                "observability_mode": trace.get("mode"),
            }
        )
        langfuse_trace_id = trace.get("trace_id")

    run = AgentRun(
        task_id=task.id,
        subtask_id=subtask.id if subtask else None,
        agent_id=agent_id,
        status=status,
        metrics=metrics,
        langfuse_trace_id=langfuse_trace_id,
        error=error,
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    db.add(run)
    db.flush()
    db.add(
        AgentMessage(
            agent_run_id=run.id,
            role="assistant",
            content=output or ({"error": error} if error else {}),
        )
    )
    return run


def run_task(
    db: Session,
    *,
    task_id: UUID,
    actor_user_id: UUID | None = None,
    locale: str = "zh-CN",
    resume: bool = False,
) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise ValueError("任务不存在")
    if task.status == "CANCELLED":
        raise ValueError("任务已取消")
    if task.status == "COMPLETED" and not resume:
        return task

    task.status = "RUNNING"
    task.started_at = task.started_at or datetime.now(UTC)
    task.error = None
    db.flush()

    initial: dict[str, Any] = {
        "task_id": str(task.id),
        "organization_id": str(task.organization_id),
        "project_id": str(task.project_id),
        "title": task.title,
        "goal": task.goal,
        "locale": locale,
        "cancel_requested": False,
        "status": "RUNNING",
    }

    adapter = get_langfuse_adapter()
    monitoring = MonitoringService(db, adapter=adapter)
    trace = adapter.start_task_trace(
        name=f"task:{task.title}",
        task_id=str(task.id),
        organization_id=str(task.organization_id),
        metadata={"locale": locale},
    )

    mem_token = memory_tool_var.set(MemoryTool(db))
    know_token = knowledge_tool_var.set(KnowledgeTool(db))
    try:
        with open_checkpointer() as checkpointer:
            app = build_graph(checkpointer=checkpointer)
            config = {"configurable": {"thread_id": str(task.id)}}
            if resume:
                result = app.invoke(None, config=config)
            else:
                result = app.invoke(initial, config=config)
    finally:
        knowledge_tool_var.reset(know_token)
        memory_tool_var.reset(mem_token)

    plan = result.get("plan") or {}
    for idx, item in enumerate(plan.get("subtasks") or []):
        role = item.get("role") or "research"
        name = item.get("name") or f"子任务-{idx + 1}"
        assigned = _agent_id_by_role(db, task.organization_id, role)
        sub = Subtask(
            task_id=task.id,
            assigned_agent_id=assigned,
            name=name,
            status="COMPLETED" if result.get("status") == "COMPLETED" else "FAILED",
            priority=int(item.get("priority") or 0),
            depends_on=item.get("depends_on") or [],
            input={"role": role},
            output=(result.get("worker_outputs") or {}).get(name),
        )
        db.add(sub)
        db.flush()
        _record_run(
            db,
            task=task,
            subtask=sub,
            role=role,
            status="COMPLETED" if sub.output else "FAILED",
            output=sub.output,
            trace=trace,
            adapter=adapter,
        )

    if result.get("manager_output"):
        _record_run(
            db,
            task=task,
            subtask=None,
            role="manager",
            status="COMPLETED",
            output=result["manager_output"],
            trace=trace,
            adapter=adapter,
        )
    if result.get("review"):
        _record_run(
            db,
            task=task,
            subtask=None,
            role="reviewer",
            status="COMPLETED",
            output=result["review"],
            trace=trace,
            adapter=adapter,
        )
    if result.get("report"):
        _record_run(
            db,
            task=task,
            subtask=None,
            role="reporter",
            status="COMPLETED",
            output=result["report"],
            trace=trace,
            adapter=adapter,
        )

    final_status = result.get("status") or "FAILED"
    if final_status not in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_APPROVAL", "RUNNING"}:
        final_status = "FAILED"

    # Basic eval hook: quality proxy from review score when available.
    review = result.get("review") or {}
    if "score" in review:
        adapter.score(
            trace,
            name="review_quality",
            value=float(review.get("score") or 0),
            comment="自动评测：审核节点分数",
        )
    adapter.score(
        trace,
        name="task_success",
        value=1.0 if final_status == "COMPLETED" else 0.0,
        comment=f"任务终态={final_status}",
    )

    task.status = final_status
    task.plan = plan
    task.result = {
        "manager": result.get("manager_output"),
        "workers": result.get("worker_outputs"),
        "review": result.get("review"),
        "report": result.get("report"),
        "mode": "mock" if "manager" in registry.list_roles() else "unknown",
        "observability": {
            "trace_id": trace.get("trace_id"),
            "adapter_mode": trace.get("mode"),
            "span_count": len(trace.get("spans") or []),
        },
    }
    task.error = result.get("error")
    if final_status in {"COMPLETED", "FAILED", "CANCELLED"}:
        task.finished_at = datetime.now(UTC)

    monitoring.persist_trace(
        organization_id=task.organization_id,
        task_id=task.id,
        agent_run_id=None,
        trace=trace,
        name=f"task:{task.title}",
        status="ok" if final_status == "COMPLETED" else "error",
        input_payload={"goal": task.goal, "title": task.title},
        output_payload={"status": final_status, "report": result.get("report")},
    )
    adapter.flush()

    write_audit(
        db,
        organization_id=task.organization_id,
        actor_user_id=actor_user_id,
        action="run",
        resource_type="task",
        resource_id=task.id,
        detail={"status": task.status, "trace_id": trace.get("trace_id")},
    )
    db.commit()
    db.refresh(task)
    return task


def cancel_task(db: Session, *, task_id: UUID, actor_user_id: UUID | None = None) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise ValueError("任务不存在")
    if task.status in {"COMPLETED", "CANCELLED"}:
        return task
    task.status = "CANCELLED"
    task.finished_at = datetime.now(UTC)
    task.error = "用户取消"
    write_audit(
        db,
        organization_id=task.organization_id,
        actor_user_id=actor_user_id,
        action="cancel",
        resource_type="task",
        resource_id=task.id,
        detail={},
    )
    db.commit()
    db.refresh(task)
    return task
