"""Shared memory APIs (P3)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_admin
from backend.database.models import User
from backend.database.session import get_db
from backend.memory.service import MemoryService
from backend.memory.types import MemorySearchQuery, MemoryWrite
from backend.schemas.memory import MemoryCreate, MemoryOut, MemoryReview, MemorySearchOut

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("", response_model=list[MemorySearchOut])
def search_memories(
    q: str = Query(default=""),
    project_id: UUID | None = None,
    memory_type: str | None = None,
    include_pending: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MemorySearchOut]:
    service = MemoryService(db)
    hits = service.search(
        MemorySearchQuery(
            organization_id=user.organization_id,
            query=q,
            project_id=project_id,
            memory_type=memory_type,
            include_pending=include_pending,
            limit=limit,
        )
    )
    return [
        MemorySearchOut(score=h.score, source=h.source, memory=MemoryOut.model_validate(h.memory))
        for h in hits
    ]


@router.post("", response_model=MemoryOut, status_code=status.HTTP_201_CREATED)
def create_memory(
    body: MemoryCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MemoryOut:
    service = MemoryService(db)
    try:
        record = service.write(
            MemoryWrite(
                organization_id=user.organization_id,
                content=body.content,
                memory_type=body.memory_type,  # type: ignore[arg-type]
                project_id=body.project_id,
                user_id=user.id,
                task_id=body.task_id,
                source_agent=body.source_agent or "human",
                supersede_id=body.supersede_id,
                auto_approve=body.auto_approve or user.role in {"owner", "admin"},
                expires_at=body.expires_at,
            ),
            actor_user_id=user.id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MemoryOut.model_validate(record)


@router.get("/{memory_id}", response_model=MemoryOut)
def get_memory(
    memory_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MemoryOut:
    service = MemoryService(db)
    record = service.get(memory_id, user.organization_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记忆不存在")
    return MemoryOut.model_validate(record)


@router.post("/{memory_id}/review", response_model=MemoryOut)
def review_memory(
    memory_id: UUID,
    body: MemoryReview,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MemoryOut:
    service = MemoryService(db)
    try:
        record = service.review(
            memory_id=memory_id,
            organization_id=user.organization_id,
            status=body.status,
            actor_user_id=user.id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MemoryOut.model_validate(record)


@router.post("/{memory_id}/revoke", response_model=MemoryOut)
def revoke_memory(
    memory_id: UUID,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MemoryOut:
    service = MemoryService(db)
    try:
        record = service.revoke(
            memory_id=memory_id,
            organization_id=user.organization_id,
            actor_user_id=user.id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MemoryOut.model_validate(record)
