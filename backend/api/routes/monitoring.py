"""Monitoring / evaluation APIs (P5)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_admin
from backend.database.models import User
from backend.database.session import get_db
from backend.monitoring.service import MonitoringService
from backend.schemas.monitoring import MonitoringStatusOut, ScoreIn, TraceOut

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/status", response_model=MonitoringStatusOut)
def monitoring_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitoringStatusOut:
    service = MonitoringService(db)
    return MonitoringStatusOut(adapter_mode=service.mode)


@router.get("/summary")
def monitoring_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return MonitoringService(db).summary(organization_id=user.organization_id)


@router.get("/traces", response_model=list[TraceOut])
def list_traces(
    task_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TraceOut]:
    rows = MonitoringService(db).list_traces(
        organization_id=user.organization_id,
        task_id=task_id,
        limit=limit,
    )
    return [TraceOut.model_validate(r) for r in rows]


@router.post("/traces/{trace_id}/scores", response_model=TraceOut)
def score_trace(
    trace_id: UUID,
    body: ScoreIn,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TraceOut:
    service = MonitoringService(db)
    try:
        row = service.add_score(
            organization_id=user.organization_id,
            trace_id=trace_id,
            name=body.name,
            value=body.value,
            comment=body.comment,
            actor_user_id=user.id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return TraceOut.model_validate(row)
