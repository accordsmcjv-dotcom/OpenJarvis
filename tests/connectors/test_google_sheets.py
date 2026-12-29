"""Tests for bounded, read-only Google Sheets connector."""

from unittest.mock import patch

import pytest

from openjarvis.connectors.google_sheets import GoogleSheetsConnector, _sheets_values


@pytest.fixture
def connector(tmp_path):
    path = tmp_path / "google_sheets.json"
    path.write_text('{"access_token":"fake-token"}', encoding="utf-8")
    return GoogleSheetsConnector(credentials_path=str(path))


def test_sync_indexes_sheet_tabs_with_bounded_values(connector):
    with patch(
        "openjarvis.connectors.google_sheets.call_with_refresh",
        side_effect=[
            {
                "files": [
                    {
                        "id": "sheet-1",
                        "name": "Budget",
                        "webViewLink": "https://docs.google.com/spreadsheets/d/sheet-1",
                        "modifiedTime": "2026-12-27T08:00:00Z",
                    }
                ]
            },  # noqa: E501
            {
                "properties": {"title": "Budget"},
                "sheets": [{"properties": {"sheetId": 0, "title": "January"}}],
            },  # noqa: E501
            {"values": [["Item", "Cost"], ["Rent", 1000]]},
        ],
    ) as call:
        docs = list(connector.sync())
    assert len(docs) == 1
    assert docs[0].title == "Budget — January"
    assert "Rent\t1000" in docs[0].content
    assert docs[0].metadata["read_only"] is True
    assert call.call_count == 3


def test_values_range_is_bounded_and_encoded():
    with patch(
        "openjarvis.connectors.google_sheets._google_get", return_value={"values": []}
    ) as get:  # noqa: E501
        _sheets_values("token", "sheet-id", "Bob's Data")
    assert "A1%3AT100" in get.call_args.args[1] or "A1:T100" in get.call_args.args[1]


def test_connector_requires_oauth(connector):
    connector.disconnect()
    assert not connector.is_connected()
    with patch(
        "openjarvis.connectors.google_sheets.call_with_refresh",
        side_effect=RuntimeError("missing"),
    ):  # noqa: E501
        with pytest.raises(RuntimeError):
            list(connector.sync())
