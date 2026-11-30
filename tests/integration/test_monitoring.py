"""P5 monitoring: local Langfuse mock traces, tokens/cost, summary & scores."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(client: TestClient) -> dict:
    resp = client.post(
        "/auth/register",
        json={
            "organization_name": "监控测试",
            "organization_slug": "mon-test",
            "email": "owner@mon.example",
            "password": "password123",
            "display_name": "观测员",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_task_run_creates_local_trace_with_tokens(client: TestClient) -> None:
    headers = _auth(client)
    status = client.get("/monitoring/status", headers=headers)
    assert status.status_code == 200
    assert status.json()["adapter_mode"] == "local"

    project = client.post("/projects", headers=headers, json={"name": "监控项目"}).json()
    task = client.post(
        "/tasks",
        headers=headers,
        json={
            "project_id": project["id"],
            "title": "观测任务",
            "goal": "验证本地 Mock 轨迹与成本字段",
        },
    ).json()
    ran = client.post(f"/tasks/{task['id']}/run", headers=headers, json={"locale": "zh-CN"})
    assert ran.status_code == 200, ran.text
    body = ran.json()
    assert body["status"] == "COMPLETED"
    obs = (body.get("result") or {}).get("observability") or {}
    assert obs.get("adapter_mode") == "local"
    assert obs.get("trace_id", "").startswith("local-")
    assert int(obs.get("span_count") or 0) >= 1

    traces = client.get("/monitoring/traces", headers=headers, params={"task_id": task["id"]})
    assert traces.status_code == 200, traces.text
    items = traces.json()
    assert len(items) >= 1
    trace = items[0]
    assert trace["adapter_mode"] == "local"
    assert trace["token_usage"]["total_tokens"] > 0
    assert float(trace["cost_usd"]) >= 0
    assert any(s.get("name") == "task_success" for s in trace.get("scores") or [])


def test_monitoring_summary_and_manual_score(client: TestClient) -> None:
    headers = _auth(client)
    project = client.post("/projects", headers=headers, json={"name": "汇总项目"}).json()
    task = client.post(
        "/tasks",
        headers=headers,
        json={"project_id": project["id"], "title": "汇总", "goal": "成功率统计"},
    ).json()
    client.post(f"/tasks/{task['id']}/run", headers=headers, json={"locale": "zh-CN"})

    summary = client.get("/monitoring/summary", headers=headers)
    assert summary.status_code == 200, summary.text
    data = summary.json()
    assert data["adapter_mode"] == "local"
    assert data["tasks"]["total"] >= 1
    assert data["tasks"]["success_rate"] >= 0
    assert data["tokens"]["total_tokens"] >= 0
    assert "total_usd" in data["cost"]

    traces = client.get("/monitoring/traces", headers=headers).json()
    trace_id = traces[0]["id"]
    scored = client.post(
        f"/monitoring/traces/{trace_id}/scores",
        headers=headers,
        json={"name": "human_rating", "value": 0.9, "comment": "人工评测"},
    )
    assert scored.status_code == 200, scored.text
    assert any(s.get("name") == "human_rating" for s in scored.json().get("scores") or [])
