"""Execute a task through the LangGraph pipeline and persist results."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.agents.registry import registry
from backend.database.models import Agent, AgentMessage, AgentRun, Subtask, Task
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
) -> AgentRun:
    agent_id = _agent_id_by_role(db, task.organization_id, role)
    if agent_id is None:
        # Ensure registry roles exist even if seed skipped.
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

    run = AgentRun(
        task_id=task.id,
        subtask_id=subtask.id if subtask else None,
        agent_id=agent_id,
        status=status,
        metrics={"role": role},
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

    mem_token = memory_tool_var.set(MemoryTool(db))
    know_token = knowledge_tool_var.set(KnowledgeTool(db))
    try:
        with open_checkpointer() as checkpointer:
            app = build_graph(checkpointer=checkpointer)
            config = {"configurable": {"thread_id": str(task.id)}}
            if resume:
                # Continue from last checkpoint if present.
                result = app.invoke(None, config=config)
            else:
                result = app.invoke(initial, config=config)
    finally:
        knowledge_tool_var.reset(know_token)
        memory_tool_var.reset(mem_token)

    # Persist plan as subtasks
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
        )

    # Manager / reviewer / reporter runs
    if result.get("manager_output"):
        _record_run(
            db,
            task=task,
            subtask=None,
            role="manager",
            status="COMPLETED",
            output=result["manager_output"],
        )
    if result.get("review"):
        _record_run(
            db,
            task=task,
            subtask=None,
            role="reviewer",
            status="COMPLETED",
            output=result["review"],
        )
    if result.get("report"):
        _record_run(
            db,
            task=task,
            subtask=None,
            role="reporter",
            status="COMPLETED",
            output=result["report"],
        )

    final_status = result.get("status") or "FAILED"
    if final_status not in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_APPROVAL", "RUNNING"}:
        final_status = "FAILED"

    task.status = final_status
    task.plan = plan
    task.result = {
        "manager": result.get("manager_output"),
        "workers": result.get("worker_outputs"),
        "review": result.get("review"),
        "report": result.get("report"),
        "mode": "mock" if "manager" in registry.list_roles() else "unknown",
    }
    task.error = result.get("error")
    if final_status in {"COMPLETED", "FAILED", "CANCELLED"}:
        task.finished_at = datetime.now(UTC)

    write_audit(
        db,
        organization_id=task.organization_id,
        actor_user_id=actor_user_id,
        action="run",
        resource_type="task",
        resource_id=task.id,
        detail={"status": task.status},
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
