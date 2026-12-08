"""Tests for night review, smart recall, and proactive suggestions."""

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import include_all_routes
from openjarvis.tools.workspace_memory import WorkspaceMemoryStore
from openjarvis.tools.workspace_reflection import WorkspaceReflectionStore


def test_night_review_persists_and_validates_date(tmp_path, monkeypatch):
    store = WorkspaceReflectionStore(str(tmp_path / "reflection.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_reflection.get_workspace_reflection_store",
        lambda: store,
    )
    app = FastAPI()
    include_all_routes(app)
    client = TestClient(app)
    try:
        response = client.post(
            "/v1/workspace/night-reviews",
            json={
                "review_date": "2026-12-08",
                "wins": "Finished report",
                "pending": "Call supplier",
                "tomorrow": "Send estimate",
            },
        )
        assert response.status_code == 200
        assert client.get("/v1/workspace/night-reviews").json()["count"] == 1
        invalid = client.post(
            "/v1/workspace/night-reviews", json={"review_date": "bad"}
        )
        assert invalid.status_code == 400
    finally:
        store.close()


def test_recall_searches_user_workspace_records(tmp_path, monkeypatch):
    store = WorkspaceMemoryStore(str(tmp_path / "workspace.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_memory.get_workspace_memory_store",
        lambda: store,
    )
    app = FastAPI()
    include_all_routes(app)
    client = TestClient(app)
    try:
        store.create_site_visit(
            "Factory", "2026-12-08T10:00:00+05:30", notes="Check generator"
        )
        response = client.get("/v1/workspace/recall", params={"q": "generator"})
        assert response.status_code == 200
        assert response.json()["items"][0]["title"] == "Factory"
    finally:
        store.close()


def test_suggestions_include_overdue_priority_and_site_followup(tmp_path, monkeypatch):
    store = WorkspaceMemoryStore(str(tmp_path / "workspace.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_memory.get_workspace_memory_store",
        lambda: store,
    )
    app = FastAPI()
    include_all_routes(app)
    client = TestClient(app)
    try:
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        store.create_priority("Submit invoice", due_at=past, importance=5, urgency=5)
        store.create_site_visit(
            "Warehouse",
            datetime.now(timezone.utc).isoformat(),
            follow_up_at=past,
            next_action="Call manager",
        )
        response = client.get("/v1/workspace/suggestions")
        assert response.status_code == 200
        kinds = {item["kind"] for item in response.json()["items"]}
        assert kinds == {"priority", "site_visit"}
    finally:
        store.close()
