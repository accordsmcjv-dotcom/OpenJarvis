"""Microsoft To Do connector — read-only task sync via Microsoft Graph."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional
from urllib.parse import quote, urlsplit

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.oauth import delete_tokens, load_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_GRAPH_BASE = "https://graph.microsoft.com/v1.0"
_DEFAULT_CREDENTIALS_PATH = str(
    DEFAULT_CONFIG_DIR / "connectors" / "microsoft_todo.json"
)  # noqa: E501
_MAX_PAGES_PER_COLLECTION = 10
_MAX_TASK_LISTS = 50


def _trusted_graph_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https"
            and parsed.hostname == "graph.microsoft.com"
            and parsed.port in (None, 443)
            and not parsed.username
            and not parsed.password
        )
    except ValueError:
        return False


def _graph_get(
    token: str, url: str, *, params: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:  # noqa: E501
    if not _trusted_graph_url(url):
        raise ValueError("Microsoft Graph pagination URL is not trusted")
    response = httpx.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Microsoft Graph returned an invalid payload")
    return payload


def _parse_timestamp(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


@ConnectorRegistry.register("microsoft_todo")
class MicrosoftTodoConnector(BaseConnector):
    """Read-only Microsoft To Do task connector; requires Graph Tasks.Read OAuth."""

    connector_id = "microsoft_todo"
    display_name = "Microsoft To Do"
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
        tokens = load_tokens(str(self._credentials_path)) or {}
        token = tokens.get("access_token") or tokens.get("token", "")
        if not token:
            raise RuntimeError("Microsoft To Do OAuth authorization is required")
        if since is not None and since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        self._status = SyncStatus(state="syncing")
        count = 0
        try:
            lists_payload = _graph_get(
                token, f"{_GRAPH_BASE}/me/todo/lists", params={"$top": "50"}
            )  # noqa: E501
            lists = lists_payload.get("value", [])
            if not isinstance(lists, list):
                raise ValueError(
                    "Microsoft To Do returned an invalid task-list collection"
                )  # noqa: E501
            if len(lists) > _MAX_TASK_LISTS or lists_payload.get("@odata.nextLink"):
                raise ValueError(
                    "Microsoft To Do has more than 50 task lists; sync stopped "
                    "instead of silently truncating."
                )  # noqa: E501
            for task_list in lists[:_MAX_TASK_LISTS]:
                if not isinstance(task_list, dict):
                    continue
                list_id = task_list.get("id")
                list_name = task_list.get("displayName", "Tasks")
                if not isinstance(list_id, str) or not list_id:
                    continue
                url = f"{_GRAPH_BASE}/me/todo/lists/{quote(list_id, safe='')}/tasks"
                params: Optional[Dict[str, str]] = {"$top": "100"}
                for page_index in range(_MAX_PAGES_PER_COLLECTION):
                    page = _graph_get(token, url, params=params)
                    params = None
                    tasks = page.get("value", [])
                    if not isinstance(tasks, list):
                        raise ValueError(
                            "Microsoft To Do returned an invalid task collection"
                        )  # noqa: E501
                    for task in tasks:
                        if not isinstance(task, dict):
                            continue
                        task_id = task.get("id")
                        if not isinstance(task_id, str) or not task_id:
                            continue
                        updated = _parse_timestamp(
                            str(task.get("lastModifiedDateTime", ""))
                        )  # noqa: E501
                        if since and updated <= since:
                            continue
                        body = task.get("body", {})
                        content = (
                            body.get("content", "") if isinstance(body, dict) else ""
                        )  # noqa: E501
                        due = task.get("dueDateTime", {})
                        yield Document(
                            doc_id=f"microsoft_todo:{list_id}:{task_id}",
                            source="microsoft_todo",
                            doc_type="task",
                            title=task.get("title", "Untitled task"),
                            content=content if isinstance(content, str) else "",
                            timestamp=updated,
                            metadata={
                                "task_list": list_name,
                                "status": task.get("status", "notStarted"),
                                "importance": task.get("importance", "normal"),
                                "due": due.get("dateTime", "")
                                if isinstance(due, dict)
                                else "",  # noqa: E501
                                "is_reminder_on": bool(task.get("isReminderOn", False)),
                            },
                        )
                        count += 1
                    next_link = page.get("@odata.nextLink", "")
                    if not next_link:
                        break
                    if not isinstance(next_link, str) or not _trusted_graph_url(
                        next_link
                    ):  # noqa: E501
                        raise ValueError(
                            "Microsoft To Do returned an untrusted pagination URL"
                        )  # noqa: E501
                    if page_index == _MAX_PAGES_PER_COLLECTION - 1:
                        raise ValueError(
                            "Microsoft To Do has more than 10 pages in a task list; sync "
                            "stopped instead of silently truncating."
                        )  # noqa: E501
                    url = next_link
            self._status = SyncStatus(
                state="idle",
                items_synced=count,
                items_total=count,
                last_sync=datetime.now(timezone.utc),
            )
        except Exception as exc:
            self._status = SyncStatus(state="error", items_synced=count, error=str(exc))
            raise

    def sync_status(self) -> SyncStatus:
        return self._status
