"""PostgreSQL repository for memory governance metadata."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from backend.database.models import Memory


class PostgresMemoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, memory_id: UUID, organization_id: UUID) -> Memory | None:
        row = self.db.get(Memory, memory_id)
        if row is None or row.organization_id != organization_id:
            return None
        return row

    def find_by_hash(
        self,
        *,
        organization_id: UUID,
        project_id: UUID | None,
        memory_type: str,
        content_hash: str,
    ) -> Memory | None:
        stmt = select(Memory).where(
            Memory.organization_id == organization_id,
            Memory.memory_type == memory_type,
            Memory.content_hash == content_hash,
            Memory.superseded_by.is_(None),
            Memory.review_status != "revoked",
        )
        if project_id is None:
            stmt = stmt.where(Memory.project_id.is_(None))
        else:
            stmt = stmt.where(Memory.project_id == project_id)
        return self.db.scalar(stmt)

    def list_active_same_scope(
        self,
        *,
        organization_id: UUID,
        project_id: UUID | None,
        memory_type: str,
    ) -> list[Memory]:
        stmt = select(Memory).where(
            Memory.organization_id == organization_id,
            Memory.memory_type == memory_type,
            Memory.superseded_by.is_(None),
            Memory.review_status.in_(("pending", "approved")),
        )
        if project_id is None:
            stmt = stmt.where(Memory.project_id.is_(None))
        else:
            stmt = stmt.where(Memory.project_id == project_id)
        return list(self.db.scalars(stmt).all())

    def add(self, memory: Memory) -> Memory:
        self.db.add(memory)
        self.db.flush()
        return memory

    def search(
        self,
        *,
        organization_id: UUID,
        query: str,
        project_id: UUID | None,
        memory_type: str | None,
        include_pending: bool,
        include_superseded: bool,
        limit: int,
    ) -> list[Memory]:
        stmt: Select[tuple[Memory]] = select(Memory).where(Memory.organization_id == organization_id)
        if not include_superseded:
            stmt = stmt.where(Memory.superseded_by.is_(None))
        if include_pending:
            stmt = stmt.where(Memory.review_status.in_(("pending", "approved")))
        else:
            stmt = stmt.where(Memory.review_status == "approved")
        if project_id is not None:
            stmt = stmt.where(or_(Memory.project_id == project_id, Memory.project_id.is_(None)))
        if memory_type:
            stmt = stmt.where(Memory.memory_type == memory_type)
        if query.strip():
            stmt = stmt.where(Memory.content.ilike(f"%{query.strip()}%"))
        stmt = stmt.order_by(Memory.updated_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())
