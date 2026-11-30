"""P6 governance: approvals, retry, RBAC, tool gateway, audit."""

from __future__ import annotations

import os

os.environ["ORCHESTRATION_USE_MEMORY_CHECKPOINTER"] = "true"

from fastapi.testclient import TestClient


def _register(client: TestClient, slug: str = "gov-test") -> tuple[str, dict]:
    resp = client.post(
        "/auth/register",
        json={
            "organization_name": "治理测试",
            "organization_slug": slug,
            "email": f"owner@{slug}.example",
            "password": "password123",
            "display_name": "负责人",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    return body["access_token"], body["user"]


def _project_and_task(client: TestClient, headers: dict, require_approval: bool = False) -> str:
    project = client.post("/projects", headers=headers, json={"name": "治理项目"})
    assert project.status_code == 201, project.text
    task = client.post(
        "/tasks",
        headers=headers,
        json={
            "project_id": project.json()["id"],
            "title": "需审批任务" if require_approval else "普通任务",
            "goal": "验证企业级治理能力",
            "require_approval": require_approval,
        },
    )
    assert task.status_code == 201, task.text
    return task.json()["id"]


def test_approval_gate_and_decide_resume(client: TestClient) -> None:
    token, _ = _register(client, "gov-approval")
    headers = {"Authorization": f"Bearer {token}"}
    task_id = _project_and_task(client, headers, require_approval=True)

    ran = client.post(f"/tasks/{task_id}/run", headers=headers, json={"locale": "zh-CN"})
    assert ran.status_code == 200, ran.text
    assert ran.json()["status"] == "WAITING_APPROVAL"

    pending = client.get("/approvals?status=pending", headers=headers)
    assert pending.status_code == 200, pending.text
    items = pending.json()
    assert len(items) >= 1
    approval_id = items[0]["id"]

    blocked = client.post(f"/tasks/{task_id}/run", headers=headers, json={"locale": "zh-CN"})
    assert blocked.status_code == 400

    decided = client.post(
        f"/approvals/{approval_id}/decide",
        headers=headers,
        json={"decision": "approved", "comment": "同意执行", "auto_resume": True},
    )
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "approved"

    task = client.get(f"/tasks/{task_id}", headers=headers)
    assert task.status_code == 200
    assert task.json()["status"] == "COMPLETED"


def test_viewer_cannot_run_task(client: TestClient) -> None:
    token, _ = _register(client, "gov-rbac")
    headers = {"Authorization": f"Bearer {token}"}
    task_id = _project_and_task(client, headers)

    viewer = client.post(
        "/users",
        headers=headers,
        json={
            "email": "viewer@gov-rbac.example",
            "password": "password123",
            "display_name": "只读员",
            "role": "viewer",
        },
    )
    assert viewer.status_code == 201, viewer.text

    login = client.post(
        "/auth/login",
        json={"email": "viewer@gov-rbac.example", "password": "password123"},
    )
    assert login.status_code == 200, login.text
    vheaders = {"Authorization": f"Bearer {login.json()['access_token']}"}

    denied = client.post(f"/tasks/{task_id}/run", headers=vheaders, json={"locale": "zh-CN"})
    assert denied.status_code == 403

    readable = client.get("/tasks", headers=vheaders)
    assert readable.status_code == 200


def test_tool_gateway_blocks_unauthorized_role(client: TestClient) -> None:
    token, _ = _register(client, "gov-tools")
    headers = {"Authorization": f"Bearer {token}"}

    tools = client.get("/tools", headers=headers)
    assert tools.status_code == 200
    names = {t["name"] for t in tools.json()}
    assert "mcp_demo" in names
    assert "http_request" in names

    # manager has empty allowlist → external mcp denied
    denied = client.post(
        "/tools/invoke",
        headers=headers,
        json={"tool_name": "mcp_demo", "agent_role": "manager", "dry_run": True},
    )
    assert denied.status_code == 403, denied.text

    allowed = client.post(
        "/tools/invoke",
        headers=headers,
        json={"tool_name": "mcp_demo", "agent_role": "executor", "dry_run": True},
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["ok"] is True


def test_retry_failed_task_and_audit_trail(client: TestClient) -> None:
    token, _ = _register(client, "gov-retry")
    headers = {"Authorization": f"Bearer {token}"}
    task_id = _project_and_task(client, headers)

    # Force FAILED via cancel path isn't retryable after cancel; patch status then retry.
    # Create a completed run first, then mark failed via update for retry path.
    ran = client.post(f"/tasks/{task_id}/run", headers=headers, json={"locale": "zh-CN"})
    assert ran.status_code == 200
    assert ran.json()["status"] == "COMPLETED"

    # Simulate failure recovery: update to FAILED then retry (fresh run).
    patched = client.patch(
        f"/tasks/{task_id}",
        headers=headers,
        json={"status": "FAILED", "error": "模拟失败"},
    )
    assert patched.status_code == 200, patched.text

    retried = client.post(
        f"/tasks/{task_id}/retry",
        headers=headers,
        json={"locale": "zh-CN", "resume": False},
    )
    assert retried.status_code == 200, retried.text
    body = retried.json()
    assert body["status"] == "COMPLETED"
    assert (body.get("result") or {}).get("recovery", {}).get("retry_count") == 1

    logs = client.get("/audit/logs?limit=100", headers=headers)
    assert logs.status_code == 200, logs.text
    actions = {row["action"] for row in logs.json()}
    assert "retry" in actions
    assert "run" in actions
    assert "create" in actions
