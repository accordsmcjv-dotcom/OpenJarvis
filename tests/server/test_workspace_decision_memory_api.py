"""Tests for Group 2 decision memory and auto-suggested next actions."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import include_all_routes
from openjarvis.tools.workspace_reflection import WorkspaceReflectionStore


def make_client() -> TestClient:
    app = FastAPI()
    include_all_routes(app)
    return TestClient(app)


def test_decision_memory_persists_and_suggests_next_step(tmp_path, monkeypatch):
    store = WorkspaceReflectionStore(str(tmp_path / "reflection.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_reflection.get_workspace_reflection_store",
        lambda: store,
    )
    client = make_client()
    try:
        response = client.post(
            "/v1/workspace/decisions",
            json={
                "title": "Choose supplier",
                "decision": "Use the local supplier",
                "context": "Delivery is faster",
                "rationale": "Reliable lead time",
                "next_step": "Request final quotation",
            },
        )
        assert response.status_code == 200
        saved = response.json()["item"]
        assert saved["completed_at"] is None

        suggestions = client.get("/v1/workspace/suggestions").json()["items"]
        action = next(
            item for item in suggestions if item["id"] == f"decision:{saved['id']}"
        )
        assert action["action"] == "Request final quotation"
        assert action["kind"] == "decision"

        listed = client.get("/v1/workspace/decisions?include_completed=false")
        assert listed.status_code == 200
        assert listed.json()["items"][0]["decision"] == "Use the local supplier"

        completed = client.post(f"/v1/workspace/decisions/{saved['id']}/complete")
        assert completed.status_code == 200
        assert all(
            item["id"] != f"decision:{saved['id']}"
            for item in client.get("/v1/workspace/suggestions").json()["items"]
        )
        assert client.get("/v1/workspace/decisions").json()["count"] == 1
    finally:
        store.close()


def test_decision_memory_validates_required_fields_and_lengths(tmp_path, monkeypatch):
    store = WorkspaceReflectionStore(str(tmp_path / "reflection.db"))
    monkeypatch.setattr(
        "openjarvis.tools.workspace_reflection.get_workspace_reflection_store",
        lambda: store,
    )
    client = make_client()
    try:
        assert (
            client.post(
                "/v1/workspace/decisions",
                json={"title": " ", "decision": "missing title"},
            ).status_code
            == 400
        )
        assert (
            client.post(
                "/v1/workspace/decisions",
                json={"title": "Decision", "decision": "x" * 5001},
            ).status_code
            == 422
        )
        assert (
            client.post("/v1/workspace/decisions/not-real/complete").status_code == 404
        )
    finally:
        store.close()
