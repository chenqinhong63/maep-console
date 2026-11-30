"""Graph state for the multi-agent pipeline."""

from __future__ import annotations

from typing import Any, TypedDict


class GraphState(TypedDict, total=False):
    task_id: str
    organization_id: str
    project_id: str
    title: str
    goal: str
    locale: str
    cancel_requested: bool
    manager_output: dict[str, Any]
    plan: dict[str, Any]
    worker_outputs: dict[str, Any]
    review: dict[str, Any]
    report: dict[str, Any]
    error: str | None
    status: str
