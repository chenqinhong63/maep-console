"""Human approval endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import require_permission
from backend.database.models import Task, User
from backend.database.session import get_db
from backend.orchestration.runner import run_task
from backend.schemas.approval import ApprovalDecide, ApprovalOut, ApprovalRequest
from backend.services.approvals import decide_approval, list_approvals, request_approval

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("", response_model=list[ApprovalOut])
def get_approvals(
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
) -> list:
    return list_approvals(
        db, organization_id=user.organization_id, status_filter=status_filter
    )


@router.post("", response_model=ApprovalOut, status_code=status.HTTP_201_CREATED)
def create_approval(
    body: ApprovalRequest,
    user: User = Depends(require_permission("approval:request")),
    db: Session = Depends(get_db),
):
    task = db.get(Task, body.task_id)
    if task is None or task.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    if task.status in {"COMPLETED", "CANCELLED"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="终态任务不可申请审批")
    approval = request_approval(
        db,
        task=task,
        requested_by=user.id,
        action=body.action,
        comment=body.comment,
    )
    db.commit()
    db.refresh(approval)
    return approval


@router.post("/{approval_id}/decide", response_model=ApprovalOut)
def decide(
    approval_id: UUID,
    body: ApprovalDecide,
    user: User = Depends(require_permission("approval:decide")),
    db: Session = Depends(get_db),
):
    try:
        approval = decide_approval(
            db,
            approval_id=approval_id,
            organization_id=user.organization_id,
            decided_by=user.id,
            decision=body.decision,
            comment=body.comment,
        )
        db.commit()
        db.refresh(approval)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if body.decision == "approved" and body.auto_resume:
        try:
            run_task(
                db,
                task_id=approval.task_id,
                actor_user_id=user.id,
                locale="zh-CN",
                resume=False,
                skip_approval_gate=True,
            )
            db.refresh(approval)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return approval
