"""Langfuse adapter with explicit local mock when disabled / misconfigured."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from backend.config import get_settings

logger = logging.getLogger(__name__)

# Rough mock pricing for local mode (USD / 1K tokens)
_MOCK_PROMPT_RATE = 0.00015
_MOCK_COMPLETION_RATE = 0.0006


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    # Approx: CJK ~1 token/char, latin ~0.25
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = max(0, len(text) - cjk)
    return max(1, cjk + other // 4)


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    return round(
        prompt_tokens / 1000 * _MOCK_PROMPT_RATE + completion_tokens / 1000 * _MOCK_COMPLETION_RATE,
        6,
    )


class LangfuseAdapter:
    def __init__(self) -> None:
        settings = get_settings()
        self.enabled = bool(getattr(settings, "langfuse_enabled", False))
        self.public_key = getattr(settings, "langfuse_public_key", "") or ""
        self.secret_key = getattr(settings, "langfuse_secret_key", "") or ""
        self.base_url = getattr(settings, "langfuse_base_url", "") or ""
        self._client: Any | None = None
        self._mode = "local"
        if self.enabled and self.public_key and self.secret_key:
            try:
                from langfuse import Langfuse

                self._client = Langfuse(
                    public_key=self.public_key,
                    secret_key=self.secret_key,
                    host=self.base_url or None,
                )
                self._mode = "langfuse"
                logger.info("Langfuse client initialized")
            except Exception as exc:  # noqa: BLE001
                logger.warning("Langfuse init failed, using local mock: %s", exc)
                self._mode = "local"
                self._client = None
        else:
            logger.info("Langfuse disabled or missing keys; local mock traces enabled")

    @property
    def mode(self) -> str:
        return self._mode

    def start_task_trace(
        self,
        *,
        name: str,
        task_id: str,
        organization_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        trace_id = str(uuid.uuid4())
        meta = {"task_id": task_id, "organization_id": organization_id, **(metadata or {})}
        if self._mode == "langfuse" and self._client is not None:
            try:
                trace = self._client.trace(id=trace_id, name=name, metadata=meta)
                return {
                    "trace_id": getattr(trace, "id", None) or trace_id,
                    "mode": "langfuse",
                    "spans": [],
                }
            except Exception as exc:  # noqa: BLE001
                logger.warning("Langfuse trace failed: %s", exc)
        return {"trace_id": f"local-{trace_id}", "mode": "local", "spans": [], "metadata": meta}

    def add_span(
        self,
        trace: dict[str, Any],
        *,
        name: str,
        input_payload: dict[str, Any] | None = None,
        output_payload: dict[str, Any] | None = None,
        status: str = "ok",
        model: str = "mock-llm",
    ) -> dict[str, Any]:
        prompt_text = str((input_payload or {}).get("goal") or (input_payload or {}).get("title") or "")
        out_text = str(output_payload or "")
        prompt_tokens = estimate_tokens(prompt_text) + 40
        completion_tokens = estimate_tokens(out_text) + 60
        cost = estimate_cost(prompt_tokens, completion_tokens)
        span = {
            "span_id": str(uuid.uuid4()),
            "name": name,
            "status": status,
            "model": model,
            "input": input_payload or {},
            "output": output_payload or {},
            "token_usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
            "cost_usd": cost,
        }
        if self._mode == "langfuse" and self._client is not None:
            try:
                self._client.generation(
                    trace_id=trace["trace_id"],
                    name=name,
                    model=model,
                    input=input_payload,
                    output=output_payload,
                    usage={
                        "input": prompt_tokens,
                        "output": completion_tokens,
                        "total": prompt_tokens + completion_tokens,
                        "unit": "TOKENS",
                    },
                    metadata={"status": status, "cost_usd": cost},
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Langfuse generation failed: %s", exc)
                span["langfuse_error"] = str(exc)
        trace.setdefault("spans", []).append(span)
        return span

    def score(
        self,
        trace: dict[str, Any],
        *,
        name: str,
        value: float,
        comment: str | None = None,
    ) -> dict[str, Any]:
        entry = {"name": name, "value": value, "comment": comment}
        if self._mode == "langfuse" and self._client is not None:
            try:
                self._client.score(trace_id=trace["trace_id"], name=name, value=value, comment=comment)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Langfuse score failed: %s", exc)
                entry["langfuse_error"] = str(exc)
        trace.setdefault("scores", []).append(entry)
        return entry

    def flush(self) -> None:
        if self._client is not None:
            try:
                self._client.flush()
            except Exception:  # noqa: BLE001
                pass


_adapter: LangfuseAdapter | None = None


def get_langfuse_adapter() -> LangfuseAdapter:
    global _adapter
    if _adapter is None:
        _adapter = LangfuseAdapter()
    return _adapter


def reset_langfuse_adapter() -> None:
    global _adapter
    _adapter = None
