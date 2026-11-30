"""LangGraph checkpointer factory."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from langgraph.checkpoint.memory import MemorySaver

from backend.config import get_settings


@contextmanager
def open_checkpointer() -> Iterator[Any]:
    """Prefer Postgres checkpointer; fall back to in-memory for tests/dev."""
    settings = get_settings()
    if settings.orchestration_use_memory_checkpointer:
        yield MemorySaver()
        return

    url = settings.langgraph_checkpoint_url or ""
    if not url:
        db = settings.database_url
        if db.startswith("postgresql+psycopg://"):
            url = db.replace("postgresql+psycopg://", "postgresql://", 1)
        else:
            url = db

    try:
        from langgraph.checkpoint.postgres import PostgresSaver

        with PostgresSaver.from_conn_string(url) as saver:
            saver.setup()
            yield saver
            return
    except Exception:
        # Tests / environments without checkpoint tables stay functional.
        yield MemorySaver()
