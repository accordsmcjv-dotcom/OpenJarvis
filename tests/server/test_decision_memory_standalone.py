"""Independent API and persistence tests for Decision Memory."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server import decision_memory_routes
from openjarvis.tools.decision_memory import DecisionMemoryStore


def test_decision_memory_api_is_standalone_and_persistent(tmp_path, monkeypatch):
    store = DecisionMemoryStore(str(tmp_path / "decisions.db"))
    monkeypatch.setattr(
        "openjarvis.tools.decision_memory.get_decision_memory_store", lambda: store
    )
    app = FastAPI()
    app.include_router(decision_memory_routes.router)
    client = TestClient(app)
    try:
        saved = client.post(
            "/v1/decision-memory",
            json={
                "title": "Supplier",
                "decision": "Choose local supplier",
                "rationale": "Faster delivery",
                "next_step": "Request quote",
            },
        )
        assert saved.status_code == 200
        item = saved.json()["item"]
        assert (
            client.get("/v1/decision-memory").json()["items"][0]["id"] == item["id"]
        )
        completed = client.post(f"/v1/decision-memory/{item['id']}/complete")
        assert completed.status_code == 200
        remaining = client.get("/v1/decision-memory?include_completed=false")
        assert remaining.json()["count"] == 0
    finally:
        store.close()


def test_decision_memory_rejects_invalid_input(tmp_path, monkeypatch):
    store = DecisionMemoryStore(str(tmp_path / "decisions.db"))
    monkeypatch.setattr(
        "openjarvis.tools.decision_memory.get_decision_memory_store", lambda: store
    )
    app = FastAPI()
    app.include_router(decision_memory_routes.router)
    client = TestClient(app)
    try:
        assert (
            client.post(
                "/v1/decision-memory", json={"title": " ", "decision": "x"}
            ).status_code
            == 400
        )
        assert client.get("/v1/decision-memory?limit=101").status_code == 400
        assert client.post("/v1/decision-memory/missing/complete").status_code == 404
    finally:
        store.close()
