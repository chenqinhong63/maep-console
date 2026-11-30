"""Schemas for task orchestration endpoints."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.common import ORMModel


class TaskRunRequest(BaseModel):
    locale: str = Field(default="zh-CN")
    resume: bool = False


class TaskRetryRequest(BaseModel):
    locale: str = Field(default="zh-CN")
    resume: bool = False


class SubtaskOut(ORMModel):
    id: UUID
    task_id: UUID
    assigned_agent_id: UUID | None
    name: str
    status: str
    priority: int
    depends_on: list[Any]
    input: dict[str, Any]
    output: dict[str, Any] | None
    retry_count: int
    created_at: datetime
    updated_at: datetime


class AgentRunOut(ORMModel):
    id: UUID
    task_id: UUID
    subtask_id: UUID | None
    agent_id: UUID
    status: str
    metrics: dict[str, Any]
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime
