"""Monitoring API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class TraceOut(BaseModel):
    id: UUID
    organization_id: UUID
    task_id: UUID | None
    agent_run_id: UUID | None
    external_trace_id: str
    name: str
    status: str
    adapter_mode: str
    input: dict[str, Any]
    output: dict[str, Any]
    spans: list[Any]
    token_usage: dict[str, Any]
    cost_usd: float
    scores: list[Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class ScoreIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    value: float = Field(ge=0, le=1)
    comment: str | None = None


class MonitoringStatusOut(BaseModel):
    adapter_mode: str
