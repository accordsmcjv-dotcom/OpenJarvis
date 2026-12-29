"""Todoist connector — read-only task sync using a personal API token."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.oauth import delete_tokens, load_tokens, save_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_TODOIST_API_BASE = "https://api.todoist.com/api/v1"
_DEFAULT_CREDENTIALS_PATH = str(DEFAULT_CONFIG_DIR / "connectors" / "todoist.json")
_MAX_SYNC_PAGES = 10


def _todoist_api_list(token: str, *, cursor: str = "") -> Dict[str, Any]:
    params: Dict[str, str] = {"limit": "100"}
    if cursor:
        params["cursor"] = cursor
    response = httpx.get(
        f"{_TODOIST_API_BASE}/tasks",
        headers={"Authorization": f"Bearer {token}"},
        params=params,
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Todoist returned an invalid task payload")
    items = payload.get("results", payload.get("items", []))
    if not isinstance(items, list):
        raise ValueError("Todoist returned an invalid task list")
    return payload


def _parse_timestamp(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


@ConnectorRegistry.register("todoist")
class TodoistConnector(BaseConnector):
    """Read-only Todoist task connector using a user-supplied personal token."""

    connector_id = "todoist"
    display_name = "Todoist"
    auth_type = "token"

    def __init__(self, *, credentials_path: str = "") -> None:
        self._credentials_path = Path(credentials_path or _DEFAULT_CREDENTIALS_PATH)
        self._token = ""
        self._status = SyncStatus()
        self._load_token()

    def _load_token(self) -> None:
        tokens = load_tokens(str(self._credentials_path)) or {}
        self._token = (
            tokens.get("api_token")
            or tokens.get("access_token")
            or tokens.get("token", "")
        )  # noqa: E501

    def is_connected(self) -> bool:
        return bool(self._token)

    def handle_callback(self, token: str) -> None:
        token = token.strip()
        if not token or len(token) > 4096:
            raise ValueError("A valid Todoist personal API token is required")
        save_tokens(str(self._credentials_path), {"api_token": token})
        self._token = token

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))
        self._token = ""
        self._status = SyncStatus()

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        if not self._token:
            raise RuntimeError("Todoist personal API token is not configured")
        if since is not None and since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        self._status = SyncStatus(state="syncing")
        next_cursor = cursor or ""
        pages = 0
        count = 0
        try:
            while pages < _MAX_SYNC_PAGES:
                payload = _todoist_api_list(self._token, cursor=next_cursor)
                tasks = payload.get("results", payload.get("items", []))
                for task in tasks:
                    if not isinstance(task, dict):
                        continue
                    task_id = task.get("id")
                    if not isinstance(task_id, (str, int)):
                        continue
                    updated = _parse_timestamp(str(task.get("updated_at", "")))
                    if since and updated <= since:
                        continue
                    title = task.get("content", "")
                    description = task.get("description", "")
                    url = task.get("url", "")
                    yield Document(
                        doc_id=f"todoist:{task_id}",
                        source="todoist",
                        doc_type="task",
                        title=title if isinstance(title, str) else "Untitled task",
                        content=description if isinstance(description, str) else "",
                        timestamp=updated,
                        url=url
                        if isinstance(url, str) and url.startswith("https://")
                        else None,  # noqa: E501
                        metadata={
                            "project_id": task.get("project_id"),
                            "labels": task.get("labels", []),
                            "priority": task.get("priority"),
                            "is_completed": bool(task.get("is_completed", False)),
                            "due": task.get("due"),
                        },
                    )
                    count += 1
                pages += 1
                next_cursor = payload.get("next_cursor", "") or ""
                if not isinstance(next_cursor, str) or not next_cursor:
                    break
            self._status = SyncStatus(
                state="idle",
                items_synced=count,
                items_total=count,
                last_sync=datetime.now(timezone.utc),
                cursor=next_cursor or None,
            )
        except Exception as exc:
            self._status = SyncStatus(state="error", items_synced=count, error=str(exc))
            raise

    def sync_status(self) -> SyncStatus:
        return self._status
