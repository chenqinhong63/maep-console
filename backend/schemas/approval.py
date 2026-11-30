"""Approval workflow schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class ApprovalRequest(BaseModel):
    task_id: UUID
    action: str = Field(default="run_pipeline", min_length=1, max_length=100)
    comment: str | None = Field(default=None, max_length=2000)


class ApprovalDecide(BaseModel):
    decision: str = Field(pattern=r"^(approved|rejected)$")
    comment: str | None = Field(default=None, max_length=2000)
    auto_resume: bool = False


class ApprovalOut(ORMModel):
    id: UUID
    task_id: UUID
    requested_by: UUID
    decided_by: UUID | None
    action: str
    status: str
    comment: str | None
    decided_at: datetime | None
    created_at: datetime
    updated_at: datetime
