"""Tests for the read-only Todoist connector."""

from unittest.mock import patch

import pytest

from openjarvis.connectors.todoist import TodoistConnector


@pytest.fixture
def connector(tmp_path):
    return TodoistConnector(credentials_path=str(tmp_path / "todoist.json"))


def test_token_connect_persists_and_disconnects(connector):
    connector.handle_callback("personal-token")
    assert connector.is_connected()
    connector.disconnect()
    assert not connector.is_connected()


def test_sync_yields_tasks_and_follows_cursor(connector):
    connector.handle_callback("personal-token")
    pages = [
        {
            "results": [
                {
                    "id": "t1",
                    "content": "Pay bill",
                    "description": "Electricity",
                    "updated_at": "2026-12-27T08:00:00Z",
                    "url": "https://app.todoist.com/app/task/t1",  # noqa: E501
                    "priority": 3,
                    "labels": ["Home"],
                }
            ],
            "next_cursor": "next",
        },
        {"items": [{"id": "t2", "content": "Buy groceries", "is_completed": True}]},
    ]
    with patch("openjarvis.connectors.todoist._todoist_api_list", side_effect=pages):
        docs = list(connector.sync())
    assert [doc.doc_id for doc in docs] == ["todoist:t1", "todoist:t2"]
    assert docs[0].content == "Electricity"
    assert docs[0].metadata["priority"] == 3
    assert docs[1].metadata["is_completed"] is True


def test_sync_requires_token(connector):
    with pytest.raises(RuntimeError):
        list(connector.sync())


def test_sync_bounds_pagination(connector):
    connector.handle_callback("personal-token")
    with patch(
        "openjarvis.connectors.todoist._todoist_api_list",
        return_value={"results": [], "next_cursor": "next"},
    ) as call:
        list(connector.sync())
    assert call.call_count == 10
