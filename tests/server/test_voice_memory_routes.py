"""Tests for the private voice-memory history API."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import speech_router
from openjarvis.tools.voice_memory import VoiceMemoryStore


@pytest.fixture
def voice_memory_client(tmp_path, monkeypatch):
    store = VoiceMemoryStore(str(tmp_path / "voice-memory.db"))
    monkeypatch.setattr(
        "openjarvis.tools.voice_memory.get_voice_memory_store",
        lambda: store,
    )
    app = FastAPI()
    app.include_router(speech_router)
    with TestClient(app) as client:
        yield client
    store.close()


def test_voice_memory_requires_explicit_consent(voice_memory_client):
    response = voice_memory_client.post(
        "/v1/speech/memory",
        json={"transcript": "Private note", "consent": False},
    )
    assert response.status_code == 403


def test_voice_memory_save_history_search_and_delete(voice_memory_client):
    saved = voice_memory_client.post(
        "/v1/speech/memory",
        json={
            "transcript": "उद्या दहा वाजता महत्त्वाची बैठक आहे. अहवाल पाठवायचा आहे.",
            "consent": True,
            "language": "mr",
        },
    )
    assert saved.status_code == 200
    memory_id = saved.json()["memory"]["id"]

    history = voice_memory_client.get("/v1/speech/memory")
    assert history.status_code == 200
    assert history.json()["count"] == 1
    assert history.json()["items"][0]["id"] == memory_id
    assert history.json()["items"][0]["key_points"]

    search = voice_memory_client.get(
        "/v1/speech/memory", params={"query": "बैठक"}
    )
    assert search.status_code == 200
    assert search.json()["count"] == 1

    deleted = voice_memory_client.delete(f"/v1/speech/memory/{memory_id}")
    assert deleted.status_code == 200
    assert voice_memory_client.get("/v1/speech/memory").json()["count"] == 0


def test_voice_memory_delete_missing_item_returns_404(voice_memory_client):
    response = voice_memory_client.delete("/v1/speech/memory/not-found")
    assert response.status_code == 404


def test_voice_memory_history_rejects_invalid_limit(voice_memory_client):
    response = voice_memory_client.get(
        "/v1/speech/memory", params={"limit": 101}
    )
    assert response.status_code == 400
