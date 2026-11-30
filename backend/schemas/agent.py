"""Agent schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class AgentOut(ORMModel):
    id: UUID
    organization_id: UUID
    name: str
    role_key: str
    status: str
    enabled: bool
    created_at: datetime
    updated_at: datetime


class AgentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    status: str | None = None
    enabled: bool | None = None


class AgentConfigOut(ORMModel):
    id: UUID
    agent_id: UUID
    model_provider: str
    model_name: str
    model_params: dict[str, Any]
    tool_permissions: list[Any]
    prompt_overrides: dict[str, Any]
    version: int
    created_at: datetime
    updated_at: datetime


class AgentConfigUpdate(BaseModel):
    model_provider: str | None = None
    model_name: str | None = None
    model_params: dict[str, Any] | None = None
    tool_permissions: list[Any] | None = None
    prompt_overrides: dict[str, Any] | None = None
