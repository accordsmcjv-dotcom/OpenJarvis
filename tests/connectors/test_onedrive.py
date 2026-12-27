"""Tests for read-only OneDrive connector."""

from unittest.mock import patch

import pytest

from openjarvis.connectors.onedrive import OneDriveConnector


@pytest.fixture
def connector(tmp_path):
    path = tmp_path / "onedrive.json"
    path.write_text('{"access_token":"test-token"}', encoding="utf-8")
    return OneDriveConnector(credentials_path=str(path))


def test_sync_yields_bounded_file_metadata(connector):
    with patch(
        "openjarvis.connectors.onedrive._onedrive_get",
        return_value={
            "value": [
                {
                    "id": "file-1",
                    "name": "notes.txt",
                    "size": 20,
                    "file": {"mimeType": "text/plain"},
                    "webUrl": "https://onedrive.live.com/file",  # noqa: E501
                    "lastModifiedDateTime": "2026-12-27T08:00:00Z",
                },
                {"id": "folder-1", "name": "Archive", "folder": {"childCount": 2}},
            ]
        },
    ):
        docs = list(connector.sync())
    assert len(docs) == 2
    assert docs[0].doc_type == "file"
    assert docs[0].metadata["mime_type"] == "text/plain"
    assert docs[1].doc_type == "folder"


def test_sync_rejects_untrusted_pagination_link(connector):
    with patch(
        "openjarvis.connectors.onedrive._onedrive_get",
        return_value={
            "value": [],
            "@odata.nextLink": "https://graph.microsoft.com.evil.test/next",
        },
    ):
        with pytest.raises(ValueError, match="untrusted"):
            list(connector.sync())


def test_sync_requires_oauth(connector):
    connector.disconnect()
    with pytest.raises(RuntimeError):
        list(connector.sync())
