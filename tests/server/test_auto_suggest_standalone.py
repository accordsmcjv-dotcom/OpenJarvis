"""Tests for independent Auto-suggest storage, ranking, and API."""
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server import auto_suggest_routes
from openjarvis.tools.auto_suggest import AutoSuggestStore, rank_suggestions


def test_store_persists_and_tracks_suggestion_status(tmp_path):
    path = str(tmp_path / "auto_suggest.db")
    store = AutoSuggestStore(path)
    item = store.add("Prepare quotation", "Call supplier", priority=60)
    store.close()
    reopened = AutoSuggestStore(path)
    try:
        assert reopened.list()[0]["id"] == item["id"]
        assert reopened.complete(item["id"])
        assert reopened.list() == []
    finally:
        reopened.close()


def test_due_date_increases_suggestion_rank(tmp_path):
    store = AutoSuggestStore(str(tmp_path / "auto_suggest.db"))
    try:
        late = store.add(
            "Overdue task",
            due_at="2026-01-01T00:00:00+00:00",
            priority=30,
        )
        normal = store.add("Normal task", priority=50)
        ranked = rank_suggestions(
            store.list(),
            now=datetime(2026, 2, 1, tzinfo=timezone.utc),
        )
        assert ranked[0]["id"] == late["id"]
        assert ranked[0]["score"] == 70
        assert ranked[0]["reason"] == "या कामाची मुदत संपली आहे."
        assert normal["id"] in {item["id"] for item in ranked}
    finally:
        store.close()


def test_auto_suggest_api_validates_and_dismisses(tmp_path, monkeypatch):
    store = AutoSuggestStore(str(tmp_path / "auto_suggest.db"))
    monkeypatch.setattr(
        auto_suggest_routes, "get_auto_suggest_store", lambda: store
    )
    app = FastAPI()
    app.include_router(auto_suggest_routes.router)
    client = TestClient(app)
    try:
        assert client.post("/v1/auto-suggest", json={"title": " "}).status_code == 422
        created = client.post(
            "/v1/auto-suggest",
            json={"title": "Call client", "priority": 90},
        )
        assert created.status_code == 200
        item_id = created.json()["item"]["id"]
        assert client.get("/v1/auto-suggest").json()["items"][0]["id"] == item_id
        assert client.post(f"/v1/auto-suggest/{item_id}/dismiss").status_code == 200
        assert client.get("/v1/auto-suggest").json()["count"] == 0
    finally:
        store.close()
