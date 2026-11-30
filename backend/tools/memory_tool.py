"""Unified memory tool for Agents — always goes through MemoryService."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from backend.memory.service import MemoryService
from backend.memory.types import MemorySearchQuery, MemoryWrite


class MemoryTool:
    """Agent-facing facade. Roles call this instead of touching Mem0/DB directly."""

    name = "shared_memory"

    def __init__(self, db: Session) -> None:
        self.service = MemoryService(db)

    def remember(
        self,
        *,
        organization_id: UUID,
        content: str,
        memory_type: str = "experience",
        project_id: UUID | None = None,
        user_id: UUID | None = None,
        task_id: UUID | None = None,
        source_agent: str | None = None,
        source_run_id: UUID | None = None,
        supersede_id: UUID | None = None,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        record = self.service.write(
            MemoryWrite(
                organization_id=organization_id,
                content=content,
                memory_type=memory_type,  # type: ignore[arg-type]
                project_id=project_id,
                user_id=user_id,
                task_id=task_id,
                source_agent=source_agent,
                source_run_id=source_run_id,
                supersede_id=supersede_id,
                auto_approve=auto_approve,
            )
        )
        return record.model_dump(mode="json")

    def recall(
        self,
        *,
        organization_id: UUID,
        query: str,
        project_id: UUID | None = None,
        include_pending: bool = False,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        hits = self.service.search(
            MemorySearchQuery(
                organization_id=organization_id,
                query=query,
                project_id=project_id,
                include_pending=include_pending,
                limit=limit,
            )
        )
        return [
            {"score": h.score, "source": h.source, **h.memory.model_dump(mode="json")}
            for h in hits
        ]
