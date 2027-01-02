"""Tests for Microsoft To Do Graph connector."""

from unittest.mock import patch

import pytest

from openjarvis.connectors.microsoft_todo import (
    MicrosoftTodoConnector,
    _trusted_graph_url,
)


@pytest.fixture
def connector(tmp_path):
    path = tmp_path / "microsoft_todo.json"
    path.write_text('{"access_token":"test-token"}', encoding="utf-8")
    return MicrosoftTodoConnector(credentials_path=str(path))


def test_trusted_graph_pagination_rejects_external_hosts():
    assert _trusted_graph_url("https://graph.microsoft.com/v1.0/me/todo/lists")
    assert not _trusted_graph_url("https://graph.microsoft.com.evil.test/next")
    assert not _trusted_graph_url("http://graph.microsoft.com/next")
    assert not _trusted_graph_url("https://user@graph.microsoft.com/next")


def test_sync_yields_tasks_and_follows_only_trusted_pagination(connector):
    pages = [
        {"value": [{"id": "list-1", "displayName": "Personal"}]},
        {
            "value": [
                {
                    "id": "task-1",
                    "title": "Pay bill",
                    "status": "notStarted",
                    "lastModifiedDateTime": "2026-12-27T08:00:00Z",
                    "body": {"content": "Electricity"},
                }
            ],
            "@odata.nextLink": "https://graph.microsoft.com/v1.0/me/todo/lists/list-1/tasks?$skip=1",
        },  # noqa: E501
        {"value": [{"id": "task-2", "title": "Buy milk", "status": "completed"}]},
    ]
    with patch(
        "openjarvis.connectors.microsoft_todo._graph_get", side_effect=pages
    ) as get:  # noqa: E501
        docs = list(connector.sync())
    assert [doc.doc_id for doc in docs] == [
        "microsoft_todo:list-1:task-1",
        "microsoft_todo:list-1:task-2",
    ]
    assert docs[0].content == "Electricity"
    assert docs[0].metadata["task_list"] == "Personal"
    assert get.call_count == 3


def test_sync_requires_oauth(connector):
    connector.disconnect()
    with pytest.raises(RuntimeError):
        list(connector.sync())
