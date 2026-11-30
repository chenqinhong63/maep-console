"""P1 API integration tests against PostgreSQL."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register(client: TestClient, slug: str = "acme") -> dict:
    resp = client.post(
        "/auth/register",
        json={
            "organization_name": "Acme Corp",
            "organization_slug": slug,
            "email": f"owner@{slug}.example",
            "password": "password123",
            "display_name": "Owner",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_login_and_me(client: TestClient) -> None:
    data = _register(client)
    assert "access_token" in data
    assert data["user"]["role"] == "owner"

    login = client.post(
        "/auth/login",
        json={"email": "owner@acme.example", "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/auth/me", headers=_auth_headers(token))
    assert me.status_code == 200
    assert me.json()["email"] == "owner@acme.example"

    unauth = client.get("/auth/me")
    assert unauth.status_code == 401


def test_project_task_crud_and_agents_seed(client: TestClient) -> None:
    data = _register(client)
    headers = _auth_headers(data["access_token"])

    agents = client.get("/agents", headers=headers)
    assert agents.status_code == 200
    roles = {a["role_key"] for a in agents.json()}
    assert roles == {
        "manager",
        "planner",
        "research",
        "analyst",
        "executor",
        "reviewer",
        "knowledge",
        "reporter",
    }

    project = client.post(
        "/projects",
        headers=headers,
        json={"name": "Demo", "description": "First project"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    task = client.post(
        "/tasks",
        headers=headers,
        json={
            "project_id": project_id,
            "title": "Ship P1",
            "goal": "Persist org/user/project/task via API",
        },
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]
    assert task.json()["status"] == "PENDING"

    updated = client.patch(
        f"/tasks/{task_id}",
        headers=headers,
        json={"status": "RUNNING"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "RUNNING"
    assert updated.json()["started_at"] is not None

    listed = client.get("/tasks", headers=headers, params={"project_id": project_id})
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_audit_logs_written_on_create(client: TestClient) -> None:
    data = _register(client, slug="auditco")
    headers = _auth_headers(data["access_token"])
    client.post("/projects", headers=headers, json={"name": "Audited"})

    from sqlalchemy import create_engine, text
    import os

    url = os.environ["DATABASE_URL"]
    engine = create_engine(url)
    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM audit_logs")).scalar_one()
    assert count >= 3  # org + user + project
