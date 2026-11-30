"""Knowledge base APIs (P4)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user
from backend.database.models import User
from backend.database.session import get_db
from backend.knowledge.service import KnowledgeService
from backend.schemas.knowledge import (
    DocumentOut,
    DocumentUpload,
    KnowledgeBaseCreate,
    KnowledgeBaseOut,
    RetrieveHitOut,
    RetrieveIn,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get("/bases", response_model=list[KnowledgeBaseOut])
def list_bases(
    project_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[KnowledgeBaseOut]:
    service = KnowledgeService(db)
    rows = service.list_knowledge_bases(
        organization_id=user.organization_id, project_id=project_id
    )
    return [KnowledgeBaseOut.model_validate(r) for r in rows]


@router.post("/bases", response_model=KnowledgeBaseOut, status_code=status.HTTP_201_CREATED)
def create_base(
    body: KnowledgeBaseCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KnowledgeBaseOut:
    service = KnowledgeService(db)
    record = service.create_knowledge_base(
        organization_id=user.organization_id,
        name=body.name,
        description=body.description,
        project_id=body.project_id,
        actor_user_id=user.id,
    )
    db.commit()
    return KnowledgeBaseOut.model_validate(record)


@router.get("/bases/{knowledge_base_id}/documents", response_model=list[DocumentOut])
def list_documents(
    knowledge_base_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentOut]:
    service = KnowledgeService(db)
    try:
        rows = service.list_documents(
            organization_id=user.organization_id, knowledge_base_id=knowledge_base_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [DocumentOut.model_validate(r.model_dump()) for r in rows]


@router.post(
    "/bases/{knowledge_base_id}/documents",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    knowledge_base_id: UUID,
    body: DocumentUpload,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    service = KnowledgeService(db)
    try:
        record = service.upload_document(
            organization_id=user.organization_id,
            knowledge_base_id=knowledge_base_id,
            name=body.name,
            content=body.content,
            metadata=body.metadata,
            actor_user_id=user.id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return DocumentOut.model_validate(record.model_dump())


@router.post("/retrieve", response_model=list[RetrieveHitOut])
def retrieve(
    body: RetrieveIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RetrieveHitOut]:
    service = KnowledgeService(db)
    hits = service.retrieve(
        organization_id=user.organization_id,
        query=body.query,
        knowledge_base_id=body.knowledge_base_id,
        project_id=body.project_id,
        top_k=body.top_k,
    )
    return [
        RetrieveHitOut(content=h.content, citation=h.citation.model_dump())  # type: ignore[arg-type]
        for h in hits
    ]


@router.get("/status")
def knowledge_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = KnowledgeService(db)
    return {"adapter_mode": service.mode, "organization_id": str(user.organization_id)}
