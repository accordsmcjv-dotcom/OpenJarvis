"""Tests for the read-only Google Keep connector."""

from unittest.mock import patch

import pytest

from openjarvis.connectors.google_keep import GoogleKeepConnector, _note_text


@pytest.fixture
def connector(tmp_path):
    path = tmp_path / "google_keep.json"
    path.write_text('{"access_token":"fake-token"}', encoding="utf-8")
    return GoogleKeepConnector(credentials_path=str(path))


def test_note_text_supports_text_and_list_notes():
    assert _note_text({"body": {"text": {"text": "hello"}}}) == "hello"
    assert (
        _note_text(
            {
                "body": {
                    "list": {
                        "listItems": [
                            {"text": {"text": "one"}},
                            {"text": {"text": "two"}},
                        ]
                    }
                }
            }
        )
        == "one\ntwo"
    )


def test_sync_reads_pages_and_skips_trashed_notes(connector):
    pages = [
        {
            "notes": [
                {
                    "name": "notes/1",
                    "title": "Keep note",
                    "body": {"text": {"text": "hello"}},  # noqa: E501
                    "updateTime": "2026-12-27T08:00:00Z",
                    "labels": [{"name": "Work"}],
                },
                {"name": "notes/2", "title": "Trash", "trashed": True},
            ],
            "nextPageToken": "next",
        },
        {
            "notes": [
                {
                    "name": "notes/3",
                    "title": "Second",
                    "body": {"text": {"text": "world"}},
                }
            ]
        },  # noqa: E501
    ]
    with patch(
        "openjarvis.connectors.google_keep.call_with_refresh", side_effect=pages
    ):  # noqa: E501
        docs = list(connector.sync())
    assert [doc.doc_id for doc in docs] == [
        "google_keep:notes/1",
        "google_keep:notes/3",
    ]  # noqa: E501
    assert docs[0].content == "hello"
    assert docs[0].metadata["labels"] == ["Work"]
    assert connector.sync_status().items_synced == 2


def test_sync_is_bounded_to_ten_pages(connector):
    with patch(
        "openjarvis.connectors.google_keep.call_with_refresh",
        return_value={"notes": [], "nextPageToken": "next"},
    ) as call:
        list(connector.sync())
    assert call.call_count == 10


def test_keep_registration_and_disconnect(connector):
    assert GoogleKeepConnector.connector_id == "google_keep"
    assert connector.is_connected()
    connector.disconnect()
    assert not connector.is_connected()
