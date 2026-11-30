"""Human approval workflow for sensitive task actions."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import Approval, Task
from backend.services.audit import write_audit


def request_approval(
    db: Session,
    *,
    task: Task,
    requested_by: UUID,
    action: str,
    comment: str | None = None,
) -> Approval:
    existing = db.scalar(
        select(Approval).where(
            Approval.task_id == task.id,
            Approval.action == action,
            Approval.status == "pending",
        )
    )
    if existing is not None:
        return existing

    approval = Approval(
        task_id=task.id,
        requested_by=requested_by,
        action=action,
        status="pending",
        comment=comment,
    )
    db.add(approval)
    task.status = "WAITING_APPROVAL"
    write_audit(
        db,
        organization_id=task.organization_id,
        actor_user_id=requested_by,
        action="request_approval",
        resource_type="approval",
        resource_id=None,
        detail={"task_id": str(task.id), "action": action},
    )
    db.flush()
    return approval


def decide_approval(
    db: Session,
    *,
    approval_id: UUID,
    organization_id: UUID,
    decided_by: UUID,
    decision: str,
    comment: str | None = None,
) -> Approval:
    if decision not in {"approved", "rejected"}:
        raise ValueError("decision 必须是 approved 或 rejected")
    approval = db.get(Approval, approval_id)
    if approval is None:
        raise ValueError("审批单不存在")
    task = db.get(Task, approval.task_id)
    if task is None or task.organization_id != organization_id:
        raise ValueError("审批单不属于当前组织")
    if approval.status != "pending":
        raise ValueError("审批单已处理")

    approval.status = decision
    approval.decided_by = decided_by
    approval.decided_at = datetime.now(UTC)
    if comment:
        approval.comment = comment

    if decision == "rejected":
        task.status = "CANCELLED"
        task.error = f"审批拒绝：{comment or approval.action}"
        task.finished_at = datetime.now(UTC)
    else:
        # Leave task ready to resume; caller may invoke run_task(resume=True).
        if task.status == "WAITING_APPROVAL":
            task.status = "PENDING"
            task.error = None

    write_audit(
        db,
        organization_id=organization_id,
        actor_user_id=decided_by,
        action=f"approval_{decision}",
        resource_type="approval",
        resource_id=approval.id,
        detail={"task_id": str(task.id), "action": approval.action},
    )
    db.flush()
    return approval


def list_approvals(
    db: Session,
    *,
    organization_id: UUID,
    status_filter: str | None = None,
) -> list[Approval]:
    stmt = (
        select(Approval)
        .join(Task, Task.id == Approval.task_id)
        .where(Task.organization_id == organization_id)
        .order_by(Approval.created_at.desc())
    )
    if status_filter:
        stmt = stmt.where(Approval.status == status_filter)
    return list(db.scalars(stmt).all())
