"""Tests for approval-gated Google Sheets and OneDrive writes."""

from unittest.mock import Mock, patch

from openjarvis.tools.google_sheets_append import GoogleSheetsAppendTool
from openjarvis.tools.onedrive_upload import OneDriveUploadTool


def test_google_sheets_append_requires_confirmation_and_bounds_values():
    tool = GoogleSheetsAppendTool()
    assert tool.spec.requires_confirmation is True
    assert not tool.execute(
        spreadsheet_id="bad", range="Sheet1!A1:Z1", values=[["x"]]
    ).success  # noqa: E501
    assert not tool.execute(
        spreadsheet_id="abcdefghij", range="bad-range", values=[["x"]]
    ).success  # noqa: E501


def test_google_sheets_append_calls_google_api_after_validation():
    tool = GoogleSheetsAppendTool()
    response = {"updates": {"updatedRows": 1}}
    with (
        patch(
            "openjarvis.tools.google_sheets_append.resolve_google_credentials",
            return_value="/tmp/google.json",
        ),
        patch(
            "openjarvis.tools.google_sheets_append.call_with_refresh",
            return_value=response,
        ) as call,
    ):
        result = tool.execute(
            spreadsheet_id="abcdefghij",
            range="Sheet1!A1:Z1",
            values=[["done", 1]],
        )
    assert result.success
    assert call.call_args.args[2:] == ("abcdefghij", "Sheet1!A1:Z1", [["done", 1]])


def test_onedrive_upload_requires_confirmation_and_safe_filename(monkeypatch, tmp_path):
    tool = OneDriveUploadTool()
    assert tool.spec.requires_confirmation is True
    assert not tool.execute(filename="../secret.txt", content="x").success
    monkeypatch.setattr(
        "openjarvis.tools.onedrive_upload._CREDENTIALS", tmp_path / "onedrive.json"
    )  # noqa: E501
    (tmp_path / "onedrive.json").write_text(
        '{"access_token":"test-token"}', encoding="utf-8"
    )  # noqa: E501
    response = Mock(status_code=200)
    response.json.return_value = {
        "name": "notes.txt",
        "webUrl": "https://onedrive.live.com/file",
    }  # noqa: E501
    with patch(
        "openjarvis.tools.onedrive_upload.httpx.put", return_value=response
    ) as put:  # noqa: E501
        result = tool.execute(filename="notes.txt", content="hello")
    assert result.success
    assert put.call_args.args[0].startswith("https://graph.microsoft.com/")
