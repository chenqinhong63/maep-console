"""RAGFlow adapter with local HTTP/SDK attempt and deterministic local fallback."""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

import httpx

from backend.config import get_settings

logger = logging.getLogger(__name__)


class RAGFlowAdapter:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = (getattr(settings, "ragflow_base_url", None) or "").rstrip("/")
        self.api_key = getattr(settings, "ragflow_api_key", None) or ""
        self.timeout = float(getattr(settings, "ragflow_timeout_seconds", 30) or 30)
        self._mode = "local"
        if self.base_url and self.api_key:
            if self._ping():
                self._mode = "ragflow"
            else:
                logger.warning("RAGFlow unreachable; using local knowledge fallback")
        else:
            logger.info("RAGFlow credentials missing; using local knowledge fallback")

    @property
    def mode(self) -> str:
        return self._mode

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def _ping(self) -> bool:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                # Common health-ish endpoint; tolerate 401/404 as "reachable".
                resp = client.get(f"{self.base_url}/api/v1/datasets", headers=self._headers())
                return resp.status_code < 500
        except Exception as exc:  # noqa: BLE001
            logger.warning("RAGFlow ping failed: %s", exc)
            return False

    def create_dataset(self, name: str, description: str | None = None) -> str | None:
        if self._mode != "ragflow":
            return None
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base_url}/api/v1/datasets",
                    headers=self._headers(),
                    json={"name": name, "description": description or ""},
                )
                if resp.status_code >= 400:
                    logger.warning("RAGFlow create dataset failed: %s", resp.text)
                    return None
                data = resp.json()
                return str(data.get("data", data).get("id") or data.get("id") or "") or None
        except Exception as exc:  # noqa: BLE001
            logger.warning("RAGFlow create_dataset error: %s", exc)
            return None

    def upload_document(
        self,
        *,
        dataset_id: str,
        name: str,
        content: str,
    ) -> str | None:
        if self._mode != "ragflow":
            return None
        try:
            with httpx.Client(timeout=self.timeout) as client:
                files = {"file": (name, content.encode("utf-8"), "text/plain")}
                resp = client.post(
                    f"{self.base_url}/api/v1/datasets/{dataset_id}/documents",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    files=files,
                )
                if resp.status_code >= 400:
                    logger.warning("RAGFlow upload failed: %s", resp.text)
                    return None
                data = resp.json()
                payload = data.get("data", data)
                if isinstance(payload, list) and payload:
                    return str(payload[0].get("id") or "")
                return str(payload.get("id") or "") or None
        except Exception as exc:  # noqa: BLE001
            logger.warning("RAGFlow upload error: %s", exc)
            return None

    def retrieve(
        self,
        *,
        query: str,
        dataset_ids: list[str],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        if self._mode != "ragflow" or not dataset_ids:
            return []
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base_url}/api/v1/retrieval",
                    headers=self._headers(),
                    json={
                        "question": query,
                        "dataset_ids": dataset_ids,
                        "similarity_threshold": 0.1,
                        "vector_similarity_weight": 0.3,
                        "top_k": top_k,
                    },
                )
                if resp.status_code >= 400:
                    logger.warning("RAGFlow retrieve failed: %s", resp.text)
                    return []
                data = resp.json()
                chunks = data.get("data", data).get("chunks") or data.get("chunks") or []
                return list(chunks)
        except Exception as exc:  # noqa: BLE001
            logger.warning("RAGFlow retrieve error: %s", exc)
            return []


_adapter: RAGFlowAdapter | None = None


def get_ragflow_adapter() -> RAGFlowAdapter:
    global _adapter
    if _adapter is None:
        _adapter = RAGFlowAdapter()
    return _adapter


def reset_ragflow_adapter() -> None:
    global _adapter
    _adapter = None
