"""Memory domain types."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

MemoryType = Literal[
    "note",
    "experience",
    "preference",
    "verified_fact",
    "policy",
    "task_context",
]

ReviewStatus = Literal["pending", "approved", "rejected", "revoked"]

IMPORTANT_TYPES = frozenset({"verified_fact", "preference", "policy"})


class MemoryWrite(BaseModel):
    organization_id: UUID
    content: str = Field(min_length=1)
    memory_type: MemoryType = "note"
    project_id: UUID | None = None
    user_id: UUID | None = None
    task_id: UUID | None = None
    source_agent: str | None = None
    source_run_id: UUID | None = None
    source_refs: list[Any] = Field(default_factory=list)
    expires_at: datetime | None = None
    # If set, create a new version superseding this memory (never silent overwrite).
    supersede_id: UUID | None = None
    auto_approve: bool = False


class MemoryRecord(BaseModel):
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
    conflict_with: list[UUID] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class MemorySearchQuery(BaseModel):
    organization_id: UUID
    query: str = ""
    project_id: UUID | None = None
    memory_type: str | None = None
    include_pending: bool = False
    include_superseded: bool = False
    limit: int = Field(default=20, ge=1, le=100)


class MemorySearchHit(BaseModel):
    memory: MemoryRecord
    score: float = 1.0
    source: str = "postgres"
