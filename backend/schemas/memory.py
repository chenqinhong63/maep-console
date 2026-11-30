"""Memory API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1)
    memory_type: str = Field(default="note", pattern=r"^[a-z_]+$")
    project_id: UUID | None = None
    task_id: UUID | None = None
    source_agent: str | None = None
    supersede_id: UUID | None = None
    auto_approve: bool = False
    expires_at: datetime | None = None


class MemoryReview(BaseModel):
    status: str = Field(pattern=r"^(approved|rejected)$")


class MemoryOut(ORMModel):
    id: UUID
    organization_id: UUID
    project_id: UUID | None
    user_id: UUID | None
    task_id: UUID | None
    memory_type: str
    content: str
    content_hash: str
    version: int
    superseded_by: UUID | None
    review_status: str
    source_agent: str | None
    source_run_id: UUID | None
    source_refs: list[Any]
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime
    conflict_with: list[UUID] = []


class MemorySearchOut(BaseModel):
    score: float
    source: str
    memory: MemoryOut
