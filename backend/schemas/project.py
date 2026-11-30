"""Project schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: str | None = Field(default=None, pattern=r"^(active|archived)$")


class ProjectOut(ORMModel):
    id: UUID
    organization_id: UUID
    name: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime
