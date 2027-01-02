"""Local Evernote ENEX connector with bounded, read-only note indexing."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterator, Optional

from lxml import etree as ElementTree

from openjarvis.connectors._stubs import BaseConnector, Document, SyncStatus
from openjarvis.core.registry import ConnectorRegistry

_MAX_ENEX_BYTES = 25 * 1024 * 1024
_MAX_NOTES = 500
_MAX_CONTENT_CHARS = 100_000


class _PlainText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        value = data.strip()
        if value:
            self.parts.append(value)

    def text(self) -> str:
        return " ".join(self.parts)


def _plain_text(value: str) -> str:
    parser = _PlainText()
    parser.feed(value)
    parser.close()
    return re.sub(r"\s+", " ", unescape(parser.text())).strip()[:_MAX_CONTENT_CHARS]


def _timestamp(value: str) -> datetime:
    try:
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return datetime.now(timezone.utc)


def _parse_enex(path: Path) -> list[Document]:
    size = path.stat().st_size
    if size > _MAX_ENEX_BYTES:
        raise ValueError(f"Evernote ENEX file exceeds {_MAX_ENEX_BYTES} bytes")
    raw = path.read_bytes()
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError(
            "Evernote ENEX document types and entity declarations are not accepted"
        )  # noqa: E501
    try:
        parser = ElementTree.XMLParser(
            resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False
        )  # noqa: E501
        root = ElementTree.fromstring(raw, parser=parser)
    except ElementTree.ParseError as exc:
        raise ValueError(f"Invalid Evernote ENEX XML: {path.name}") from exc
    if root.tag != "en-export":
        raise ValueError(f"Not an Evernote ENEX export: {path.name}")
    notes = root.findall("note")
    if len(notes) > _MAX_NOTES:
        raise ValueError(
            f"Evernote ENEX file contains more than {_MAX_NOTES} notes; "
            "import was not truncated"
        )  # noqa: E501
    documents: list[Document] = []
    for note in notes:
        title = (note.findtext("title") or "Untitled note").strip()
        content = _plain_text(note.findtext("content") or "")
        guid = (note.findtext("guid") or "").strip()
        created = (note.findtext("created") or "").strip()
        updated = (note.findtext("updated") or "").strip()
        tags = [
            (item.text or "").strip()
            for item in note.findall("tag")
            if (item.text or "").strip()
        ]  # noqa: E501
        identity = (
            guid or hashlib.sha256((title + "\0" + content).encode("utf-8")).hexdigest()
        )  # noqa: E501
        documents.append(
            Document(
                doc_id=f"evernote:{identity}",
                source="evernote",
                doc_type="note",
                title=title,
                content=content,
                timestamp=_timestamp(updated or created),
                metadata={
                    "guid": guid,
                    "tags": tags,
                    "created": created,
                    "updated": updated,  # noqa: E501
                    "export_file": path.name,
                },
            )
        )
    return documents


@ConnectorRegistry.register("evernote")
class EvernoteENEXConnector(BaseConnector):
    """Read-only local ENEX folder connector; it never modifies source exports."""

    connector_id = "evernote"
    display_name = "Evernote (ENEX export)"
    auth_type = "filesystem"

    def __init__(self, vault_path: str = "") -> None:
        self._vault_path = vault_path
        self._status = SyncStatus()

    def is_connected(self) -> bool:
        return bool(self._vault_path and Path(self._vault_path).is_dir())

    def disconnect(self) -> None:
        self._vault_path = ""
        self._status = SyncStatus()

    def sync(
        self, *, since: Optional[datetime] = None, cursor: Optional[str] = None
    ) -> Iterator[Document]:
        if not self.is_connected():
            raise RuntimeError("Select a folder containing Evernote .enex exports")
        files = sorted(Path(self._vault_path).rglob("*.enex"))
        if since is not None and since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        self._status = SyncStatus(state="syncing")
        count = 0
        seen: set[str] = set()
        try:
            for path in files:
                for doc in _parse_enex(path):
                    if doc.doc_id in seen:
                        continue
                    seen.add(doc.doc_id)
                    if since and doc.timestamp <= since:
                        continue
                    if count >= _MAX_NOTES:
                        raise ValueError(
                            f"Evernote folder contains more than {_MAX_NOTES} notes; sync stopped without silently skipping notes"  # noqa: E501
                        )
                    yield doc
                    count += 1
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
