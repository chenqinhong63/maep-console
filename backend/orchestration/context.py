"""Runtime context for orchestration (DB-backed tools)."""

from __future__ import annotations

from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.tools.memory_tool import MemoryTool

memory_tool_var: ContextVar[MemoryTool | None] = ContextVar("memory_tool", default=None)


def get_memory_tool() -> MemoryTool | None:
    return memory_tool_var.get()
