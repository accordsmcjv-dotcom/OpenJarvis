"""Dedicated Trace History API tests."""

from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server import trace_history_routes


class FakeTraceStore:
    def list_traces(self, agent=None, outcome=None, limit=50):
        return [
            SimpleNamespace(
                trace_id="trace-1",
                query="weather",
                result="sunny",
                agent="assistant",
                model="test",
                outcome="success",
                started_at=123.0,
            )
        ][:limit]

    def search(self, query, agent=None, limit=50):
        assert query == "weather"
        return [
            {
                "trace_id": "trace-1",
                "query": "weather",
                "result": "sunny",
                "agent": "assistant",
                "model": "test",
                "outcome": "success",
                "started_at": 123.0,
            }
        ][:limit]

    def count(self):
        return 1


def test_trace_history_has_its_own_route_module_and_uses_core_trace_store():
    app = FastAPI()
    app.state.trace_store = FakeTraceStore()
    app.include_router(trace_history_routes.router)
    client = TestClient(app)
    listed = client.get("/v1/traces/history")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["id"] == "trace-1"
    searched = client.get("/v1/traces/history?query=weather")
    assert searched.status_code == 200
    assert searched.json()["count"] == 1
    assert client.get("/v1/traces/history?limit=0").status_code == 422


def test_trace_history_returns_empty_when_trace_recorder_is_unavailable():
    app = FastAPI()
    app.state.trace_store = None
    app.include_router(trace_history_routes.router)
    response = TestClient(app).get("/v1/traces/history")
    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0, "total": 0}
