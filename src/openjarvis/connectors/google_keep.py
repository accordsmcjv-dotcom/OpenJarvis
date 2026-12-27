"""Google Keep connector — read-only note sync through the Google Keep API."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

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

_KEEP_API_BASE = "https://keep.googleapis.com/v1"
_DEFAULT_CREDENTIALS_PATH = str(DEFAULT_CONFIG_DIR / "connectors" / "google_keep.json")
_MAX_SYNC_PAGES = 10


def _keep_api_list(
    token: str, *, page_size: int = 100, page_token: str = ""
) -> Dict[str, Any]:  # noqa: E501
    if not 1 <= page_size <= 100:
        raise ValueError("Google Keep page size must be between 1 and 100")
    params: Dict[str, Any] = {"pageSize": page_size}
    if page_token:
        params["pageToken"] = page_token
    response = httpx.get(
        f"{_KEEP_API_BASE}/notes",
        headers={"Authorization": f"Bearer {token}"},
        params=params,
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("notes", []), list):
        raise ValueError("Google Keep returned an invalid notes payload")
    return payload


def _note_text(note: Dict[str, Any]) -> str:
    body = note.get("body", {})
    if not isinstance(body, dict):
        return ""
    text_body = body.get("text", {})
    if isinstance(text_body, dict) and isinstance(text_body.get("text"), str):
        return text_body["text"]
    list_body = body.get("list", {})
    if isinstance(list_body, dict):
        items = list_body.get("listItems", [])
        if isinstance(items, list):
            return "\n".join(
                str(item.get("text", {}).get("text", ""))
                for item in items
                if isinstance(item, dict) and isinstance(item.get("text"), dict)
            )
    return ""


def _parse_timestamp(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


@ConnectorRegistry.register("google_keep")
class GoogleKeepConnector(BaseConnector):
    """Read-only Google Keep notes connector. Requires Keep API OAuth scope."""

    connector_id = "google_keep"
    display_name = "Google Keep"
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
        page_token = cursor or ""
        if since is not None and since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        self._status = SyncStatus(state="syncing")
        pages = 0
        count = 0
        try:
            while pages < _MAX_SYNC_PAGES:
                payload = call_with_refresh(
                    _keep_api_list,
                    str(self._credentials_path),
                    page_size=100,
                    page_token=page_token,
                )
                notes = payload.get("notes", [])
                if not isinstance(notes, list):
                    raise ValueError("Google Keep notes response is malformed")
                for note in notes:
                    if not isinstance(note, dict) or note.get("trashed", False):
                        continue
                    name = note.get("name", "")
                    if not isinstance(name, str) or not name:
                        continue
                    title = (
                        note.get("title", "")
                        if isinstance(note.get("title", ""), str)
                        else ""
                    )  # noqa: E501
                    content = _note_text(note)
                    updated = _parse_timestamp(str(note.get("updateTime", "")))
                    if since and updated <= since:
                        continue
                    labels = note.get("labels", [])
                    label_names = (
                        [
                            item.get("name", "")
                            for item in labels
                            if isinstance(item, dict)
                            and isinstance(item.get("name", ""), str)  # noqa: E501
                        ]
                        if isinstance(labels, list)
                        else []
                    )
                    yield Document(
                        doc_id=f"google_keep:{name}",
                        source="google_keep",
                        doc_type="note",
                        title=title or "Untitled note",
                        content=content,
                        timestamp=updated,
                        metadata={
                            "labels": label_names,
                            "create_time": note.get("createTime", ""),
                        },  # noqa: E501
                    )
                    count += 1
                pages += 1
                page_token = payload.get("nextPageToken", "")
                if not isinstance(page_token, str) or not page_token:
                    break
            self._status = SyncStatus(
                state="idle",
                items_synced=count,
                items_total=count,
                last_sync=datetime.now(timezone.utc),
                cursor=page_token or None,
            )
        except Exception as exc:
            self._status = SyncStatus(state="error", items_synced=count, error=str(exc))
            raise

    def sync_status(self) -> SyncStatus:
        return self._status
