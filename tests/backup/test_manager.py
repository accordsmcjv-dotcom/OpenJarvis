"""Tests for verified backup creation and safe recovery."""

import json
import zipfile

import pytest

from openjarvis.backup import BackupError, BackupManager


def test_create_verify_and_restore_round_trip(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "notes.txt").write_text("hello", encoding="utf-8")
    nested = source / "nested"
    nested.mkdir()
    (nested / "data.bin").write_bytes(b"\x00\x01\xff")
    archive = tmp_path / "backups" / "snapshot.zip"
    manager = BackupManager()

    created = manager.create(source, archive)
    verified = manager.verify(archive)
    preview = manager.restore(archive, tmp_path / "restored")

    assert created.verified
    assert verified.file_count == 2
    assert verified.total_bytes == 8
    assert preview.restored is False
    assert not (tmp_path / "restored").exists()

    restored = manager.restore(archive, tmp_path / "restored", confirm=True)
    assert restored.restored
    assert (tmp_path / "restored" / "notes.txt").read_text() == "hello"
    assert (
        tmp_path / "restored" / "nested" / "data.bin"
    ).read_bytes() == b"\x00\x01\xff"


def test_verification_detects_modified_archive_content(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "file.txt").write_text("original")
    archive = tmp_path / "backup.zip"
    manager = BackupManager()
    manager.create(source, archive)

    with zipfile.ZipFile(archive, "a") as bundle:
        bundle.writestr("file.txt", "tampered")

    with pytest.raises(BackupError):
        manager.verify(archive)


def test_restore_rejects_existing_destination(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "file.txt").write_text("safe")
    archive = tmp_path / "backup.zip"
    manager = BackupManager()
    manager.create(source, archive)
    destination = tmp_path / "existing"
    destination.mkdir()

    with pytest.raises(BackupError, match="must not already exist"):
        manager.restore(archive, destination, confirm=True)


def test_restore_rejects_path_traversal(tmp_path):
    archive = tmp_path / "malicious.zip"
    manifest = {
        "format": "openjarvis-backup",
        "version": 1,
        "created_at": "test",
        "file_count": 1,
        "total_bytes": 1,
        "files": [{"path": "../escape.txt", "sha256": "0" * 64, "size": 1}],
    }
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("../escape.txt", "x")
        bundle.writestr("openjarvis-backup-manifest.json", json.dumps(manifest))

    with pytest.raises(BackupError):
        BackupManager().verify(archive)


def test_create_rejects_source_symlinks(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("private")
    (source / "link.txt").symlink_to(outside)

    with pytest.raises(BackupError, match="Symbolic links"):
        BackupManager().create(source, tmp_path / "backup.zip")
