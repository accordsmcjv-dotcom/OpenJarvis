"""Tests for the independent Smart Email Assistant draft API."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi", reason="openjarvis[server] not installed")

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.email_assistant_routes import create_email_assistant_router


@pytest.fixture()
def client(tmp_path):
    app = FastAPI()
    app.include_router(
        create_email_assistant_router(db_path=str(tmp_path / "email-assistant.db"))
    )
    with TestClient(app) as test_client:
        yield test_client


def test_create_get_and_list_draft(client):
    created = client.post(
        "/v1/email-assistant/drafts",
        json={
            "recipient": "person@example.com",
            "subject": "Meeting follow-up",
            "body": "Thank you for your time.",
            "tone": "friendly",
            "intent": "Follow up after the meeting",
        },
    )
    assert created.status_code == 201
    draft = created.json()
    assert draft["recipient"] == "person@example.com"
    assert draft["tone"] == "friendly"
    assert draft["id"]

    fetched = client.get(f"/v1/email-assistant/drafts/{draft['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["body"] == "Thank you for your time."

    listed = client.get("/v1/email-assistant/drafts?q=Meeting")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [draft["id"]]


def test_update_and_delete_draft(client):
    created = client.post(
        "/v1/email-assistant/drafts",
        json={"subject": "Original", "body": "Original body"},
    )
    draft_id = created.json()["id"]

    updated = client.patch(
        f"/v1/email-assistant/drafts/{draft_id}",
        json={"subject": "Updated", "tone": "concise"},
    )
    assert updated.status_code == 200
    assert updated.json()["subject"] == "Updated"
    assert updated.json()["tone"] == "concise"
    assert updated.json()["body"] == "Original body"

    deleted = client.delete(f"/v1/email-assistant/drafts/{draft_id}")
    assert deleted.status_code == 204
    assert client.get(f"/v1/email-assistant/drafts/{draft_id}").status_code == 404


def test_missing_draft_returns_404(client):
    assert client.get("/v1/email-assistant/drafts/missing").status_code == 404
    assert (
        client.patch(
            "/v1/email-assistant/drafts/missing", json={"subject": "New"}
        ).status_code
        == 404
    )
    assert client.delete("/v1/email-assistant/drafts/missing").status_code == 404


def test_invalid_draft_is_rejected(client):
    response = client.post(
        "/v1/email-assistant/drafts",
        json={"subject": "", "body": ""},
    )
    assert response.status_code == 422


def test_extra_update_fields_are_rejected(client):
    created = client.post(
        "/v1/email-assistant/drafts",
        json={"subject": "Subject", "body": "Body"},
    )
    response = client.patch(
        f"/v1/email-assistant/drafts/{created.json()['id']}",
        json={"send_now": True},
    )
    assert response.status_code == 422


def test_database_isolated_per_store(tmp_path):
    from openjarvis.email_assistant.store import EmailDraftStore

    first = EmailDraftStore(str(tmp_path / "first.db"))
    second = EmailDraftStore(str(tmp_path / "second.db"))
    try:
        first.create(subject="Private", body="Only in first database")
        assert second.list() == []
    finally:
        first.close()
        second.close()
