"""Knowledge tool for Agents — always goes through KnowledgeService."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from backend.knowledge.service import KnowledgeService


class KnowledgeTool:
    name = "enterprise_knowledge"

    def __init__(self, db: Session) -> None:
        self.service = KnowledgeService(db)

    def retrieve(
        self,
        *,
        organization_id: UUID,
        query: str,
        knowledge_base_id: UUID | None = None,
        project_id: UUID | None = None,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        hits = self.service.retrieve(
            organization_id=organization_id,
            query=query,
            knowledge_base_id=knowledge_base_id,
            project_id=project_id,
            top_k=top_k,
        )
        return [
            {
                "content": h.content,
                "citation": h.citation.model_dump(mode="json"),
            }
            for h in hits
        ]
