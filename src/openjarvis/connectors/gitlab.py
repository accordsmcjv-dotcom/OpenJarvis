"""Read projects, assigned issues and merge requests from GitLab."""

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

_CREDENTIALS = DEFAULT_CONFIG_DIR / "connectors" / "gitlab.json"
_API = "https://gitlab.com/api/v4"


def _get(token: str, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    response = httpx.get(
        f"{_API}{path}",
        headers={"PRIVATE-TOKEN": token},
        params=params or {},
        timeout=25.0,
    )
    response.raise_for_status()
    return response.json()


@ConnectorRegistry.register("gitlab")
class GitLabConnector(BaseConnector):
    """Read-only GitLab projects, issues and merge requests."""

    connector_id = "gitlab"
    display_name = "GitLab"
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
            raise ValueError("A valid GitLab personal access token is required")
        save_tokens(str(self._credentials_path), {"access_token": token})

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))

    def auth_url(self) -> str:
        return "https://gitlab.com/-/user_settings/personal_access_tokens"

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        token = self._token()
        if not token:
            return
        projects = _get(
            token,
            "/projects",
            {
                "membership": "true",
                "simple": "true",
                "per_page": 50,
                "order_by": "last_activity_at",
            },
        )
        synced = 0
        for project in projects if isinstance(projects, list) else []:
            if not isinstance(project, dict):
                continue
            updated = project.get("last_activity_at") or ""
            try:
                timestamp = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                timestamp = datetime.now()
            yield Document(
                doc_id=f"gitlab:project:{project.get('id', '')}",
                source="gitlab",
                doc_type="project",
                content=json.dumps(project, ensure_ascii=False),
                title=project.get(
                    "name_with_namespace", project.get("name", "Project")
                ),
                timestamp=timestamp,
                url=project.get("web_url", ""),
                metadata={
                    "project_id": project.get("id"),
                    "visibility": project.get("visibility"),
                },
            )
            synced += 1
            project_id = project.get("id")
            if not project_id:
                continue
            for kind, endpoint in (
                ("issue", "issues"),
                ("merge_request", "merge_requests"),
            ):
                items = _get(
                    token,
                    f"/projects/{project_id}/{endpoint}",
                    {"scope": "assigned_to_me", "state": "opened", "per_page": 50},
                )
                for item in items if isinstance(items, list) else []:
                    if not isinstance(item, dict):
                        continue
                    item_updated = item.get("updated_at") or ""
                    try:
                        item_timestamp = datetime.fromisoformat(
                            item_updated.replace("Z", "+00:00")
                        )
                    except (ValueError, AttributeError):
                        item_timestamp = datetime.now()
                    yield Document(
                        doc_id=f"gitlab:{kind}:{item.get('id', '')}",
                        source="gitlab",
                        doc_type=kind,
                        content=json.dumps(item, ensure_ascii=False),
                        title=item.get("title", kind.replace("_", " ").title()),
                        timestamp=item_timestamp,
                        url=item.get("web_url", ""),
                        metadata={"project_id": project_id, "state": item.get("state")},
                    )
                    synced += 1
                    if synced >= 500:
                        break
                if synced >= 500:
                    break
            if synced >= 500:
                break
        self._status = SyncStatus(
            state="idle", items_synced=synced, last_sync=datetime.now()
        )

    def sync_status(self) -> SyncStatus:
        return self._status
