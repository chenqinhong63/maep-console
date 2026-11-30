"""Unified Agent I/O protocol (P2)."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    task_id: UUID
    subtask_id: UUID | None = None
    organization_id: UUID
    project_id: UUID
    role: str
    input: dict[str, Any] = Field(default_factory=dict)
    context_refs: list[str] = Field(default_factory=list)
    tools_allowed: list[str] = Field(default_factory=list)
    locale: str = "zh-CN"


class AgentResponse(BaseModel):
    status: Literal["success", "failed", "needs_review", "waiting_approval"]
    output: dict[str, Any] = Field(default_factory=dict)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    memory_writes: list[dict[str, Any]] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
