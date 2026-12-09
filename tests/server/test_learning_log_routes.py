"""Dedicated Learning Log API tests."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.learning.learning_log import LearningLogStore
from openjarvis.server import learning_log_routes


def test_learning_log_route_uses_its_own_persistent_store(tmp_path, monkeypatch):
    path = tmp_path / "learning-log.db"
    store = LearningLogStore(str(path))
    monkeypatch.setattr(
        "openjarvis.learning.learning_log.get_learning_log_store", lambda: store
    )
    app = FastAPI()
    app.include_router(learning_log_routes.router)
    client = TestClient(app)
    try:
        store.record({"status": "completed", "sft_pairs": 2})
        response = client.get("/v1/learning/log")
        assert response.status_code == 200
        assert response.json()["count"] == 1
        assert response.json()["runs"][0]["status"] == "completed"
        assert client.get("/v1/learning/log?limit=0").status_code == 422
    finally:
        store.close()
    reopened = LearningLogStore(str(path))
    try:
        assert len(reopened.list_runs()) == 1
    finally:
        reopened.close()
