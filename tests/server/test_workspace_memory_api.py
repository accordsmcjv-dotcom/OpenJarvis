"""API tests for drawing, site visit and priority intelligence."""

import base64

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import include_all_routes
from openjarvis.tools.workspace_memory import WorkspaceMemoryStore


def _client():
    app = FastAPI()
    include_all_routes(app)
    return TestClient(app)


def test_workspace_drawing_requires_valid_image_and_persists(tmp_path, monkeypatch):
    store = WorkspaceMemoryStore(str(tmp_path / "workspace.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_memory.get_workspace_memory_store", lambda: store
    )
    try:
        image = "data:image/png;base64," + base64.b64encode(b"png").decode()
        response = _client().post(
            "/v1/workspace/drawings",
            json={"title": "Plan", "description": "Room layout", "image_data": image},
        )
        assert response.status_code == 200
        drawing_id = response.json()["item"]["id"]
        fetched = _client().get(f"/v1/workspace/drawings/{drawing_id}")
        assert fetched.status_code == 200
        assert fetched.json()["item"]["image_data"] == image
    finally:
        store.close()


def test_workspace_site_visit_and_priority_api(tmp_path, monkeypatch):
    store = WorkspaceMemoryStore(str(tmp_path / "workspace.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_memory.get_workspace_memory_store", lambda: store
    )
    client = _client()
    try:
        visit = client.post(
            "/v1/workspace/site-visits",
            json={
                "site_name": "Factory",
                "visited_at": "2026-12-08T10:00:00+05:30",
                "notes": "Inspect electrical panel",
            },
        )
        assert visit.status_code == 200
        assert client.get("/v1/workspace/site-visits").json()["count"] == 1

        priority = client.post(
            "/v1/workspace/priorities",
            json={"title": "Send estimate", "importance": 5, "urgency": 4},
        )
        assert priority.status_code == 200
        item_id = priority.json()["item"]["id"]
        assert client.get("/v1/workspace/priorities").json()["count"] == 1
        completed = client.post(
            f"/v1/workspace/priorities/{item_id}/complete"
        )
        assert completed.status_code == 200
    finally:
        store.close()
