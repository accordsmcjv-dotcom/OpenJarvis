"""Tests for opt-in predictive signals, forecasts, and API behavior."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.predictive_intelligence import PredictiveStore
from openjarvis.server.predictive_intelligence_routes import router


def test_store_forecasts_repeated_signal_cadence(tmp_path, monkeypatch):
    now = 14 * 86400.0
    monkeypatch.setattr(
        "openjarvis.predictive_intelligence.store.time.time", lambda: now
    )
    store = PredictiveStore(tmp_path / "predictive.sqlite3")
    for day, detail in ((0, "first trip"), (7, "second trip"), (14, "third trip")):
        monkeypatch.setattr(
            "openjarvis.predictive_intelligence.store.time.time",
            lambda day=day: day * 86400.0,
        )
        store.add_signal("travel", detail, 0.9)
    monkeypatch.setattr(
        "openjarvis.predictive_intelligence.store.time.time", lambda: now
    )

    suggestion = store.suggestions()[0]
    assert suggestion["category"] == "travel"
    assert suggestion["occurrences"] == 3
    assert suggestion["cadence_days"] == 7
    assert suggestion["next_expected_at"] == 21 * 86400.0
    assert suggestion["regularity"] == 1
    assert suggestion["trend"] == "stable"
    assert suggestion["recent_details"] == ["first trip", "second trip", "third trip"]


def test_store_requires_repeated_signals_and_isolates_databases(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openjarvis.predictive_intelligence.store.time.time", lambda: 1000.0
    )
    first = PredictiveStore(tmp_path / "first.sqlite3")
    second = PredictiveStore(tmp_path / "second.sqlite3")
    first.add_signal("work", "Only one explicit signal", 0.7)
    assert first.suggestions() == []
    assert second.suggestions() == []


def test_signal_delete_and_clear(tmp_path, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(
        "openjarvis.predictive_intelligence.store.time.time", lambda: now[0]
    )
    store = PredictiveStore(tmp_path / "predictive.sqlite3")
    signal = store.add_signal("health", "User-entered note", 0.5)
    assert store.delete_signal(signal.id) is True
    now[0] += 86400
    store.add_signal("work", "One", 0.5)
    now[0] += 86400
    store.add_signal("work", "Two", 0.5)
    assert store.clear() == 2
    assert store.suggestions() == []


def test_signal_list_is_newest_first_and_limited(tmp_path, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(
        "openjarvis.predictive_intelligence.store.time.time", lambda: now[0]
    )
    store = PredictiveStore(tmp_path / "predictive.sqlite3")
    store.add_signal("work", "first", 0.5)
    now[0] += 10
    store.add_signal("work", "second", 0.5)
    assert [item["detail"] for item in store.signals(1)] == ["second"]


def test_api_records_lists_and_forecasts_explicit_signals(tmp_path, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(
        "openjarvis.predictive_intelligence.store.time.time", lambda: now[0]
    )
    app = FastAPI()
    app.include_router(router)
    app.state.predictive_intelligence_store = PredictiveStore(tmp_path / "api.sqlite3")
    client = TestClient(app)
    for detail in ("first", "second"):
        response = client.post(
            "/v1/predictive-intelligence/signals",
            json={"category": "calendar", "detail": detail, "confidence": 0.8},
        )
        assert response.status_code == 200
        now[0] += 86400 * 5
    signal_list = client.get("/v1/predictive-intelligence/signals").json()["signals"]
    assert signal_list[0]["detail"] == "second"
    suggestions = client.get("/v1/predictive-intelligence/suggestions").json()[
        "suggestions"
    ]
    assert suggestions[0]["category"] == "calendar"
    assert suggestions[0]["cadence_days"] == 5


def test_api_rejects_invalid_confidence_and_limits(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.predictive_intelligence_store = PredictiveStore(tmp_path / "api.sqlite3")
    client = TestClient(app)
    invalid = client.post(
        "/v1/predictive-intelligence/signals",
        json={"category": "calendar", "detail": "invalid", "confidence": 1.5},
    )
    assert invalid.status_code == 422
    assert (
        client.get("/v1/predictive-intelligence/signals?limit=201").status_code == 422
    )
    assert (
        client.get("/v1/predictive-intelligence/suggestions?limit=0").status_code == 422
    )
