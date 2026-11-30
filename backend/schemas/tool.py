"""Tool registry schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class ToolCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    tool_type: str = Field(default="internal", min_length=1, max_length=50)
    config: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class ToolUpdate(BaseModel):
    tool_type: str | None = Field(default=None, min_length=1, max_length=50)
    config: dict[str, Any] | None = None
    enabled: bool | None = None


class ToolOut(ORMModel):
    id: UUID
    organization_id: UUID
    name: str
    tool_type: str
    config: dict[str, Any]
    enabled: bool
    created_at: datetime
    updated_at: datetime


class ToolInvokeRequest(BaseModel):
    tool_name: str = Field(min_length=1, max_length=200)
    agent_role: str | None = Field(default=None, max_length=50)
    payload: dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = False
