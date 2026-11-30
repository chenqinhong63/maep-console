"""Migration / model smoke checks."""

from __future__ import annotations

from pathlib import Path

from backend.database.base import Base
from backend.database import models  # noqa: F401


def test_fourteen_tables_registered() -> None:
    tables = set(Base.metadata.tables)
    expected = {
        "organizations",
        "users",
        "projects",
        "agents",
        "agent_configs",
        "tasks",
        "subtasks",
        "agent_runs",
        "agent_messages",
        "task_artifacts",
        "memories",
        "approvals",
        "audit_logs",
        "tool_registry",
    }
    assert expected.issubset(tables)


def test_initial_migration_file_exists() -> None:
    versions = Path("migrations/versions")
    files = list(versions.glob("*0001_initial_schema.py"))
    assert files, "expected migrations/versions/*0001_initial_schema.py"
