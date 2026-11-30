"""P2 orchestration end-to-end (mock LLM)."""

from __future__ import annotations

import os

os.environ["ORCHESTRATION_USE_MEMORY_CHECKPOINTER"] = "true"

from fastapi.testclient import TestClient


def _register(client: TestClient) -> str:
    resp = client.post(
        "/auth/register",
        json={
            "organization_name": "编排测试",
            "organization_slug": "orch-test",
            "email": "owner@orch.example",
            "password": "password123",
            "display_name": "负责人",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


def test_task_pipeline_completes_with_mock_agents(client: TestClient) -> None:
    token = _register(client)
    headers = {"Authorization": f"Bearer {token}"}

    project = client.post("/projects", headers=headers, json={"name": "演示项目", "description": "P2"})
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    task = client.post(
        "/tasks",
        headers=headers,
        json={
            "project_id": project_id,
            "title": "完成季度方案",
            "goal": "产出一份可用于评审的中文方案摘要",
        },
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]

    ran = client.post(f"/tasks/{task_id}/run", headers=headers, json={"locale": "zh-CN"})
    assert ran.status_code == 200, ran.text
    body = ran.json()
    assert body["status"] == "COMPLETED"
    assert body["result"] is not None
    assert body["result"]["report"]["title"].startswith("任务报告")

    subs = client.get(f"/tasks/{task_id}/subtasks", headers=headers)
    assert subs.status_code == 200
    assert len(subs.json()) >= 4

    runs = client.get(f"/tasks/{task_id}/runs", headers=headers)
    assert runs.status_code == 200
    assert len(runs.json()) >= 4
