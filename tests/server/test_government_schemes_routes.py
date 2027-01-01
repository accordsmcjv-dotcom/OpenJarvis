"""Tests for the Government Schemes Assistant search endpoint."""

import httpx

from fastapi import FastAPI
from fastapi.testclient import TestClient


from openjarvis.server import government_schemes_routes as schemes


def _client():
    app = FastAPI()
    app.include_router(schemes.router)
    return TestClient(app)


def test_rejects_blank_query():
    response = _client().post("/v1/government-schemes/search", json={"query": "   "})
    assert response.status_code == 422


def test_rejects_query_over_500_characters():
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "x" * 501},
    )
    assert response.status_code == 422


def test_requires_tavily_key(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "शेतकरी योजना"},
    )
    assert response.status_code == 503
    assert "TAVILY_API_KEY" in response.json()["detail"]


def test_returns_answer_and_marks_official_sources(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr(
        schemes,
        "_call_tavily",
        lambda query, key: {
            "answer": "अधिकृत माहितीचा सारांश",
            "results": [
                {
                    "title": "MahaDBT",
                    "url": "https://mahadbt.maharashtra.gov.in/",
                    "content": "अर्ज",
                },
                {
                    "title": "Unverified",
                    "url": "https://example.com/scheme",
                    "content": "माहिती",
                },
                {"title": "Unsafe", "url": "http://example.gov.in/", "content": "http"},
            ],
        },
    )
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "शेतकरी योजना"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "अधिकृत माहितीचा सारांश"
    assert len(data["sources"]) == 2
    assert data["sources"][0]["is_official"] is True
    assert data["sources"][1]["is_official"] is False
    assert "अधिकृत पोर्टल" in data["notice"]


def test_trims_query_before_search(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    seen = {}

    def fake_search(query, key):
        seen["query"] = query
        return {"answer": "", "results": []}

    monkeypatch.setattr(schemes, "_call_tavily", fake_search)
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "  pension scheme  "},
    )
    assert response.status_code == 200
    assert seen["query"] == "pension scheme"
    assert response.json()["sources"] == []


def test_tavily_timeout_returns_502(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")

    def timeout(query, key):
        raise httpx.TimeoutException("Tavily request timed out")

    monkeypatch.setattr(schemes, "_call_tavily", timeout)
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "शेतकरी योजना"},
    )
    assert response.status_code == 502


def test_malformed_tavily_json_returns_502(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")

    def malformed(query, key):
        raise ValueError("invalid JSON response")

    monkeypatch.setattr(schemes, "_call_tavily", malformed)
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "शेतकरी योजना"},
    )
    assert response.status_code == 502


def test_rejects_malformed_provider_results(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr(
        schemes,
        "_call_tavily",
        lambda query, key: {
            "answer": "सारांश",
            "results": [None, "bad", {"url": "https://example.com"}],
        },
    )
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "शेतकरी योजना"},
    )
    assert response.status_code == 200
    assert response.json()["sources"] == [
        {
            "title": "अधिकृत माहिती",
            "url": "https://example.com",
            "snippet": "",
            "is_official": False,
        }
    ]


def test_non_object_provider_payload_returns_502(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr(schemes, "_call_tavily", lambda query, key: [])
    response = _client().post(
        "/v1/government-schemes/search",
        json={"query": "शेतकरी योजना"},
    )
    assert response.status_code == 502


def test_official_url_rejects_credentials_and_nonstandard_ports():
    assert schemes._is_official_url("https://mahadbt.maharashtra.gov.in/")
    assert not schemes._is_official_url("https://evil.gov.in.example.com/")
    assert not schemes._is_official_url("https://user@mahadbt.maharashtra.gov.in/")
    assert not schemes._is_official_url(
        "https://mahadbt.maharashtra.gov.in:8443/"
    )

