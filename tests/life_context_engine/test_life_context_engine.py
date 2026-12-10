"""Tests for the independent Life Context Engine module and API."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.life_context_engine import LifeContextStore
from openjarvis.server.life_context_engine_routes import router


def test_store_persists_and_lists_user_submitted_context(tmp_path):
    store = LifeContextStore(tmp_path / "life-context.sqlite3")
    entry = store.add("work", "Current project", "Preparing a project proposal")
    assert store.list_entries()[0] == entry
    assert store.list_entries(category="work")[0].id == entry.id


def test_store_database_is_independent(tmp_path):
    first = LifeContextStore(tmp_path / "first.sqlite3")
    second = LifeContextStore(tmp_path / "second.sqlite3")
    first.add("family", "Preference", "Keep weekends free")
    assert second.list_entries() == []


def test_search_matches_category_title_and_content(tmp_path):
    store = LifeContextStore(tmp_path / "life-context.sqlite3")
    store.add("family", "Weekend plan", "Visit relatives")
    assert len(store.search("relatives")) == 1
    assert len(store.search("family")) == 1
    assert len(store.search("Weekend")) == 1


def test_delete_and_clear_are_scoped_to_life_context_store(tmp_path):
    store = LifeContextStore(tmp_path / "life-context.sqlite3")
    entry = store.add("work", "Deadline", "Submit report")
    assert store.delete(entry.id) is True
    store.add("work", "One", "First")
    store.add("work", "Two", "Second")
    assert store.clear() == 2
    assert store.list_entries() == []


def test_expired_entries_are_not_returned(tmp_path):
    import time

    store = LifeContextStore(tmp_path / "life-context.sqlite3")
    # The public add method rejects already-expired entries.
    try:
        store.add(
            "temporary", "Expired", "Should not persist", expires_at=time.time() - 1
        )
    except ValueError as exc:
        assert "future" in str(exc)
    else:
        raise AssertionError("expired context must be rejected")


def test_api_create_list_search_and_delete(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.life_context_engine_store = LifeContextStore(tmp_path / "api.sqlite3")
    client = TestClient(app)

    response = client.post(
        "/v1/life-context/entries",
        json={
            "category": "routine",
            "title": "Morning routine",
            "content": "Prefer a quiet start to the day",
            "source": "user",
        },
    )
    assert response.status_code == 200
    entry_id = response.json()["entry"]["id"]
    assert client.get("/v1/life-context/entries").json()["count"] == 1
    assert client.get("/v1/life-context/search?q=quiet").json()["count"] == 1
    assert client.delete(f"/v1/life-context/entries/{entry_id}").status_code == 200
    assert client.get("/v1/life-context/entries").json()["count"] == 0


def test_api_validates_required_fields(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.life_context_engine_store = LifeContextStore(tmp_path / "api.sqlite3")
    response = TestClient(app).post(
        "/v1/life-context/entries",
        json={"category": "work", "title": "", "content": "A context"},
    )
    assert response.status_code == 422


def test_api_clear_and_missing_entry_are_scoped(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.life_context_engine_store = LifeContextStore(tmp_path / "api.sqlite3")
    client = TestClient(app)

    saved = client.post(
        "/v1/life-context/entries",
        json={"category": "work", "title": "Deadline", "content": "Submit report"},
    )
    assert saved.status_code == 200
    entry_id = saved.json()["entry"]["id"]

    missing = client.delete("/v1/life-context/entries/not-a-real-id")
    assert missing.status_code == 404

    cleared = client.delete("/v1/life-context/entries")
    assert cleared.status_code == 200
    assert cleared.json()["deleted"] == 1
    assert client.get("/v1/life-context/entries").json()["count"] == 0
    assert client.delete(f"/v1/life-context/entries/{entry_id}").status_code == 404


def test_store_reopens_same_database_and_keeps_category_isolation(tmp_path):
    path = tmp_path / "life-context.sqlite3"
    first = LifeContextStore(path)
    first.add("work", "Project", "Prepare release")
    first.add("health", "Reminder", "Book appointment")

    reopened = LifeContextStore(path)
    assert len(reopened.list_entries(category="work")) == 1
    assert len(reopened.list_entries(category="health")) == 1
    assert reopened.list_entries(category="finance") == []
