"""Google Sheets connector — bounded, read-only spreadsheet indexing."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional
from urllib.parse import quote

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.google_auth import call_with_refresh
from openjarvis.connectors.oauth import (
    delete_tokens,
    load_tokens,
    resolve_google_credentials,
)
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_DRIVE_API = "https://www.googleapis.com/drive/v3"
_SHEETS_API = "https://sheets.googleapis.com/v4"
_DEFAULT_CREDENTIALS_PATH = str(
    DEFAULT_CONFIG_DIR / "connectors" / "google_sheets.json"
)  # noqa: E501
_MAX_SPREADSHEETS = 20
_MAX_TABS_PER_SHEET = 10
_MAX_ROWS = 100
_MAX_COLUMNS = 20
_MAX_CELL_CHARS = 500


def _google_get(
    token: str, url: str, *, params: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:  # noqa: E501
    response = httpx.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Google API returned an invalid response")
    return payload


def _drive_list_spreadsheets(token: str) -> Dict[str, Any]:
    return _google_get(
        token,
        f"{_DRIVE_API}/files",
        params={
            "q": "mimeType='application/vnd.google-apps.spreadsheet' and trashed=false",
            "pageSize": str(_MAX_SPREADSHEETS),
            "orderBy": "modifiedTime desc",
            "fields": "files(id,name,webViewLink,modifiedTime),nextPageToken",
        },
    )


def _sheets_metadata(token: str, spreadsheet_id: str) -> Dict[str, Any]:
    if not spreadsheet_id or len(spreadsheet_id) > 200 or "/" in spreadsheet_id:
        raise ValueError("Invalid spreadsheet ID")
    return _google_get(
        token,
        f"{_SHEETS_API}/spreadsheets/{quote(spreadsheet_id, safe='')}",  # noqa: E501
        params={"fields": "spreadsheetId,properties.title,sheets.properties"},
    )  # noqa: E501


def _sheets_values(token: str, spreadsheet_id: str, sheet_title: str) -> Dict[str, Any]:
    if not sheet_title or len(sheet_title) > 100:
        raise ValueError("Invalid sheet title")
    range_a1 = f"'{sheet_title.replace(chr(39), chr(39) * 2)}'!A1:T100"
    url = f"{_SHEETS_API}/spreadsheets/{quote(spreadsheet_id, safe='')}/values/{quote(range_a1, safe='!:$')}"  # noqa: E501
    return _google_get(token, url, params={"majorDimension": "ROWS"})


def _timestamp(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return datetime.now(timezone.utc)


@ConnectorRegistry.register("google_sheets")
class GoogleSheetsConnector(BaseConnector):
    """Read-only Google Sheets connector; no spreadsheet mutations are performed."""

    connector_id = "google_sheets"
    display_name = "Google Sheets"
    auth_type = "oauth"

    def __init__(self, *, credentials_path: str = "") -> None:
        self._credentials_path = Path(
            resolve_google_credentials(credentials_path or _DEFAULT_CREDENTIALS_PATH)
        )
        self._status = SyncStatus()

    def is_connected(self) -> bool:
        tokens = load_tokens(str(self._credentials_path)) or {}
        return bool(tokens.get("access_token") or tokens.get("token"))

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))
        self._status = SyncStatus()

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        if since is not None and since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        self._status = SyncStatus(state="syncing")
        count = 0
        try:
            listing = call_with_refresh(
                _drive_list_spreadsheets, str(self._credentials_path)
            )  # noqa: E501
            files = listing.get("files", [])
            if not isinstance(files, list):
                raise ValueError("Google Drive returned an invalid spreadsheet list")
            if listing.get("nextPageToken"):
                raise ValueError(
                    "More than 20 spreadsheets found; narrow the Drive selection "
                    "before syncing."
                )  # noqa: E501
            for item in files[:_MAX_SPREADSHEETS]:
                if not isinstance(item, dict):
                    continue
                spreadsheet_id = item.get("id")
                if not isinstance(spreadsheet_id, str) or not spreadsheet_id:
                    continue
                metadata = call_with_refresh(
                    _sheets_metadata, str(self._credentials_path), spreadsheet_id
                )  # noqa: E501
                properties = metadata.get("properties", {})
                title = (
                    properties.get("title", item.get("name", "Spreadsheet"))
                    if isinstance(properties, dict)
                    else item.get("name", "Spreadsheet")
                )  # noqa: E501
                tabs = metadata.get("sheets", [])
                if not isinstance(tabs, list):
                    continue
                if len(tabs) > _MAX_TABS_PER_SHEET:
                    raise ValueError(
                        "A spreadsheet has more than 10 tabs; sync stopped instead of "
                        "silently skipping tabs."
                    )  # noqa: E501
                for tab in tabs:
                    tab_props = (
                        tab.get("properties", {}) if isinstance(tab, dict) else {}
                    )  # noqa: E501
                    tab_title = (
                        tab_props.get("title", "")
                        if isinstance(tab_props, dict)
                        else ""
                    )  # noqa: E501
                    if not isinstance(tab_title, str) or not tab_title:
                        continue
                    values = call_with_refresh(
                        _sheets_values,
                        str(self._credentials_path),
                        spreadsheet_id,
                        tab_title,  # noqa: E501
                    )
                    rows = values.get("values", [])
                    if not isinstance(rows, list):
                        continue
                    if len(rows) > _MAX_ROWS or any(
                        isinstance(row, list) and len(row) > _MAX_COLUMNS
                        for row in rows
                    ):  # noqa: E501
                        raise ValueError(
                            "A sheet exceeds the 100-row or 20-column indexing limit; "
                            "no rows were silently truncated."
                        )  # noqa: E501
                    if any(
                        isinstance(cell, str) and len(cell) > _MAX_CELL_CHARS
                        for row in rows
                        if isinstance(row, list)
                        for cell in row
                    ):  # noqa: E501
                        raise ValueError(
                            "A cell exceeds the 500-character indexing limit; "
                            "content was not silently truncated."
                        )  # noqa: E501
                    rendered = []
                    for row in rows:
                        if not isinstance(row, list):
                            continue
                        rendered.append("\t".join(str(cell) for cell in row))
                    modified = _timestamp(str(item.get("modifiedTime", "")))
                    if since and modified <= since:
                        continue
                    yield Document(
                        doc_id=f"google_sheets:{spreadsheet_id}:{tab_props.get('sheetId', tab_title)}",  # noqa: E501
                        source="google_sheets",
                        doc_type="spreadsheet",
                        title=f"{title} — {tab_title}",
                        content="\n".join(rendered),
                        timestamp=modified,
                        url=item.get("webViewLink")
                        if isinstance(item.get("webViewLink"), str)
                        else None,  # noqa: E501
                        metadata={
                            "spreadsheet_id": spreadsheet_id,
                            "sheet_title": tab_title,  # noqa: E501
                            "rows_indexed": len(rendered),
                            "read_only": True,
                        },
                    )
                    count += 1
            self._status = SyncStatus(
                state="idle",
                items_synced=count,
                items_total=count,  # noqa: E501
                last_sync=datetime.now(timezone.utc),
            )
        except Exception as exc:
            self._status = SyncStatus(state="error", items_synced=count, error=str(exc))
            raise

    def sync_status(self) -> SyncStatus:
        return self._status
