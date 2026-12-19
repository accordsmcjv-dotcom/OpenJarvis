"""Dedicated Trace History API tests."""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server import trace_history_routes


class FakeTraceStore:
    def __init__(self):
        self.traces = [
            SimpleNamespace(
                trace_id="trace-1",
                query="weather",
                result="sunny",
                agent="assistant",
                model="test",
                outcome="success",
                started_at=123.0,
            ),
            SimpleNamespace(
                trace_id="trace-2",
                query="rain",
                result="cloudy",
                agent="research",
                model="test",
                outcome="failed",
                started_at=124.0,
            ),
        ]

    def list_traces(self, agent=None, outcome=None, limit=50):
        traces = self.traces
        if agent is not None:
            traces = [trace for trace in traces if trace.agent == agent]
        if outcome is not None:
            traces = [trace for trace in traces if trace.outcome == outcome]
        return traces[:limit]

    def search(self, query, agent=None, limit=50):
        matches = [
            {
                "trace_id": trace.trace_id,
                "query": trace.query,
                "result": trace.result,
                "agent": trace.agent,
                "model": trace.model,
                "outcome": trace.outcome,
                "started_at": trace.started_at,
            }
            for trace in self.traces
            if query.casefold() in f"{trace.query} {trace.result}".casefold()
            and (agent is None or trace.agent == agent)
        ]
        return matches[:limit]

    def count(self):
        return len(self.traces)


def _client(store):
    app = FastAPI()
    app.state.trace_store = store
    app.include_router(trace_history_routes.router)
    return TestClient(app)


def test_trace_history_lists_and_filters_core_trace_records():
    client = _client(FakeTraceStore())

    listed = client.get("/v1/traces/history")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["items"]] == ["trace-1", "trace-2"]

    filtered = client.get("/v1/traces/history?agent=assistant&outcome=success")
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()["items"]] == ["trace-1"]


def test_trace_history_searches_and_applies_agent_filter():
    client = _client(FakeTraceStore())

    searched = client.get("/v1/traces/history?query=weather&agent=assistant")
    assert searched.status_code == 200
    assert searched.json()["count"] == 1
    assert searched.json()["items"][0]["id"] == "trace-1"


@pytest.mark.parametrize("limit", ["0", "201"])
def test_trace_history_rejects_out_of_range_limits(limit):
    response = _client(FakeTraceStore()).get(f"/v1/traces/history?limit={limit}")
    assert response.status_code == 422


def test_trace_history_returns_empty_when_trace_recorder_is_unavailable():
    response = _client(None).get("/v1/traces/history")
    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0, "total": 0}


def test_trace_history_hides_internal_store_errors():
    class BrokenTraceStore:
        def list_traces(self, **kwargs):
            raise RuntimeError("private database detail")

        def count(self):
            return 0

    response = _client(BrokenTraceStore()).get("/v1/traces/history")
    assert response.status_code == 500
    assert response.json()["detail"] == "Trace history could not be loaded"
    assert "private database detail" not in response.text
