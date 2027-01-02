"""OneDrive connector — read-only root metadata sync via Microsoft Graph."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.microsoft_todo import _trusted_graph_url
from openjarvis.connectors.oauth import delete_tokens, load_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_GRAPH_BASE = "https://graph.microsoft.com/v1.0"
_DEFAULT_CREDENTIALS_PATH = str(DEFAULT_CONFIG_DIR / "connectors" / "onedrive.json")
_MAX_PAGES = 10
_MAX_ITEMS = 500


def _onedrive_get(
    token: str, url: str, params: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:  # noqa: E501
    if not _trusted_graph_url(url):
        raise ValueError("OneDrive pagination URL is not trusted")
    response = httpx.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Microsoft Graph returned an invalid OneDrive response")
    return payload


@ConnectorRegistry.register("onedrive")
class OneDriveConnector(BaseConnector):
    """Read-only OneDrive root file/folder metadata connector."""

    connector_id = "onedrive"
    display_name = "OneDrive"
    auth_type = "oauth"

    def __init__(self, *, credentials_path: str = "") -> None:
        self._credentials_path = Path(credentials_path or _DEFAULT_CREDENTIALS_PATH)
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
        tokens = load_tokens(str(self._credentials_path)) or {}
        token = tokens.get("access_token") or tokens.get("token", "")
        if not token:
            raise RuntimeError("OneDrive OAuth authorization is required")
        self._status = SyncStatus(state="syncing")
        url = cursor or f"{_GRAPH_BASE}/me/drive/root/children"
        params: Optional[Dict[str, str]] = {"$top": "100"}
        count = 0
        try:
            for page_index in range(_MAX_PAGES):
                page = _onedrive_get(token, url, params)
                params = None
                items = page.get("value", [])
                if not isinstance(items, list):
                    raise ValueError("OneDrive returned an invalid item collection")
                for item in items:
                    if not isinstance(item, dict) or not isinstance(
                        item.get("id"), str
                    ):  # noqa: E501
                        continue
                    modified = item.get("lastModifiedDateTime", "")
                    try:
                        timestamp = datetime.fromisoformat(
                            modified.replace("Z", "+00:00")
                        )  # noqa: E501
                    except (AttributeError, ValueError):
                        timestamp = datetime.now(timezone.utc)
                    if since and timestamp <= since:
                        continue
                    file_info = item.get("file", {})
                    folder_info = item.get("folder", {})
                    is_folder = isinstance(folder_info, dict) and bool(folder_info)
                    size = item.get("size", 0)
                    yield Document(
                        doc_id=f"onedrive:{item['id']}",
                        source="onedrive",
                        doc_type="folder" if is_folder else "file",
                        title=item.get("name", "OneDrive item"),
                        content="",
                        timestamp=timestamp,
                        url=item.get("webUrl")
                        if isinstance(item.get("webUrl"), str)
                        and item["webUrl"].startswith("https://")
                        else None,  # noqa: E501
                        metadata={
                            "is_folder": is_folder,
                            "size_bytes": size if isinstance(size, int) else 0,
                            "mime_type": file_info.get("mimeType", "")
                            if isinstance(file_info, dict)
                            else "",  # noqa: E501
                            "parent_id": item.get("parentReference", {}).get("id", "")
                            if isinstance(item.get("parentReference"), dict)
                            else "",  # noqa: E501
                        },
                    )
                    count += 1
                next_link = page.get("@odata.nextLink", "")
                if not next_link:
                    break
                if count >= _MAX_ITEMS:
                    raise ValueError(
                        "OneDrive root contains more than 500 items; sync stopped "
                        "instead of silently truncating."
                    )  # noqa: E501
                if not isinstance(next_link, str) or not _trusted_graph_url(next_link):
                    raise ValueError("OneDrive returned an untrusted pagination URL")
                if page_index == _MAX_PAGES - 1:
                    raise ValueError(
                        "OneDrive has more than 10 pages; sync stopped instead of "
                        "silently truncating."
                    )  # noqa: E501
                url = next_link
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
