"""P3 shared memory: cross-agent recall + no silent overwrite of important facts."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(client: TestClient) -> tuple[str, dict]:
    resp = client.post(
        "/auth/register",
        json={
            "organization_name": "记忆测试",
            "organization_slug": "mem-test",
            "email": "owner@mem.example",
            "password": "password123",
            "display_name": "记忆管理员",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], {"Authorization": f"Bearer {data['access_token']}"}


def test_two_agents_share_searchable_memory_via_pipeline(client: TestClient) -> None:
    _, headers = _auth(client)
    project = client.post("/projects", headers=headers, json={"name": "记忆项目"}).json()
    task = client.post(
        "/tasks",
        headers=headers,
        json={
            "project_id": project["id"],
            "title": "共享记忆验证",
            "goal": "验证调研者写入、分析师检索共享记忆",
        },
    ).json()

    ran = client.post(f"/tasks/{task['id']}/run", headers=headers, json={"locale": "zh-CN"})
    assert ran.status_code == 200, ran.text
    assert ran.json()["status"] == "COMPLETED"

    # Research wrote experience memory; searchable by Analyst and via API.
    hits = client.get("/memories", headers=headers, params={"q": "调研", "include_pending": False})
    assert hits.status_code == 200, hits.text
    body = hits.json()
    assert len(body) >= 1
    assert any("调研记忆" in h["memory"]["content"] for h in body)

    # Worker outputs should show analyst recalled memory.
    workers = ran.json()["result"]["workers"]
    analyst_bucket = next(
        (v for v in workers.values() if v.get("role") == "analyst"),
        None,
    )
    assert analyst_bucket is not None
    assert analyst_bucket.get("memory_hits"), "分析师应检索到共享记忆"


def test_important_memory_not_silently_overwritten(client: TestClient) -> None:
    _, headers = _auth(client)
    project = client.post("/projects", headers=headers, json={"name": "事实库"}).json()

    first = client.post(
        "/memories",
        headers=headers,
        json={
            "content": "客户默认结算币种为人民币",
            "memory_type": "verified_fact",
            "project_id": project["id"],
            "auto_approve": True,
        },
    )
    assert first.status_code == 201, first.text
    first_body = first.json()
    assert first_body["review_status"] == "approved"
    assert first_body["version"] == 1
    original_id = first_body["id"]
    original_content = first_body["content"]

    # Conflicting important fact → new pending record + conflict refs; old unchanged.
    second = client.post(
        "/memories",
        headers=headers,
        json={
            "content": "客户默认结算币种为美元",
            "memory_type": "verified_fact",
            "project_id": project["id"],
            "auto_approve": True,
        },
    )
    assert second.status_code == 201, second.text
    second_body = second.json()
    assert second_body["id"] != original_id
    assert second_body["review_status"] == "pending"
    assert original_id in [str(x) for x in second_body.get("conflict_with", [])] or any(
        "conflict" in str(ref) for ref in second_body.get("source_refs", [])
    )

    # Explicit version upgrade via supersede_id — still creates new row.
    third = client.post(
        "/memories",
        headers=headers,
        json={
            "content": "客户默认结算币种为人民币（含港币例外）",
            "memory_type": "verified_fact",
            "project_id": project["id"],
            "supersede_id": original_id,
            "auto_approve": True,
        },
    )
    assert third.status_code == 201, third.text
    assert third.json()["version"] == 2

    old = client.get(f"/memories/{original_id}", headers=headers)
    assert old.status_code == 200
    assert old.json()["content"] == original_content
    assert old.json()["superseded_by"] == third.json()["id"]


def test_memory_review_and_revoke(client: TestClient) -> None:
    _, headers = _auth(client)
    created = client.post(
        "/memories",
        headers=headers,
        json={"content": "待审核偏好：周报使用中文", "memory_type": "preference"},
    ).json()
    # owner auto_approve path may approve — force pending peer then review.
    mem_id = created["id"]
    if created["review_status"] != "pending":
        # create conflicting preference to stay pending
        created = client.post(
            "/memories",
            headers=headers,
            json={"content": "待审核偏好：周报使用英文", "memory_type": "preference"},
        ).json()
        mem_id = created["id"]
        assert created["review_status"] == "pending"

    reviewed = client.post(
        f"/memories/{mem_id}/review",
        headers=headers,
        json={"status": "approved"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["review_status"] == "approved"

    revoked = client.post(f"/memories/{mem_id}/revoke", headers=headers)
    assert revoked.status_code == 200
    assert revoked.json()["review_status"] == "revoked"
