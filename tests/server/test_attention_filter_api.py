"""Tests for the local Intelligent Attention Filter."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.attention_filter_routes import router
from openjarvis.tools.attention_filter import AttentionFilterStore


def make_client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_priority_rules_and_focus_mode(tmp_path, monkeypatch):
    store = AttentionFilterStore(str(tmp_path / "attention.db"))
    monkeypatch.setattr(
        "openjarvis.tools.attention_filter.get_attention_filter_store",
        lambda: store,
    )
    client = make_client()
    try:
        saved = client.put(
            "/v1/attention-filter/settings",
            json={"vip_keywords": ["Sonu", "शिव"], "focus_mode": True},
        )
        assert saved.status_code == 200

        urgent = client.post(
            "/v1/attention-filter/classify",
            json={"title": "OTP received", "sender": "Unknown"},
        ).json()
        assert urgent["priority"] == "urgent"
        assert urgent["visible"] is True

        vip = client.post(
            "/v1/attention-filter/classify",
            json={"title": "Message", "sender": "Sonu"},
        ).json()
        assert vip["priority"] == "vip"
        assert vip["visible"] is True

        normal = client.post(
            "/v1/attention-filter/classify",
            json={"title": "Meeting reminder"},
        ).json()
        assert normal["priority"] == "normal"
        assert normal["visible"] is False

        muted = client.post(
            "/v1/attention-filter/classify",
            json={"title": "Festival promotion"},
        ).json()
        assert muted["priority"] == "muted"
        assert muted["visible"] is False
    finally:
        store.close()


def test_settings_validation_and_persistence(tmp_path, monkeypatch):
    store = AttentionFilterStore(str(tmp_path / "attention.db"))
    monkeypatch.setattr(
        "openjarvis.tools.attention_filter.get_attention_filter_store",
        lambda: store,
    )
    client = make_client()
    try:
        assert (
            client.put(
                "/v1/attention-filter/settings",
                json={"focus_mode": True, "urgent_keywords": ["तातडीचे"]},
            ).status_code
            == 200
        )
        assert client.get("/v1/attention-filter/settings").json()["focus_mode"] is True
        invalid = client.put(
            "/v1/attention-filter/settings",
            json={"vip_keywords": [""]},
        )
        assert invalid.status_code == 400
        invalid_notification = client.post(
            "/v1/attention-filter/classify",
            json={"title": ""},
        )
        assert invalid_notification.status_code == 422
    finally:
        store.close()
