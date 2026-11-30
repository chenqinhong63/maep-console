"""Knowledge API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    project_id: UUID | None = None


class KnowledgeBaseOut(ORMModel):
    id: UUID
    organization_id: UUID
    project_id: UUID | None
    name: str
    description: str | None
    status: str
    ragflow_dataset_id: str | None
    created_at: datetime
    updated_at: datetime


class DocumentUpload(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentOut(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    knowledge_base_id: UUID
    name: str
    parse_status: str
    content_preview: str
    ragflow_document_id: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime


class RetrieveIn(BaseModel):
    query: str = Field(min_length=1)
    knowledge_base_id: UUID | None = None
    project_id: UUID | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class CitationOut(BaseModel):
    document_id: UUID
    document_name: str
    knowledge_base_id: UUID
    snippet: str
    score: float
    page: int | None = None
    external_ref: str | None = None


class RetrieveHitOut(BaseModel):
    content: str
    citation: CitationOut
