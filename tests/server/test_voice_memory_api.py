"""API tests for consent-gated voice memory saving."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import include_all_routes
from openjarvis.tools.voice_memory import VoiceMemoryStore


def _client():
    app = FastAPI()
    include_all_routes(app)
    return TestClient(app)


def test_voice_memory_requires_explicit_consent(tmp_path, monkeypatch):
    store = VoiceMemoryStore(str(tmp_path / "voice.db"))
    monkeypatch.setattr(
        "openjarvis.tools.voice_memory.get_voice_memory_store", lambda: store
    )
    try:
        response = _client().post(
            "/v1/speech/memory",
            json={"transcript": "खाजगी नोंद", "consent": False},
        )
        assert response.status_code == 403
        assert store.search() == []
    finally:
        store.close()


def test_voice_memory_saves_transcript_only_after_consent(tmp_path, monkeypatch):
    store = VoiceMemoryStore(str(tmp_path / "voice.db"))
    monkeypatch.setattr(
        "openjarvis.tools.voice_memory.get_voice_memory_store", lambda: store
    )
    try:
        response = _client().post(
            "/v1/speech/memory",
            json={
                "transcript": "उद्या सकाळी बैठक आहे",
                "consent": True,
                "language": "mr",
                "source": "voice_capture",
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "saved"
        saved = store.search()
        assert len(saved) == 1
        assert saved[0]["transcript"] == "उद्या सकाळी बैठक आहे"
        assert saved[0]["language"] == "mr"
    finally:
        store.close()


def test_voice_memory_rejects_empty_transcript(tmp_path, monkeypatch):
    store = VoiceMemoryStore(str(tmp_path / "voice.db"))
    monkeypatch.setattr(
        "openjarvis.tools.voice_memory.get_voice_memory_store", lambda: store
    )
    try:
        response = _client().post(
            "/v1/speech/memory",
            json={"transcript": "  ", "consent": True},
        )
        assert response.status_code == 400
        assert store.search() == []
    finally:
        store.close()
