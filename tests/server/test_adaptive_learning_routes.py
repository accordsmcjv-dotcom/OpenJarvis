"""API, validation, persistence, and feature-isolation tests for Adaptive Learning."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.learning.adaptive_learning import AdaptiveLearningStore
from openjarvis.server import adaptive_learning_routes


def _client(store, monkeypatch):
    monkeypatch.setattr(
        "openjarvis.learning.adaptive_learning.get_adaptive_learning_store",
        lambda: store,
    )
    app = FastAPI()
    app.include_router(adaptive_learning_routes.router)
    return TestClient(app)


def test_adaptive_learning_profile_defaults_off_and_persists(tmp_path, monkeypatch):
    db = tmp_path / "adaptive.db"
    store = AdaptiveLearningStore(str(db))
    client = _client(store, monkeypatch)
    try:
        assert client.get("/v1/adaptive-learning/profile").json()["enabled"] is False
        response = client.put(
            "/v1/adaptive-learning/profile",
            json={
                "enabled": True,
                "mode": "suggestions",
                "preferences": {"language": "mr"},
            },
        )
        assert response.status_code == 200
        assert response.json()["preferences"] == {"language": "mr"}
    finally:
        store.close()

    reopened = AdaptiveLearningStore(str(db))
    try:
        assert reopened.get_profile()["enabled"] is True
        assert reopened.get_profile()["mode"] == "suggestions"
    finally:
        reopened.close()


def test_adaptive_learning_feedback_is_explicit_and_validated(tmp_path, monkeypatch):
    store = AdaptiveLearningStore(str(tmp_path / "feedback.db"))
    client = _client(store, monkeypatch)
    try:
        enabled = client.put(
            "/v1/adaptive-learning/profile",
            json={"enabled": True, "mode": "suggestions"},
        )
        assert enabled.status_code == 200
        saved = client.post(
            "/v1/adaptive-learning/feedback",
            json={
                "signal": "correction",
                "category": "response_style",
                "note": "Keep it concise",
            },
        )
        assert saved.status_code == 200
        assert client.get("/v1/adaptive-learning/feedback").json()["count"] == 1
        empty_suggestions = client.get("/v1/adaptive-learning/suggestions").json()
        assert empty_suggestions["suggestions"] == []
        client.post(
            "/v1/adaptive-learning/feedback",
            json={"signal": "negative", "category": "response_style"},
        )
        suggestions_response = client.get("/v1/adaptive-learning/suggestions").json()
        suggestions = suggestions_response["suggestions"]
        assert suggestions[0]["action"] == "review_preference"
        invalid_feedback = client.post(
            "/v1/adaptive-learning/feedback",
            json={"signal": "unknown", "category": "style"},
        )
        assert invalid_feedback.status_code == 400
        invalid_profile = client.put(
            "/v1/adaptive-learning/profile",
            json={"enabled": True, "mode": "automatic"},
        )
        assert invalid_profile.status_code == 400
    finally:
        store.close()


def test_adaptive_learning_uses_its_own_database(tmp_path):
    adaptive = AdaptiveLearningStore(str(tmp_path / "adaptive.db"))
    try:
        adaptive.record_feedback(signal="positive", category="clarity")
        table_rows = adaptive._conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        tables = {row[0] for row in table_rows}
        assert tables == {"adaptive_profile", "adaptive_feedback"}
    finally:
        adaptive.close()
