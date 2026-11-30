"""Task schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class TaskCreate(BaseModel):
    project_id: UUID
    title: str = Field(min_length=1, max_length=300)
    goal: str = Field(min_length=1)
    require_approval: bool = False


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    goal: str | None = Field(default=None, min_length=1)
    status: str | None = Field(
        default=None,
        pattern=r"^(PENDING|RUNNING|WAITING_APPROVAL|COMPLETED|FAILED|CANCELLED)$",
    )
    plan: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    error: str | None = None


class TaskOut(ORMModel):
    id: UUID
    organization_id: UUID
    project_id: UUID
    created_by: UUID
    title: str
    goal: str
    status: str
    plan: dict[str, Any] | None
    result: dict[str, Any] | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime
