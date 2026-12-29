"""Read assigned Asana tasks for the signed-in user."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.oauth import delete_tokens, load_tokens, save_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_CREDENTIALS = DEFAULT_CONFIG_DIR / "connectors" / "asana.json"
_API = "https://app.asana.com/api/1.0"


def _get(
    token: str, path: str, params: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    response = httpx.get(
        f"{_API}{path}",
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=25.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Asana returned an invalid response")
    return payload


@ConnectorRegistry.register("asana")
class AsanaConnector(BaseConnector):
    """Sync tasks assigned to the authenticated Asana user."""

    connector_id = "asana"
    display_name = "Asana"
    auth_type = "token"

    def __init__(self, credentials_path: str = str(_CREDENTIALS)) -> None:
        self._credentials_path = Path(credentials_path)
        self._status = SyncStatus()

    def _token(self) -> str:
        tokens = load_tokens(str(self._credentials_path)) or {}
        value = tokens.get("access_token") or tokens.get("token", "")
        return value if isinstance(value, str) else ""

    def is_connected(self) -> bool:
        return bool(self._token())

    def handle_callback(self, code: str) -> None:
        token = code.strip()
        if not token or len(token) > 4096:
            raise ValueError("A valid Asana personal access token is required")
        save_tokens(str(self._credentials_path), {"access_token": token})

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))

    def auth_url(self) -> str:
        return "https://app.asana.com/0/my-apps"

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        token = self._token()
        if not token:
            return
        user = _get(
            token,
            "/users/me",
            {"opt_fields": "gid,name,workspaces.gid,workspaces.name"},
        )
        workspaces = (user.get("data") or {}).get("workspaces") or []
        synced = 0
        for workspace in workspaces[:5]:
            workspace_id = workspace.get("gid")
            if not isinstance(workspace_id, str) or not workspace_id:
                continue
            offset = cursor if synced == 0 and cursor else None
            for _ in range(5):
                params = {
                    "assignee": "me",
                    "workspace": workspace_id,
                    "limit": 100,
                    "opt_fields": (
                        "gid,name,notes,completed,due_on,created_at,modified_at,"
                        "permalink_url,projects.name"
                    ),
                }
                if offset:
                    params["offset"] = offset
                payload = _get(token, "/tasks", params)
                for item in payload.get("data", []):
                    if not isinstance(item, dict):
                        continue
                    updated = item.get("modified_at") or item.get("created_at") or ""
                    try:
                        timestamp = datetime.fromisoformat(
                            updated.replace("Z", "+00:00")
                        )
                    except (ValueError, AttributeError):
                        timestamp = datetime.now()
                    yield Document(
                        doc_id=f"asana:{item.get('gid', '')}",
                        source="asana",
                        doc_type="task",
                        content=json.dumps(item, ensure_ascii=False),
                        title=item.get("name", "Untitled task"),
                        timestamp=timestamp,
                        url=item.get("permalink_url", ""),
                        metadata={
                            "workspace_id": workspace_id,
                            "workspace": workspace.get("name", ""),
                            "completed": bool(item.get("completed")),
                            "due_on": item.get("due_on"),
                        },
                    )
                    synced += 1
                next_page = payload.get("next_page") or {}
                offset = (
                    next_page.get("offset") if isinstance(next_page, dict) else None
                )
                if not offset or synced >= 500:
                    break
            if synced >= 500:
                break
        self._status = SyncStatus(
            state="idle", items_synced=synced, last_sync=datetime.now()
        )

    def sync_status(self) -> SyncStatus:
        return self._status
