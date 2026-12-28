"""Read-only Trello connector using signed OAuth 1.0a requests."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional
from urllib.parse import parse_qsl, quote, urlencode, urlsplit

import httpx

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.connectors.oauth import delete_tokens, load_tokens, save_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ConnectorRegistry

_API = "https://api.trello.com/1"
_DEFAULT_CREDENTIALS_PATH = str(DEFAULT_CONFIG_DIR / "connectors" / "trello.json")
_MAX_BOARDS = 1000
_MAX_CARDS_PER_BOARD = 1000


def _oauth_header(
    method: str,
    url: str,
    *,
    consumer_secret: str,
    token: str,
    token_secret: str,
    params: Optional[Dict[str, Any]] = None,
) -> str:  # noqa: E501
    values: Dict[str, str] = {str(k): str(v) for k, v in (params or {}).items()}
    values.update(
        {
            "oauth_consumer_key": os.getenv("TRELLO_API_KEY", "").strip(),
            "oauth_token": token,
            "oauth_nonce": secrets.token_urlsafe(18),
            "oauth_signature_method": "HMAC-SHA1",
            "oauth_timestamp": str(int(time.time())),
            "oauth_version": "1.0",
        }
    )
    parsed = urlsplit(url)
    values.update(dict(parse_qsl(parsed.query, keep_blank_values=True)))
    base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    normalized = "&".join(
        quote(key, safe="~") + "=" + quote(value, safe="~")
        for key, value in sorted(values.items())
    )
    base = "&".join(
        (method.upper(), quote(base_url, safe="~"), quote(normalized, safe="~"))
    )  # noqa: E501
    signing_key = quote(consumer_secret, safe="~") + "&" + quote(token_secret, safe="~")
    signature = base64.b64encode(
        hmac.new(signing_key.encode(), base.encode(), hashlib.sha1).digest()
    ).decode()
    values["oauth_signature"] = signature
    fields = (
        "oauth_consumer_key",
        "oauth_nonce",
        "oauth_signature",
        "oauth_signature_method",
        "oauth_timestamp",
        "oauth_token",
        "oauth_version",
    )
    return "OAuth " + ", ".join(
        quote(key, safe="~") + '="' + quote(values[key], safe="~") + '"'
        for key in fields
    )


def _trello_get(
    url: str, token: str, token_secret: str, params: Optional[Dict[str, Any]] = None
) -> Any:  # noqa: E501
    api_key = os.getenv("TRELLO_API_KEY", "").strip()
    api_secret = os.getenv("TRELLO_API_SECRET", "").strip()
    if not api_key or not api_secret:
        raise RuntimeError(
            "Configure TRELLO_API_KEY and TRELLO_API_SECRET on the server."
        )  # noqa: E501
    query = urlencode(params or {})
    request_url = url + ("?" + query if query else "")
    header = _oauth_header(
        "GET",
        request_url,
        consumer_secret=api_secret,
        token=token,
        token_secret=token_secret,
    )
    response = httpx.get(request_url, headers={"Authorization": header}, timeout=20.0)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError("Trello returned an invalid collection")
    return payload


@ConnectorRegistry.register("trello")
class TrelloConnector(BaseConnector):
    """Read-only Trello boards and cards. Requires API key/secret and OAuth token pair."""  # noqa: E501

    connector_id = "trello"
    display_name = "Trello"
    auth_type = "token"

    def __init__(self, *, credentials_path: str = "") -> None:
        self._credentials_path = Path(credentials_path or _DEFAULT_CREDENTIALS_PATH)
        self._token = ""
        self._token_secret = ""
        self._status = SyncStatus()
        self._load_tokens()

    def _load_tokens(self) -> None:
        values = load_tokens(str(self._credentials_path)) or {}
        self._token = values.get("access_token", "")
        self._token_secret = values.get("access_token_secret", "")

    def is_connected(self) -> bool:
        return bool(
            os.getenv("TRELLO_API_KEY", "").strip()
            and os.getenv("TRELLO_API_SECRET", "").strip()
            and self._token
            and self._token_secret
        )

    def handle_callback(self, value: str) -> None:
        parts = value.split(":", 1) if isinstance(value, str) else []
        if len(parts) != 2 or not all(part.strip() for part in parts):
            raise ValueError(
                "Paste the Trello OAuth access token and token secret "
                "separated by a colon."
            )  # noqa: E501
        if len(parts[0]) > 4096 or len(parts[1]) > 4096:
            raise ValueError("Trello token pair is too long.")
        save_tokens(
            str(self._credentials_path),
            {
                "access_token": parts[0].strip(),
                "access_token_secret": parts[1].strip(),
            },
        )
        self._token, self._token_secret = parts[0].strip(), parts[1].strip()

    def disconnect(self) -> None:
        delete_tokens(str(self._credentials_path))
        self._token = ""
        self._token_secret = ""
        self._status = SyncStatus()

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        if not self.is_connected():
            raise RuntimeError(
                "Trello API key, API secret and OAuth token pair are required."
            )  # noqa: E501
        if since is not None and since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        self._status = SyncStatus(state="syncing")
        count = 0
        try:
            boards = _trello_get(
                f"{_API}/members/me/boards",
                self._token,
                self._token_secret,
                {
                    "filter": "open",
                    "fields": "id,name,url,closed",
                    "lists": "none",
                    "limit": _MAX_BOARDS,
                },  # noqa: E501
            )
            if len(boards) >= _MAX_BOARDS:
                raise ValueError(
                    "Trello returned 1,000 boards; sync stopped instead of "
                        "silently truncating."
                )  # noqa: E501
            for board in boards[:_MAX_BOARDS]:
                if not isinstance(board, dict):
                    continue
                board_id = board.get("id")
                if not isinstance(board_id, str) or not board_id.isalnum():
                    continue
                board_name = board.get("name", "Trello board")
                yield Document(
                    doc_id=f"trello:board:{board_id}",
                    source="trello",
                    doc_type="board",  # noqa: E501
                    title=board_name,
                    content="",
                    url=board.get("url")
                    if isinstance(board.get("url"), str)
                    and board["url"].startswith("https://trello.com/")
                    else None,  # noqa: E501
                    metadata={
                        "board_id": board_id,
                        "closed": bool(board.get("closed", False)),
                    },  # noqa: E501
                )
                count += 1
                cards = _trello_get(
                    f"{_API}/boards/{board_id}/cards",
                    self._token,
                    self._token_secret,
                    {
                        "fields": (
                            "id,name,desc,due,dueComplete,url,idList,closed,"
                            "dateLastActivity"
                        ),
                        "limit": _MAX_CARDS_PER_BOARD,
                    },  # noqa: E501
                )
                if len(cards) >= _MAX_CARDS_PER_BOARD:
                    raise ValueError(
                        "A Trello board returned 1,000 cards; sync stopped instead of "
                        "silently truncating."
                    )  # noqa: E501
                for card in cards[:_MAX_CARDS_PER_BOARD]:
                    if not isinstance(card, dict) or not isinstance(
                        card.get("id"), str
                    ):  # noqa: E501
                        continue
                    title = card.get("name", "Trello card")
                    content = card.get("desc", "")
                    due = card.get("due", "")
                    try:
                        updated = datetime.fromisoformat(
                            str(card.get("dateLastActivity", "")).replace("Z", "+00:00")
                        )  # noqa: E501
                    except ValueError:
                        updated = datetime.now(timezone.utc)
                    if since and updated <= since:
                        continue
                    yield Document(
                        doc_id=f"trello:card:{card['id']}",
                        source="trello",
                        doc_type="task",  # noqa: E501
                        title=title if isinstance(title, str) else "Trello card",
                        content=content if isinstance(content, str) else "",
                        timestamp=updated,
                        url=card.get("url")
                        if isinstance(card.get("url"), str)
                        and card["url"].startswith("https://trello.com/")
                        else None,  # noqa: E501
                        metadata={
                            "board_id": board_id,
                            "list_id": card.get("idList"),
                            "due": due,
                            "completed": bool(card.get("dueComplete", False)),  # noqa: E501
                            "closed": bool(card.get("closed", False)),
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
