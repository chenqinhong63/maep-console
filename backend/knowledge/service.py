"""KnowledgeService: platform metadata + RAGFlow/local retrieve with citations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.database.models import KnowledgeBase, KnowledgeDocument
from backend.knowledge.ragflow_adapter import RAGFlowAdapter, get_ragflow_adapter
from backend.knowledge.types import (
    Citation,
    KnowledgeBaseRecord,
    KnowledgeDocumentRecord,
    RetrieveHit,
)
from backend.services.audit import write_audit


def _kb_record(row: KnowledgeBase) -> KnowledgeBaseRecord:
    return KnowledgeBaseRecord.model_validate(row)


def _doc_record(row: KnowledgeDocument) -> KnowledgeDocumentRecord:
    preview = row.content[:240] + ("…" if len(row.content) > 240 else "")
    return KnowledgeDocumentRecord(
        id=row.id,
        knowledge_base_id=row.knowledge_base_id,
        name=row.name,
        parse_status=row.parse_status,
        content_preview=preview,
        ragflow_document_id=row.ragflow_document_id,
        error=row.error,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class KnowledgeService:
    def __init__(self, db: Session, adapter: RAGFlowAdapter | None = None) -> None:
        self.db = db
        self.adapter = adapter or get_ragflow_adapter()

    @property
    def mode(self) -> str:
        return self.adapter.mode

    def create_knowledge_base(
        self,
        *,
        organization_id: UUID,
        name: str,
        description: str | None = None,
        project_id: UUID | None = None,
        actor_user_id: UUID | None = None,
    ) -> KnowledgeBaseRecord:
        dataset_id = self.adapter.create_dataset(name, description)
        row = KnowledgeBase(
            organization_id=organization_id,
            project_id=project_id,
            name=name,
            description=description,
            status="active",
            ragflow_dataset_id=dataset_id,
        )
        self.db.add(row)
        self.db.flush()
        write_audit(
            self.db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action="create",
            resource_type="knowledge_base",
            resource_id=row.id,
            detail={"name": name, "adapter": self.adapter.mode},
        )
        self.db.flush()
        self.db.refresh(row)
        return _kb_record(row)

    def list_knowledge_bases(
        self,
        *,
        organization_id: UUID,
        project_id: UUID | None = None,
    ) -> list[KnowledgeBaseRecord]:
        stmt = select(KnowledgeBase).where(KnowledgeBase.organization_id == organization_id)
        if project_id is not None:
            stmt = stmt.where(
                or_(KnowledgeBase.project_id == project_id, KnowledgeBase.project_id.is_(None))
            )
        stmt = stmt.order_by(KnowledgeBase.created_at.desc())
        return [_kb_record(r) for r in self.db.scalars(stmt).all()]

    def get_knowledge_base(
        self, *, knowledge_base_id: UUID, organization_id: UUID
    ) -> KnowledgeBase | None:
        row = self.db.get(KnowledgeBase, knowledge_base_id)
        if row is None or row.organization_id != organization_id:
            return None
        return row

    def upload_document(
        self,
        *,
        organization_id: UUID,
        knowledge_base_id: UUID,
        name: str,
        content: str,
        metadata: dict | None = None,
        actor_user_id: UUID | None = None,
    ) -> KnowledgeDocumentRecord:
        kb = self.get_knowledge_base(
            knowledge_base_id=knowledge_base_id, organization_id=organization_id
        )
        if kb is None:
            raise ValueError("知识库不存在")

        external_id = None
        parse_status = "ready"
        error = None
        if kb.ragflow_dataset_id and self.adapter.mode == "ragflow":
            external_id = self.adapter.upload_document(
                dataset_id=kb.ragflow_dataset_id,
                name=name,
                content=content,
            )
            parse_status = "ready" if external_id else "failed"
            if not external_id:
                error = "RAGFlow 上传失败，已保留本地副本供检索"
                parse_status = "ready"  # local content still searchable

        doc = KnowledgeDocument(
            knowledge_base_id=kb.id,
            name=name,
            content=content,
            parse_status=parse_status,
            ragflow_document_id=external_id,
            error=error,
            metadata_=metadata or {},
        )
        self.db.add(doc)
        self.db.flush()
        write_audit(
            self.db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action="upload",
            resource_type="knowledge_document",
            resource_id=doc.id,
            detail={"name": name, "parse_status": parse_status, "adapter": self.adapter.mode},
        )
        self.db.flush()
        self.db.refresh(doc)
        return _doc_record(doc)

    def list_documents(
        self, *, organization_id: UUID, knowledge_base_id: UUID
    ) -> list[KnowledgeDocumentRecord]:
        kb = self.get_knowledge_base(
            knowledge_base_id=knowledge_base_id, organization_id=organization_id
        )
        if kb is None:
            raise ValueError("知识库不存在")
        rows = self.db.scalars(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.knowledge_base_id == knowledge_base_id)
            .order_by(KnowledgeDocument.created_at.desc())
        ).all()
        return [_doc_record(r) for r in rows]

    def retrieve(
        self,
        *,
        organization_id: UUID,
        query: str,
        knowledge_base_id: UUID | None = None,
        project_id: UUID | None = None,
        top_k: int = 5,
    ) -> list[RetrieveHit]:
        stmt = select(KnowledgeBase).where(
            KnowledgeBase.organization_id == organization_id,
            KnowledgeBase.status == "active",
        )
        if knowledge_base_id is not None:
            stmt = stmt.where(KnowledgeBase.id == knowledge_base_id)
        elif project_id is not None:
            stmt = stmt.where(
                or_(KnowledgeBase.project_id == project_id, KnowledgeBase.project_id.is_(None))
            )
        kbs = list(self.db.scalars(stmt).all())
        if not kbs:
            return []

        # Prefer RAGFlow remote retrieve when datasets exist.
        dataset_ids = [kb.ragflow_dataset_id for kb in kbs if kb.ragflow_dataset_id]
        remote_chunks = self.adapter.retrieve(
            query=query, dataset_ids=[d for d in dataset_ids if d], top_k=top_k
        )
        if remote_chunks:
            hits: list[RetrieveHit] = []
            for chunk in remote_chunks[:top_k]:
                content = str(chunk.get("content") or chunk.get("text") or "")
                doc_name = str(chunk.get("document_keyword") or chunk.get("docnm_kwd") or "远程文档")
                kb = kbs[0]
                # Best-effort map; local citation still produced.
                fake_doc_id = kb.id  # fallback id namespace
                hits.append(
                    RetrieveHit(
                        content=content,
                        citation=Citation(
                            document_id=fake_doc_id,
                            document_name=doc_name,
                            knowledge_base_id=kb.id,
                            snippet=content[:500],
                            score=float(chunk.get("similarity") or chunk.get("score") or 0.8),
                            external_ref=str(chunk.get("document_id") or "") or None,
                        ),
                    )
                )
            return hits

        # Local keyword retrieve with citations.
        kb_ids = [kb.id for kb in kbs]
        docs = list(
            self.db.scalars(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.knowledge_base_id.in_(kb_ids),
                    KnowledgeDocument.parse_status == "ready",
                )
            ).all()
        )
        q = query.strip().lower()
        scored: list[tuple[float, KnowledgeDocument, KnowledgeBase]] = []
        kb_map = {kb.id: kb for kb in kbs}
        for doc in docs:
            text = doc.content.lower()
            score = _local_match_score(text, q)
            if score <= 0:
                continue
            scored.append((score, doc, kb_map[doc.knowledge_base_id]))
        scored.sort(key=lambda x: x[0], reverse=True)

        results: list[RetrieveHit] = []
        for score, doc, kb in scored[:top_k]:
            snippet = _extract_snippet(doc.content, query)
            results.append(
                RetrieveHit(
                    content=snippet,
                    citation=Citation(
                        document_id=doc.id,
                        document_name=doc.name,
                        knowledge_base_id=kb.id,
                        snippet=snippet,
                        score=float(score),
                        external_ref=doc.ragflow_document_id,
                    ),
                )
            )
        return results


def _local_match_score(text: str, query: str) -> float:
    """Keyword / Chinese n-gram overlap for local fallback retrieve."""
    q = query.strip().lower()
    if not q:
        return 0.5
    if q in text:
        return 1.0 + min(text.count(q), 5) * 0.05
    tokens = [t for t in q.replace("，", " ").replace("。", " ").replace(",", " ").split() if t]
    if len(tokens) > 1:
        hit_n = sum(1 for t in tokens if t in text)
        return hit_n / len(tokens) if hit_n else 0.0
    # Continuous Chinese query: score by longest matching substring ratio.
    best = 0.0
    max_n = min(12, len(q))
    for n in range(max_n, 1, -1):
        for i in range(0, len(q) - n + 1):
            gram = q[i : i + n]
            if gram in text:
                best = max(best, n / len(q))
        if best >= 0.35:
            break
    return best


def _extract_snippet(content: str, query: str, window: int = 180) -> str:
    lower = content.lower()
    q = query.strip().lower()
    idx = lower.find(q) if q else 0
    if idx < 0:
        tokens = [t for t in q.replace("，", " ").split() if t]
        idx = next((lower.find(t) for t in tokens if lower.find(t) >= 0), 0)
        if idx < 0:
            idx = 0
    start = max(0, idx - window // 3)
    end = min(len(content), start + window)
    snippet = content[start:end].strip()
    if start > 0:
        snippet = "…" + snippet
    if end < len(content):
        snippet = snippet + "…"
    return snippet
