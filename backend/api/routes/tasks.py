"""Task create / list / run / retry / cancel."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.deps import require_permission
from backend.api.middleware import client_ip
from backend.database.models import AgentRun, Project, Subtask, Task, User
from backend.database.session import get_db
from backend.orchestration.runner import cancel_task, retry_task, run_task
from backend.schemas.orchestration import AgentRunOut, SubtaskOut, TaskRetryRequest, TaskRunRequest
from backend.schemas.task import TaskCreate, TaskOut, TaskUpdate
from backend.services.audit import write_audit

router = APIRouter(prefix="/tasks", tags=["tasks"])

TERMINAL = {"COMPLETED", "FAILED", "CANCELLED"}


@router.get("", response_model=list[TaskOut])
def list_tasks(
    project_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
) -> list[Task]:
    stmt = select(Task).where(Task.organization_id == user.organization_id)
    if project_id is not None:
        stmt = stmt.where(Task.project_id == project_id)
    if status_filter is not None:
        stmt = stmt.where(Task.status == status_filter)
    stmt = stmt.order_by(Task.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    body: TaskCreate,
    request: Request,
    user: User = Depends(require_permission("task:write")),
    db: Session = Depends(get_db),
) -> Task:
    project = db.get(Project, body.project_id)
    if project is None or project.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")
    task = Task(
        organization_id=user.organization_id,
        project_id=project.id,
        created_by=user.id,
        title=body.title,
        goal=body.goal,
        status="PENDING",
        plan={"require_approval": body.require_approval} if body.require_approval else {},
    )
    db.add(task)
    db.flush()
    write_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="create",
        resource_type="task",
        resource_id=task.id,
        detail={
            "title": task.title,
            "project_id": str(project.id),
            "require_approval": body.require_approval,
        },
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: UUID,
    user: User = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: UUID,
    body: TaskUpdate,
    request: Request,
    user: User = Depends(require_permission("task:write")),
    db: Session = Depends(get_db),
) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")

    data = body.model_dump(exclude_unset=True)
    new_status = data.get("status")
    if new_status is not None and new_status != task.status:
        if new_status == "RUNNING" and task.started_at is None:
            task.started_at = datetime.now(UTC)
        if new_status in TERMINAL and task.finished_at is None:
            task.finished_at = datetime.now(UTC)

    for key, value in data.items():
        setattr(task, key, value)

    write_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="update",
        resource_type="task",
        resource_id=task.id,
        detail=data,
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: UUID,
    request: Request,
    user: User = Depends(require_permission("task:delete")),
    db: Session = Depends(get_db),
) -> None:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    write_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="delete",
        resource_type="task",
        resource_id=task.id,
        detail={"title": task.title},
        ip=client_ip(request),
    )
    db.delete(task)
    db.commit()


@router.post("/{task_id}/run", response_model=TaskOut)
def execute_task(
    task_id: UUID,
    body: TaskRunRequest,
    user: User = Depends(require_permission("task:run")),
    db: Session = Depends(get_db),
) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    try:
        return run_task(
            db,
            task_id=task.id,
            actor_user_id=user.id,
            locale=body.locale or "zh-CN",
            resume=body.resume,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{task_id}/retry", response_model=TaskOut)
def retry_task_endpoint(
    task_id: UUID,
    body: TaskRetryRequest,
    user: User = Depends(require_permission("task:run")),
    db: Session = Depends(get_db),
) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    try:
        return retry_task(
            db,
            task_id=task.id,
            actor_user_id=user.id,
            locale=body.locale or "zh-CN",
            resume=body.resume,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{task_id}/cancel", response_model=TaskOut)
def cancel_task_endpoint(
    task_id: UUID,
    user: User = Depends(require_permission("task:write")),
    db: Session = Depends(get_db),
) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    try:
        return cancel_task(db, task_id=task.id, actor_user_id=user.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{task_id}/subtasks", response_model=list[SubtaskOut])
def list_subtasks(
    task_id: UUID,
    user: User = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
) -> list[Subtask]:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    return list(
        db.scalars(select(Subtask).where(Subtask.task_id == task_id).order_by(Subtask.priority)).all()
    )


@router.get("/{task_id}/runs", response_model=list[AgentRunOut])
def list_runs(
    task_id: UUID,
    user: User = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
) -> list[AgentRun]:
    task = db.get(Task, task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    return list(
        db.scalars(
            select(AgentRun).where(AgentRun.task_id == task_id).order_by(AgentRun.created_at)
        ).all()
    )
