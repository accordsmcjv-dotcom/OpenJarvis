"""Tests for local Evernote ENEX connector safety and indexing."""

from pathlib import Path

import pytest

from openjarvis.connectors.evernote_enex import EvernoteENEXConnector, _parse_enex


def _write(path: Path, notes: str) -> None:
    path.write_text(f"<en-export>{notes}</en-export>", encoding="utf-8")


def test_sync_reads_enex_notes_and_tags(tmp_path):
    note = (
        "<note><title>Project</title>"
        "<content>&lt;en-note&gt;Hello &lt;b&gt;SHIVAM&lt;/b&gt;"
        "&lt;/en-note&gt;</content>"
        "<guid>g-1</guid><created>20261227T080000Z</created><tag>Work</tag></note>"
    )
    _write(tmp_path / "export.enex", note)
    connector = EvernoteENEXConnector(str(tmp_path))
    docs = list(connector.sync())
    assert len(docs) == 1
    assert docs[0].doc_id == "evernote:g-1"
    assert docs[0].title == "Project"
    assert docs[0].content == "Hello SHIVAM"
    assert docs[0].metadata["tags"] == ["Work"]


def test_rejects_non_enex_xml_doctype_and_oversize(tmp_path):
    bad = tmp_path / "bad.enex"
    bad.write_text("<wrong/>", encoding="utf-8")
    with pytest.raises(ValueError):
        _parse_enex(bad)
    bad.write_text(
        '<!DOCTYPE en-export [<!ENTITY x "boom">]><en-export/>', encoding="utf-8"
    )  # noqa: E501
    with pytest.raises(ValueError):
        _parse_enex(bad)
    bad.write_bytes(b"x" * (25 * 1024 * 1024 + 1))
    with pytest.raises(ValueError):
        _parse_enex(bad)


def test_rejects_more_than_500_notes_without_truncation(tmp_path):
    path = tmp_path / "large.enex"
    notes = "".join(f"<note><title>N{i}</title></note>" for i in range(501))
    _write(path, notes)
    with pytest.raises(ValueError, match="more than 500"):
        _parse_enex(path)


def test_disconnect_clears_folder(tmp_path):
    connector = EvernoteENEXConnector(str(tmp_path))
    assert connector.is_connected()
    connector.disconnect()
    assert not connector.is_connected()
