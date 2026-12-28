"""Read assigned issues from the Linear GraphQL API."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.oauth import delete_tokens, load_tokens, save_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_CREDENTIALS = DEFAULT_CONFIG_DIR / "connectors" / "linear.json"
_QUERY = """query AssignedIssues($limit: Int!) {
  viewer { id name }
  issues(
    filter: { assignee: { isMe: { eq: true } } },
    first: $limit,
    orderBy: updatedAt
  ) {
    nodes {
      id identifier title description url priority dueDate createdAt updatedAt
      state { name } team { name key } project { name }
    }
  }
}"""


@ConnectorRegistry.register("linear")
class LinearConnector(BaseConnector):
    """Read-only access to issues assigned to the authenticated Linear user."""

    connector_id = "linear"
    display_name = "Linear"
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
            raise ValueError("A valid Linear API key is required")
        save_tokens(str(self._credentials_path), {"access_token": token})

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))

    def auth_url(self) -> str:
        return "https://linear.app/settings/api"

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        token = self._token()
        if not token:
            return
        response = httpx.post(
            "https://api.linear.app/graphql",
            headers={"Authorization": token, "Content-Type": "application/json"},
            json={"query": _QUERY, "variables": {"limit": 50}},
            timeout=25.0,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            raise RuntimeError("Linear returned a GraphQL error")
        data = payload.get("data") or {}
        issues = ((data.get("issues") or {}).get("nodes")) or []
        synced = 0
        for item in issues:
            if not isinstance(item, dict):
                continue
            updated = item.get("updatedAt") or item.get("createdAt") or ""
            try:
                timestamp = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                timestamp = datetime.now()
            state = item.get("state") or {}
            team = item.get("team") or {}
            project = item.get("project") or {}
            yield Document(
                doc_id=f"linear:{item.get('id', '')}",
                source="linear",
                doc_type="issue",
                content=json.dumps(item, ensure_ascii=False),
                title=item.get("title", "Untitled issue"),
                timestamp=timestamp,
                url=item.get("url", ""),
                metadata={
                    "identifier": item.get("identifier", ""),
                    "priority": item.get("priority"),
                    "status": state.get("name", ""),
                    "team": team.get("name", ""),
                    "team_key": team.get("key", ""),
                    "project": project.get("name", ""),
                    "due_date": item.get("dueDate"),
                },
            )
            synced += 1
        self._status = SyncStatus(
            state="idle", items_synced=synced, last_sync=datetime.now()
        )

    def sync_status(self) -> SyncStatus:
        return self._status
