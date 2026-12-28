"""Tests for SpotifyConnector — Spotify Web API."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from openjarvis.core.registry import ConnectorRegistry


def test_spotify_registered():
    from openjarvis.connectors.spotify import SpotifyConnector

    ConnectorRegistry.register_value("spotify", SpotifyConnector)
    assert ConnectorRegistry.contains("spotify")
    cls = ConnectorRegistry.get("spotify")
    assert cls.connector_id == "spotify"
    assert cls.display_name == "Spotify"
    assert cls.auth_type == "oauth"


_RECENTLY_PLAYED_RESPONSE = {
    "items": [
        {
            "played_at": "2026-04-01T08:30:00Z",
            "track": {
                "id": "track1",
                "name": "Bohemian Rhapsody",
                "artists": [{"name": "Queen"}],
                "album": {"name": "A Night at the Opera"},
                "duration_ms": 354000,
                "external_urls": {"spotify": "https://open.spotify.com/track/track1"},
            },
        },
        {
            "played_at": "2026-04-01T08:25:00Z",
            "track": {
                "id": "track2",
                "name": "Stairway to Heaven",
                "artists": [{"name": "Led Zeppelin"}],
                "album": {"name": "Led Zeppelin IV"},
                "duration_ms": 482000,
                "external_urls": {"spotify": "https://open.spotify.com/track/track2"},
            },
        },
    ]
}


@pytest.fixture()
def connector(tmp_path):
    from openjarvis.connectors.spotify import SpotifyConnector

    token_path = tmp_path / "spotify.json"
    token_path.write_text('{"access_token": "fake-token"}', encoding="utf-8")
    return SpotifyConnector(token_path=str(token_path))


def test_sync_yields_tracks_and_playlists(connector):
    def fake_get(_token, endpoint, params=None):
        if endpoint == "me/player/recently-played":
            return _RECENTLY_PLAYED_RESPONSE
        if endpoint == "me/playlists":
            return {
                "items": [
                    {
                        "id": "playlist1",
                        "name": "Focus",
                        "owner": {"display_name": "User"},
                        "tracks": {"total": 12},
                        "public": False,
                        "collaborative": False,
                        "external_urls": {
                            "spotify": "https://open.spotify.com/playlist/playlist1"
                        },
                    }
                ]
            }
        raise AssertionError(endpoint)

    with patch("openjarvis.connectors.spotify._spotify_api_get", side_effect=fake_get):
        docs = list(connector.sync(since=datetime(2026, 4, 1)))

    tracks = [doc for doc in docs if doc.doc_type == "recently_played"]
    playlists = [doc for doc in docs if doc.doc_type == "playlist"]
    assert len(tracks) == 2
    assert len(playlists) == 1
    assert tracks[0].source == "spotify"
    assert "Queen" in tracks[0].title
    assert tracks[0].metadata["track_name"] == "Bohemian Rhapsody"
    assert playlists[0].title == "Focus"
    assert playlists[0].metadata["track_count"] == 12


@pytest.mark.parametrize(
    "contents",
    [
        '{"client_id": "id", "client_secret": "secret"}',
        '{"access_token": ""}',
        "not-json",
    ],
)
def test_client_registration_file_is_not_connected(
    tmp_path: Path,
    contents: str,
) -> None:
    from openjarvis.connectors.spotify import SpotifyConnector

    token_path = tmp_path / "spotify.json"
    token_path.write_text(contents, encoding="utf-8")

    assert SpotifyConnector(token_path=str(token_path)).is_connected() is False
