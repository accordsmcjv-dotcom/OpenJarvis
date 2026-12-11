"""Tests for the standalone predictive intelligence module and API."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.predictive_intelligence import PredictiveStore
from openjarvis.server.predictive_intelligence_routes import router


def test_store_generates_suggestion_from_repeated_opt_in_signals(tmp_path):
    store = PredictiveStore(tmp_path / "predictive.sqlite3")
    store.add_signal("travel", "User explicitly saved a travel reminder", 0.8)
    store.add_signal("travel", "User explicitly saved another travel reminder", 0.9)
    suggestions = store.suggestions()
    assert len(suggestions) == 1
    assert suggestions[0]["category"] == "travel"
    assert suggestions[0]["occurrences"] == 2
    assert suggestions[0]["confidence"] == 0.85


def test_store_isolates_database_files(tmp_path):
    first = PredictiveStore(tmp_path / "first.sqlite3")
    second = PredictiveStore(tmp_path / "second.sqlite3")
    first.add_signal("work", "Explicit signal", 0.7)
    assert second.suggestions() == []


def test_signal_delete_and_clear(tmp_path):
    store = PredictiveStore(tmp_path / "predictive.sqlite3")
    signal = store.add_signal("health", "User-entered note", 0.5)
    assert store.delete_signal(signal.id) is True
    store.add_signal("work", "One", 0.5)
    store.add_signal("work", "Two", 0.5)
    assert store.clear() == 2
    assert store.suggestions() == []


def test_api_uses_injected_private_store(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.predictive_intelligence_store = PredictiveStore(tmp_path / "api.sqlite3")
    client = TestClient(app)
    for detail in ("first", "second"):
        response = client.post(
            "/v1/predictive-intelligence/signals",
            json={
                "category": "calendar",
                "detail": detail,
                "confidence": 0.8,
            },
        )
        assert response.status_code == 200
    response = client.get("/v1/predictive-intelligence/suggestions")
    assert response.status_code == 200
    assert response.json()["suggestions"][0]["category"] == "calendar"


def test_api_rejects_invalid_confidence(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.predictive_intelligence_store = PredictiveStore(tmp_path / "api.sqlite3")
    response = TestClient(app).post(
        "/v1/predictive-intelligence/signals",
        json={
            "category": "calendar",
            "detail": "invalid",
            "confidence": 1.5,
        },
    )
    assert response.status_code == 422
