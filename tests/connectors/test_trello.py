"""Tests for Trello OAuth 1.0a read-only connector."""

from unittest.mock import Mock, patch

import pytest

from openjarvis.connectors.trello import TrelloConnector, _oauth_header


def test_trello_connector_requires_key_secret_and_token_pair(tmp_path, monkeypatch):
    connector = TrelloConnector(credentials_path=str(tmp_path / "trello.json"))
    monkeypatch.setenv("TRELLO_API_KEY", "key")
    monkeypatch.setenv("TRELLO_API_SECRET", "secret")
    connector.handle_callback("access-token:access-secret")
    assert connector.is_connected()
    connector.disconnect()
    assert not connector.is_connected()


def test_oauth_header_contains_signature_fields(monkeypatch):
    monkeypatch.setenv("TRELLO_API_KEY", "api-key")
    header = _oauth_header("GET", "https://api.trello.com/1/members/me/boards",
                           consumer_secret="api-secret", token="access-token",
                           token_secret="access-secret")
    assert header.startswith("OAuth ")
    assert 'oauth_consumer_key="api-key"' in header
    assert 'oauth_token="access-token"' in header
    assert 'oauth_signature="' in header


def test_sync_reads_boards_and_cards(connector=None, tmp_path=None, monkeypatch=None):
    # Explicit fixture setup keeps the OAuth credential file isolated.
    import tempfile
    from pathlib import Path
    if tmp_path is None:
        tmp_path = Path(tempfile.mkdtemp())
    monkeypatch = monkeypatch or pytest.MonkeyPatch()
    monkeypatch.setenv("TRELLO_API_KEY", "api-key")
    monkeypatch.setenv("TRELLO_API_SECRET", "api-secret")
    item = TrelloConnector(credentials_path=str(tmp_path / "trello.json"))
    item.handle_callback("access-token:access-secret")
    with patch("openjarvis.connectors.trello._trello_get", side_effect=[
        [{"id": "board123", "name": "SHIVAM", "url": "https://trello.com/b/board123"}],
        [{"id": "card123", "name": "Wake word", "desc": "Test offline mode",
          "url": "https://trello.com/c/card123", "idList": "list1"}],
    ]):
        docs = list(item.sync())
    assert [doc.doc_type for doc in docs] == ["board", "task"]
    assert docs[1].title == "Wake word"
