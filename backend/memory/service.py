"""Platform MemoryService: Postgres governance + Mem0 semantic layer."""

from __future__ import annotations

import hashlib
from uuid import UUID

from sqlalchemy.orm import Session

from backend.database.models import Memory
from backend.memory.mem0_adapter import Mem0Adapter, get_mem0_adapter
from backend.memory.repository import PostgresMemoryRepository
from backend.memory.types import (
    IMPORTANT_TYPES,
    MemoryRecord,
    MemorySearchHit,
    MemorySearchQuery,
    MemoryWrite,
)
from backend.services.audit import write_audit


def content_hash(content: str) -> str:
    normalized = " ".join(content.strip().split()).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _to_record(row: Memory, conflict_with: list[UUID] | None = None) -> MemoryRecord:
    return MemoryRecord(
        id=row.id,
        organization_id=row.organization_id,
        project_id=row.project_id,
        user_id=row.user_id,
        task_id=row.task_id,
        memory_type=row.memory_type,
        content=row.content,
        content_hash=row.content_hash,
        version=row.version,
        superseded_by=row.superseded_by,
        review_status=row.review_status,
        source_agent=row.source_agent,
        source_run_id=row.source_run_id,
        source_refs=list(row.source_refs or []),
        expires_at=row.expires_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
        conflict_with=conflict_with or [],
    )


class MemoryService:
    def __init__(self, db: Session, adapter: Mem0Adapter | None = None) -> None:
        self.db = db
        self.repo = PostgresMemoryRepository(db)
        self.adapter = adapter or get_mem0_adapter()

    def write(
        self,
        payload: MemoryWrite,
        *,
        actor_user_id: UUID | None = None,
        allow_silent_dedupe: bool = True,
    ) -> MemoryRecord:
        """Write memory with governance: dedupe, versioning, conflict detection.

        Important memories are never silently overwritten in-place.
        """
        digest = content_hash(payload.content)

        # Exact dedupe of active memory.
        existing = self.repo.find_by_hash(
            organization_id=payload.organization_id,
            project_id=payload.project_id,
            memory_type=payload.memory_type,
            content_hash=digest,
        )
        if existing is not None and allow_silent_dedupe and payload.supersede_id is None:
            return _to_record(existing)

        conflicts: list[UUID] = []
        if payload.memory_type in IMPORTANT_TYPES:
            peers = self.repo.list_active_same_scope(
                organization_id=payload.organization_id,
                project_id=payload.project_id,
                memory_type=payload.memory_type,
            )
            for peer in peers:
                if peer.content_hash != digest:
                    conflicts.append(peer.id)

        version = 1
        supersede: Memory | None = None
        if payload.supersede_id is not None:
            supersede = self.repo.get(payload.supersede_id, payload.organization_id)
            if supersede is None:
                raise ValueError("要覆盖的记忆不存在或不属于当前组织")
            if supersede.memory_type in IMPORTANT_TYPES and supersede.review_status == "approved":
                # Force new version path — never mutate content of approved important memory.
                version = supersede.version + 1
            else:
                version = supersede.version + 1

        review_status = "approved" if payload.auto_approve and not conflicts else "pending"
        if payload.memory_type in IMPORTANT_TYPES and conflicts:
            review_status = "pending"

        refs = list(payload.source_refs or [])
        if conflicts:
            refs.append({"kind": "conflict", "memory_ids": [str(x) for x in conflicts]})

        row = Memory(
            organization_id=payload.organization_id,
            project_id=payload.project_id,
            user_id=payload.user_id,
            task_id=payload.task_id,
            memory_type=payload.memory_type,
            content=payload.content.strip(),
            content_hash=digest,
            version=version,
            review_status=review_status,
            source_agent=payload.source_agent,
            source_run_id=payload.source_run_id,
            source_refs=refs,
            expires_at=payload.expires_at,
        )
        self.repo.add(row)

        if supersede is not None:
            # Point old → new; old content remains immutable.
            supersede.superseded_by = row.id

        self.adapter.add(
            content=row.content,
            memory_id=row.id,
            organization_id=row.organization_id,
            user_id=row.user_id,
            metadata={
                "memory_type": row.memory_type,
                "project_id": str(row.project_id) if row.project_id else None,
                "review_status": row.review_status,
            },
        )

        write_audit(
            self.db,
            organization_id=payload.organization_id,
            actor_user_id=actor_user_id,
            action="create",
            resource_type="memory",
            resource_id=row.id,
            detail={
                "memory_type": row.memory_type,
                "version": row.version,
                "review_status": row.review_status,
                "conflicts": [str(c) for c in conflicts],
                "adapter": self.adapter.mode,
            },
        )
        self.db.flush()
        self.db.refresh(row)
        return _to_record(row, conflict_with=conflicts)

    def search(self, query: MemorySearchQuery) -> list[MemorySearchHit]:
        rows = self.repo.search(
            organization_id=query.organization_id,
            query=query.query,
            project_id=query.project_id,
            memory_type=query.memory_type,
            include_pending=query.include_pending,
            include_superseded=query.include_superseded,
            limit=query.limit,
        )
        # Optionally enrich with Mem0 ordering hints.
        semantic = {
            str(item.get("memory_id") or item.get("metadata", {}).get("memory_id")): float(
                item.get("score") or 0.8
            )
            for item in self.adapter.search(
                query=query.query,
                organization_id=query.organization_id,
                limit=query.limit,
            )
            if isinstance(item, dict)
        }
        hits: list[MemorySearchHit] = []
        for row in rows:
            score = semantic.get(str(row.id), 1.0 if not query.query else 0.9)
            hits.append(
                MemorySearchHit(
                    memory=_to_record(row),
                    score=score,
                    source="postgres+mem0" if self.adapter.mode == "mem0" else "postgres",
                )
            )
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits

    def get(self, memory_id: UUID, organization_id: UUID) -> MemoryRecord | None:
        row = self.repo.get(memory_id, organization_id)
        return _to_record(row) if row else None

    def review(
        self,
        *,
        memory_id: UUID,
        organization_id: UUID,
        status: str,
        actor_user_id: UUID | None,
    ) -> MemoryRecord:
        if status not in {"approved", "rejected"}:
            raise ValueError("审核状态必须是 approved 或 rejected")
        row = self.repo.get(memory_id, organization_id)
        if row is None:
            raise ValueError("记忆不存在")
        if row.superseded_by is not None:
            raise ValueError("已被新版本替代的记忆不可审核")
        row.review_status = status
        write_audit(
            self.db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action="review",
            resource_type="memory",
            resource_id=row.id,
            detail={"review_status": status},
        )
        self.db.flush()
        self.db.refresh(row)
        return _to_record(row)

    def revoke(
        self,
        *,
        memory_id: UUID,
        organization_id: UUID,
        actor_user_id: UUID | None,
    ) -> MemoryRecord:
        row = self.repo.get(memory_id, organization_id)
        if row is None:
            raise ValueError("记忆不存在")
        row.review_status = "revoked"
        self.adapter.delete(memory_id=row.id, organization_id=organization_id)
        write_audit(
            self.db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action="revoke",
            resource_type="memory",
            resource_id=row.id,
            detail={},
        )
        self.db.flush()
        self.db.refresh(row)
        return _to_record(row)
