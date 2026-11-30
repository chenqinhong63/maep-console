"""Execute a task through the LangGraph pipeline and persist results."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.agents.registry import registry
from backend.config import get_settings
from backend.database.models import Agent, AgentMessage, AgentRun, Approval, Subtask, Task
from backend.monitoring.langfuse_adapter import get_langfuse_adapter
from backend.monitoring.service import MonitoringService
from backend.orchestration.checkpointer import open_checkpointer
from backend.orchestration.context import knowledge_tool_var, memory_tool_var
from backend.orchestration.graph import build_graph
from backend.services.approvals import request_approval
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


def _task_retry_count(task: Task) -> int:
    result = task.result or {}
    recovery = result.get("recovery") if isinstance(result, dict) else None
    if isinstance(recovery, dict):
        return int(recovery.get("retry_count") or 0)
    return 0


def _needs_approval(task: Task) -> bool:
    plan = task.plan or {}
    return bool(plan.get("require_approval"))


def _has_approved_run(db: Session, task_id: UUID) -> bool:
    row = db.scalar(
        select(Approval).where(
            Approval.task_id == task_id,
            Approval.action == "run_pipeline",
            Approval.status == "approved",
        )
    )
    return row is not None


def _pending_approval(db: Session, task_id: UUID) -> Approval | None:
    return db.scalar(
        select(Approval).where(
            Approval.task_id == task_id,
            Approval.action == "run_pipeline",
            Approval.status == "pending",
        )
    )


def _invoke_graph(
    db: Session,
    *,
    task: Task,
    locale: str,
    resume: bool,
) -> dict[str, Any]:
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
    mem_token = memory_tool_var.set(MemoryTool(db))
    know_token = knowledge_tool_var.set(KnowledgeTool(db))
    try:
        with open_checkpointer() as checkpointer:
            app = build_graph(checkpointer=checkpointer)
            config = {"configurable": {"thread_id": str(task.id)}}
            if resume:
                return app.invoke(None, config=config)
            return app.invoke(initial, config=config)
    finally:
        knowledge_tool_var.reset(know_token)
        memory_tool_var.reset(mem_token)


def run_task(
    db: Session,
    *,
    task_id: UUID,
    actor_user_id: UUID | None = None,
    locale: str = "zh-CN",
    resume: bool = False,
    skip_approval_gate: bool = False,
) -> Task:
    settings = get_settings()
    task = db.get(Task, task_id)
    if task is None:
        raise ValueError("任务不存在")
    if task.status == "CANCELLED":
        raise ValueError("任务已取消")
    if task.status == "COMPLETED" and not resume:
        return task
    if task.status == "WAITING_APPROVAL" and not skip_approval_gate:
        raise ValueError("任务等待人工审批，请先完成审批")

    if (
        not skip_approval_gate
        and _needs_approval(task)
        and not _has_approved_run(db, task.id)
    ):
        if actor_user_id is None:
            raise ValueError("需要审批的任务缺少申请人")
        pending = _pending_approval(db, task.id)
        if pending is None:
            request_approval(
                db,
                task=task,
                requested_by=actor_user_id,
                action="run_pipeline",
                comment="任务要求运行前人工审批",
            )
        else:
            task.status = "WAITING_APPROVAL"
        db.commit()
        db.refresh(task)
        return task

    task.status = "RUNNING"
    task.started_at = task.started_at or datetime.now(UTC)
    task.error = None
    db.flush()

    adapter = get_langfuse_adapter()
    monitoring = MonitoringService(db, adapter=adapter)
    trace = adapter.start_task_trace(
        name=f"task:{task.title}",
        task_id=str(task.id),
        organization_id=str(task.organization_id),
        metadata={"locale": locale},
    )

    try:
        result = _invoke_graph(db, task=task, locale=locale, resume=resume)
    except Exception as exc:  # noqa: BLE001 — persist failure, do not crash API
        result = {"status": "FAILED", "error": str(exc), "plan": task.plan or {}}

    plan = result.get("plan") or task.plan or {}
    # Preserve require_approval flag across runs.
    if isinstance(task.plan, dict) and task.plan.get("require_approval"):
        if isinstance(plan, dict):
            plan = {**plan, "require_approval": True}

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
            retry_count=0,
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

    prev_result = task.result if isinstance(task.result, dict) else {}
    recovery = dict(prev_result.get("recovery") or {})
    recovery.setdefault("timeout_seconds", settings.task_default_timeout_seconds)
    recovery.setdefault("max_retries", settings.task_max_retries)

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
        "recovery": recovery,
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


def retry_task(
    db: Session,
    *,
    task_id: UUID,
    actor_user_id: UUID | None = None,
    locale: str = "zh-CN",
    resume: bool = False,
) -> Task:
    """Retry a FAILED task with bounded attempts; uses checkpointer when resume=True."""
    settings = get_settings()
    task = db.get(Task, task_id)
    if task is None:
        raise ValueError("任务不存在")
    if task.status == "CANCELLED":
        raise ValueError("已取消任务不可重试")
    if task.status == "COMPLETED":
        raise ValueError("已完成任务无需重试")
    if task.status == "WAITING_APPROVAL":
        raise ValueError("待审批任务请先完成审批")
    if task.status not in {"FAILED", "PENDING"}:
        raise ValueError(f"当前状态 {task.status} 不可重试")

    retries = _task_retry_count(task)
    if retries >= settings.task_max_retries:
        raise ValueError(f"已达最大重试次数（{settings.task_max_retries}）")

    prev = task.result if isinstance(task.result, dict) else {}
    recovery = dict(prev.get("recovery") or {})
    recovery["retry_count"] = retries + 1
    recovery["last_retry_at"] = datetime.now(UTC).isoformat()
    recovery["max_retries"] = settings.task_max_retries
    task.result = {**prev, "recovery": recovery}
    task.status = "PENDING"
    task.error = None
    task.finished_at = None
    db.flush()

    # Bump subtask retry counters for visibility.
    for sub in db.scalars(select(Subtask).where(Subtask.task_id == task.id)).all():
        if sub.status == "FAILED":
            sub.retry_count = int(sub.retry_count or 0) + 1
            sub.status = "PENDING"

    write_audit(
        db,
        organization_id=task.organization_id,
        actor_user_id=actor_user_id,
        action="retry",
        resource_type="task",
        resource_id=task.id,
        detail={"retry_count": recovery["retry_count"], "resume": resume},
    )
    db.flush()

    return run_task(
        db,
        task_id=task.id,
        actor_user_id=actor_user_id,
        locale=locale,
        resume=resume,
        skip_approval_gate=True if _has_approved_run(db, task.id) else False,
    )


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
