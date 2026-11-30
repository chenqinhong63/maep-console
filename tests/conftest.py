"""Pytest fixtures for API integration tests."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

# Force test DB before importing app settings / engine.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://maep:maep_dev_password@127.0.0.1:5432/maep_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["ORCHESTRATION_USE_MEMORY_CHECKPOINTER"] = "true"
os.environ.setdefault(
    "APP_SECRET_KEY",
    "test-secret-key-not-for-production-use",
)

from backend.api.main import create_app  # noqa: E402
from backend.config import get_settings  # noqa: E402
from backend.database.session import get_db  # noqa: E402

get_settings.cache_clear()


def _alembic_upgrade() -> None:
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, future=True)
    with eng.connect() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
        conn.commit()
    _alembic_upgrade()
    yield eng
    eng.dispose()


@pytest.fixture()
def db(engine) -> Generator[Session, None, None]:
    connection = engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(bind=connection, autoflush=False, autocommit=False)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(engine) -> Generator[TestClient, None, None]:
    """HTTP client with schema wiped between tests via truncate."""
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                TRUNCATE TABLE
                  monitoring_traces,
                  knowledge_documents, knowledge_bases,
                  agent_messages, agent_runs, task_artifacts, subtasks, approvals,
                  memories, audit_logs, agent_configs, agents, tasks, projects,
                  users, tool_registry, organizations
                RESTART IDENTITY CASCADE
                """
            )
        )

    app = create_app()
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def _override_db() -> Generator[Session, None, None]:
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
