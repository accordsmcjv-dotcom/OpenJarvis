"""API tests for Group 2 context notifications, quick capture, and smart replies."""

# fmt: off

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import include_all_routes
from openjarvis.tools.follow_up import FollowUpStore
from openjarvis.tools.workspace_assist import WorkspaceAssistStore
from openjarvis.tools.workspace_memory import WorkspaceMemoryStore


def make_client():
    app = FastAPI()
    include_all_routes(app)
    return TestClient(app)


def test_quick_capture_create_list_and_delete(tmp_path, monkeypatch):
    store = WorkspaceAssistStore(str(tmp_path / "assist.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_assist.get_workspace_assist_store",
        lambda: store,
    )
    client = make_client()
    try:
        created = client.post(
            "/v1/workspace/quick-captures",
            json={"title": "Supplier call", "content": "Ask for revised quote", "category": "task"},  # noqa: E501
        )
        assert created.status_code == 200
        item = created.json()["item"]
        listed = client.get("/v1/workspace/quick-captures")
        assert listed.json()["items"][0]["title"] == "Supplier call"
        searched = client.get(
            "/v1/workspace/quick-captures", params={"query": "revised quote"}
        )
        assert searched.json()["count"] == 1
        updated = client.put(
            f"/v1/workspace/quick-captures/{item['id']}",
            json={
                "title": "Supplier follow-up",
                "content": "Call tomorrow",
                "category": "note",
            },
        )
        assert updated.status_code == 200
        assert updated.json()["item"]["title"] == "Supplier follow-up"
        assert client.delete(f"/v1/workspace/quick-captures/{item['id']}").status_code == 200  # noqa: E501
        assert client.get("/v1/workspace/quick-captures").json()["count"] == 0
        invalid = client.post(
            "/v1/workspace/quick-captures",
            json={"title": "Bad category", "category": "secret"},
        )
        assert invalid.status_code == 400
    finally:
        store.close()


def test_context_notifications_use_due_workspace_items_and_can_be_dismissed(
    tmp_path, monkeypatch
):
    assist = WorkspaceAssistStore(str(tmp_path / "assist.db"))
    workspace = WorkspaceMemoryStore(str(tmp_path / "workspace.db"))
    due = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    workspace.create_priority("Prepare estimate", due_at=due, importance=4, urgency=4)
    monkeypatch.setattr(
        "openjarvis.tools.workspace_assist.get_workspace_assist_store",
        lambda: assist,
    )
    monkeypatch.setattr(
        "openjarvis.tools.workspace_memory.get_workspace_memory_store",
        lambda: workspace,
    )
    monkeypatch.setattr(
        "openjarvis.tools.follow_up.get_follow_up_store",
        lambda: SimpleNamespace(list=lambda status: []),
    )
    client = make_client()
    try:
        response = client.get("/v1/workspace/notifications")
        assert response.status_code == 200
        item = response.json()["items"][0]
        assert item["title"] == "Prepare estimate"
        assert response.json()["delivery"] == "in_app"
        dismissed = client.post(
            "/v1/workspace/notifications/dismiss",
            json={"notification_id": item["id"]},
        )
        assert dismissed.status_code == 200
        assert client.get("/v1/workspace/notifications").json()["count"] == 0
    finally:
        assist.close()
        workspace.close()


def test_smart_replies_are_local_drafts_and_language_aware():
    client = make_client()
    marathi = client.post(
        "/v1/workspace/smart-replies",
        json={"message": "कधीपर्यंत काम पूर्ण होईल?"},
    )
    assert marathi.status_code == 200
    assert len(marathi.json()["items"]) == 3
    assert "कळवतो" in marathi.json()["items"][0]["text"]
    assert marathi.json()["sent"] is False

    english = client.post(
        "/v1/workspace/smart-replies",
        json={"message": "When can you send the quote?", "language": "english"},
    )
    assert english.status_code == 200
    assert "check" in english.json()["items"][0]["text"].lower()


def test_follow_up_api_create_edit_complete_and_delete(tmp_path, monkeypatch):
    store = FollowUpStore(str(tmp_path / "follow-ups.db"))
    monkeypatch.setattr(
        "openjarvis.tools.follow_up.get_follow_up_store",
        lambda: store,
    )
    client = make_client()
    try:
        created = client.post(
            "/v1/follow-ups",
            json={"title": "Call supplier", "due_at": "2026-12-08T10:00:00+05:30"},
        )
        assert created.status_code == 200
        item_id = created.json()["item"]["id"]
        updated = client.put(
            f"/v1/follow-ups/{item_id}",
            json={
                "title": "Call supplier again",
                "due_at": "2026-12-09T11:00:00+05:30",
                "context": "Ask for revised quote",
                "source": "Supplier",
            },
        )
        assert updated.status_code == 200
        assert updated.json()["item"]["context"] == "Ask for revised quote"
        completed = client.post(
            "/v1/follow-ups/complete", json={"follow_up_id": item_id}
        )
        assert completed.status_code == 200
        assert client.put(
            f"/v1/follow-ups/{item_id}",
            json={"title": "Cannot edit", "due_at": "2026-12-10T11:00:00+05:30"},
        ).status_code == 404
        assert client.delete(f"/v1/follow-ups/{item_id}").status_code == 404
        completed_list = client.get("/v1/follow-ups?status=completed")
        assert completed_list.status_code == 200
        assert [item["id"] for item in completed_list.json()["items"]] == [item_id]
    finally:
        store.close()

# fmt: on
