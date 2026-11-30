"""P4 knowledge base: upload then retrieve with citations (local RAGFlow fallback)."""

from __future__ import annotations

from fastapi.testclient import TestClient


DOC = """企业差旅政策（节选）
1. 国内出差优先高铁二等座。
2. 住宿标准：一线城市不超过 600 元/晚。
3. 报销需在出差结束后 7 个工作日内提交。
"""


def _auth(client: TestClient) -> dict:
    resp = client.post(
        "/auth/register",
        json={
            "organization_name": "知识库测试",
            "organization_slug": "kb-test",
            "email": "owner@kb.example",
            "password": "password123",
            "display_name": "知识管理员",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_upload_then_retrieve_with_citation(client: TestClient) -> None:
    headers = _auth(client)
    status = client.get("/knowledge/status", headers=headers)
    assert status.status_code == 200
    assert status.json()["adapter_mode"] in {"local", "ragflow"}

    project = client.post("/projects", headers=headers, json={"name": "知识项目"}).json()
    kb = client.post(
        "/knowledge/bases",
        headers=headers,
        json={"name": "差旅制度库", "description": "内部政策", "project_id": project["id"]},
    )
    assert kb.status_code == 201, kb.text
    kb_id = kb.json()["id"]

    uploaded = client.post(
        f"/knowledge/bases/{kb_id}/documents",
        headers=headers,
        json={"name": "差旅政策.txt", "content": DOC},
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["parse_status"] == "ready"
    doc_id = uploaded.json()["id"]

    hits = client.post(
        "/knowledge/retrieve",
        headers=headers,
        json={"query": "住宿标准", "knowledge_base_id": kb_id, "top_k": 3},
    )
    assert hits.status_code == 200, hits.text
    body = hits.json()
    assert len(body) >= 1
    assert "600" in body[0]["content"] or "住宿" in body[0]["content"]
    citation = body[0]["citation"]
    assert citation["document_id"] == doc_id
    assert citation["document_name"] == "差旅政策.txt"
    assert citation["knowledge_base_id"] == kb_id
    assert citation["snippet"]


def test_knowledge_agent_returns_citations_in_pipeline(client: TestClient) -> None:
    headers = _auth(client)
    project = client.post("/projects", headers=headers, json={"name": "编排知识"}).json()
    kb = client.post(
        "/knowledge/bases",
        headers=headers,
        json={"name": "政策库", "project_id": project["id"]},
    ).json()
    client.post(
        f"/knowledge/bases/{kb['id']}/documents",
        headers=headers,
        json={"name": "差旅政策.txt", "content": DOC},
    )

    task = client.post(
        "/tasks",
        headers=headers,
        json={
            "project_id": project["id"],
            "title": "查询住宿标准",
            "goal": "住宿标准一线城市限额是多少",
        },
    ).json()
    ran = client.post(f"/tasks/{task['id']}/run", headers=headers, json={"locale": "zh-CN"})
    assert ran.status_code == 200, ran.text
    assert ran.json()["status"] == "COMPLETED"
    workers = ran.json()["result"]["workers"]
    knowledge_bucket = next((v for v in workers.values() if v.get("role") == "knowledge"), None)
    assert knowledge_bucket is not None
    citations = knowledge_bucket.get("citations") or knowledge_bucket.get("knowledge_hits") or []
    assert citations, "Knowledge Agent 应返回带来源引用的检索结果"
    assert citations[0]["citation"]["document_name"]
