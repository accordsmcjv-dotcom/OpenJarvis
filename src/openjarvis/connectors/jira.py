"""Read-only Jira Cloud issues using an Atlassian API token."""

from __future__ import annotations

import base64
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterator, Optional
from urllib.parse import urlsplit

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.oauth import delete_tokens, load_tokens, save_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_CREDENTIALS = DEFAULT_CONFIG_DIR / "connectors" / "jira.json"


def _base_url(value: str) -> str:
    candidate = value.strip()
    if "://" not in candidate:
        candidate = "https://" + candidate
    parsed = urlsplit(candidate)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(".atlassian.net")
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Use your HTTPS Atlassian Cloud site, such as company.atlassian.net"
        )
    return f"https://{parsed.hostname}"


def _headers(email: str, api_token: str) -> Dict[str, str]:
    encoded = base64.b64encode(f"{email}:{api_token}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {encoded}", "Accept": "application/json"}


@ConnectorRegistry.register("jira")
class JiraConnector(BaseConnector):
    """Read issues assigned to the authenticated Jira Cloud user."""

    connector_id = "jira"
    display_name = "Jira"
    auth_type = "oauth"

    def __init__(self, credentials_path: str = str(_CREDENTIALS)) -> None:
        self._credentials_path = Path(credentials_path)
        self._status = SyncStatus()

    def _credentials(self) -> Dict[str, str]:
        data = load_tokens(str(self._credentials_path)) or {}
        return data if isinstance(data, dict) else {}

    def is_connected(self) -> bool:
        data = self._credentials()
        return all(
            isinstance(data.get(key), str) and bool(data[key])
            for key in ("email", "api_token", "base_url")
        )

    def connect_with_credentials(
        self, email: str, api_token: str, *, base_url: str = ""
    ) -> None:
        if not email.strip() or not api_token.strip():
            raise ValueError("Jira email and API token are required")
        site = _base_url(base_url)
        response = httpx.get(
            f"{site}/rest/api/3/myself",
            headers=_headers(email.strip(), api_token.strip()),
            timeout=20.0,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not payload.get("accountId"):
            raise ValueError("Jira did not confirm the supplied account")
        save_tokens(
            str(self._credentials_path),
            {"email": email.strip(), "api_token": api_token.strip(), "base_url": site},
        )

    def auth_url(self) -> str:
        return "https://id.atlassian.com/manage-profile/security/api-tokens"

    def handle_callback(self, code: str) -> None:
        raise RuntimeError("Jira uses an email, API token and Atlassian site URL")

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        credentials = self._credentials()
        if not self.is_connected():
            return
        jql = "assignee = currentUser() ORDER BY updated DESC"
        response = httpx.get(
            f"{credentials['base_url']}/rest/api/3/search/jql",
            headers=_headers(credentials["email"], credentials["api_token"]),
            params={
                "jql": jql,
                "maxResults": 50,
                "fields": (
                    "summary,status,issuetype,priority,project,updated,created,duedate"
                ),
            },
            timeout=25.0,
        )
        response.raise_for_status()
        payload = response.json()
        synced = 0
        for issue in payload.get("issues", []):
            if not isinstance(issue, dict):
                continue
            fields = issue.get("fields") or {}
            updated = fields.get("updated") or fields.get("created") or ""
            try:
                timestamp = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                timestamp = datetime.now()
            key = issue.get("key", "")
            yield Document(
                doc_id=f"jira:{issue.get('id', key)}",
                source="jira",
                doc_type="issue",
                content=json.dumps(issue, ensure_ascii=False),
                title=fields.get("summary", key or "Jira issue"),
                timestamp=timestamp,
                url=(
                    f"{credentials['base_url']}/browse/{key}"
                    if key
                    else credentials["base_url"]
                ),
                metadata={
                    "issue_key": key,
                    "status": (fields.get("status") or {}).get("name", ""),
                    "issue_type": (fields.get("issuetype") or {}).get("name", ""),
                    "priority": (fields.get("priority") or {}).get("name", ""),
                    "project": (fields.get("project") or {}).get("name", ""),
                    "due_date": fields.get("duedate"),
                },
            )
            synced += 1
        self._status = SyncStatus(
            state="idle", items_synced=synced, last_sync=datetime.now()
        )

    def sync_status(self) -> SyncStatus:
        return self._status
