"""Mem0 adapter with local fallback when API/embeddings are unavailable."""

from __future__ import annotations

import logging
import os
from typing import Any
from uuid import UUID

from backend.config import get_settings

logger = logging.getLogger(__name__)


class Mem0Adapter:
    """Thin wrapper around Mem0; degrades to no-op semantic index when unavailable."""

    def __init__(self) -> None:
        self._client: Any | None = None
        self._mode = "local"
        self._local: dict[str, list[dict[str, Any]]] = {}
        self._init_client()

    def _init_client(self) -> None:
        settings = get_settings()
        mode = getattr(settings, "mem0_mode", None) or os.getenv("MEM0_MODE", "library")
        api_key = os.getenv("MEM0_API_KEY") or getattr(settings, "mem0_api_key", None)
        if mode == "disabled":
            self._mode = "disabled"
            return
        if not api_key and not os.getenv("OPENAI_API_KEY"):
            # Library Mem0 typically needs an embedding provider.
            self._mode = "local"
            logger.info("Mem0 running in local fallback mode (no API key)")
            return
        try:
            from mem0 import Memory

            config: dict[str, Any] = {}
            if api_key and mode == "platform":
                # Platform/hosted path — keep optional.
                os.environ.setdefault("MEM0_API_KEY", api_key)
            self._client = Memory.from_config(config) if hasattr(Memory, "from_config") else Memory()
            self._mode = "mem0"
            logger.info("Mem0 client initialized")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Mem0 init failed, using local fallback: %s", exc)
            self._mode = "local"
            self._client = None

    @property
    def mode(self) -> str:
        return self._mode

    def add(
        self,
        *,
        content: str,
        memory_id: UUID,
        organization_id: UUID,
        user_id: UUID | None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = {
            "memory_id": str(memory_id),
            "organization_id": str(organization_id),
            "content": content,
            "metadata": metadata or {},
        }
        if self._mode == "mem0" and self._client is not None:
            try:
                result = self._client.add(
                    content,
                    user_id=str(user_id or organization_id),
                    metadata={**payload["metadata"], "memory_id": str(memory_id)},
                )
                return {"ok": True, "mode": "mem0", "result": result}
            except Exception as exc:  # noqa: BLE001
                logger.warning("Mem0 add failed, falling back to local: %s", exc)

        key = str(organization_id)
        self._local.setdefault(key, []).append(payload)
        return {"ok": True, "mode": "local", "result": payload}

    def search(
        self,
        *,
        query: str,
        organization_id: UUID,
        user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        if self._mode == "mem0" and self._client is not None and query.strip():
            try:
                raw = self._client.search(
                    query,
                    user_id=str(user_id or organization_id),
                    limit=limit,
                )
                results = raw.get("results", raw) if isinstance(raw, dict) else raw
                return list(results or [])
            except Exception as exc:  # noqa: BLE001
                logger.warning("Mem0 search failed, falling back to local: %s", exc)

        items = self._local.get(str(organization_id), [])
        q = query.strip().lower()
        if not q:
            return items[:limit]
        scored = []
        for item in items:
            text = str(item.get("content") or "").lower()
            if q in text:
                scored.append({**item, "score": 1.0})
        return scored[:limit]

    def delete(self, *, memory_id: UUID, organization_id: UUID) -> None:
        key = str(organization_id)
        self._local[key] = [
            item for item in self._local.get(key, []) if item.get("memory_id") != str(memory_id)
        ]


_adapter: Mem0Adapter | None = None


def get_mem0_adapter() -> Mem0Adapter:
    global _adapter
    if _adapter is None:
        _adapter = Mem0Adapter()
    return _adapter
