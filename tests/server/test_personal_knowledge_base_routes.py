"""Standalone API, persistence, search, and validation tests for Personal KB."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server import personal_knowledge_base_routes
from openjarvis.tools.personal_knowledge_base import PersonalKnowledgeBaseStore


def _client(store, monkeypatch):
    monkeypatch.setattr(
        "openjarvis.tools.personal_knowledge_base.get_personal_knowledge_base_store",
        lambda: store,
    )
    app = FastAPI()
    app.include_router(personal_knowledge_base_routes.router)
    return TestClient(app)


def test_personal_knowledge_base_crud_search_and_persistence(tmp_path, monkeypatch):
    db = tmp_path / "personal-kb.db"
    store = PersonalKnowledgeBaseStore(str(db))
    client = _client(store, monkeypatch)
    try:
        created = client.post(
            "/v1/personal-knowledge-base",
            json={
                "title": "Project notes",
                "content": "Offline voice assistant design",
                "tags": ["voice"],
            },
        )
        assert created.status_code == 200
        item_id = created.json()["item"]["id"]
        assert client.get("/v1/personal-knowledge-base").json()["count"] == 1
        found = client.get("/v1/personal-knowledge-base/search?q=offline+voice")
        assert found.status_code == 200
        assert found.json()["items"][0]["id"] == item_id
        updated = client.post(
            "/v1/personal-knowledge-base",
            json={
                "item_id": item_id,
                "title": "Updated notes",
                "content": "Offline voice design",
            },
        )
        assert updated.status_code == 200
        deleted = client.delete(f"/v1/personal-knowledge-base/{item_id}")
        assert deleted.status_code == 200
        missing = client.delete(f"/v1/personal-knowledge-base/{item_id}")
        assert missing.status_code == 404
    finally:
        store.close()

    reopened = PersonalKnowledgeBaseStore(str(db))
    try:
        assert reopened.list_items() == []
    finally:
        reopened.close()


def test_personal_knowledge_base_validation_and_database_isolation(tmp_path):
    store = PersonalKnowledgeBaseStore(str(tmp_path / "personal-kb.db"))
    try:
        try:
            store.save(title=" ", content="body")
        except ValueError:
            pass
        else:
            raise AssertionError("blank title must be rejected")
        table_rows = store._conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        tables = {row[0] for row in table_rows}
        assert tables == {"knowledge_items"}
    finally:
        store.close()
