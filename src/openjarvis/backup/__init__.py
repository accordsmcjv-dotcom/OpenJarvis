"""Verified, local-first backup and recovery for user-selected directories.

Archives are portable ZIP files with a SHA-256 manifest. Restore is deliberately
opt-in, validates every member before writing, and only targets a new directory.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

_MANIFEST = "openjarvis-backup-manifest.json"
_FORMAT = "openjarvis-backup"
_VERSION = 1
_CHUNK_SIZE = 1024 * 1024


class BackupError(ValueError):
    """Raised when a backup cannot be safely created, verified, or restored."""


@dataclass(frozen=True, slots=True)
class BackupReport:
    """Summary of a created or verified backup."""

    archive: Path
    file_count: int
    total_bytes: int
    created_at: str
    verified: bool = True


@dataclass(frozen=True, slots=True)
class RestoreReport:
    """Summary of a restore validation or completed restore."""

    destination: Path
    file_count: int
    total_bytes: int
    restored: bool


def _digest(path: Path) -> tuple[str, int]:
    hasher = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(_CHUNK_SIZE):
            hasher.update(chunk)
            size += len(chunk)
    return hasher.hexdigest(), size


def _safe_member(name: str) -> PurePosixPath:
    member = PurePosixPath(name)
    if (
        not name
        or member.is_absolute()
        or not member.parts
        or any(part in {"", ".", ".."} for part in member.parts)
        or "\\" in name
        or ":" in member.parts[0]
        or name == _MANIFEST
    ):
        raise BackupError(f"Unsafe archive path: {name!r}")
    return member


class BackupManager:
    """Create, verify, and safely restore backups of explicitly selected folders."""

    def create(self, source: str | Path, archive: str | Path) -> BackupReport:
        source_path = Path(source).expanduser().resolve(strict=True)
        archive_path = Path(archive).expanduser().absolute()
        if not source_path.is_dir():
            raise BackupError("Backup source must be a directory.")
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            archive_path.parent.resolve().relative_to(source_path)
        except ValueError:
            pass
        else:
            raise BackupError("Backup archive must be outside the source directory.")
        if archive_path.exists() and archive_path.is_dir():
            raise BackupError("Archive destination is a directory.")

        entries: list[dict[str, Any]] = []
        files: list[tuple[Path, str]] = []
        for path in sorted(source_path.rglob("*")):
            if path.is_symlink():
                raise BackupError(f"Symbolic links are not supported: {path}")
            if path.is_file():
                relative = path.relative_to(source_path).as_posix()
                if relative == _MANIFEST:
                    raise BackupError(f"Source contains reserved filename: {_MANIFEST}")
                digest, size = _digest(path)
                entries.append(
                    {
                        "path": relative,
                        "sha256": digest,
                        "size": size,
                        "mode": stat.S_IMODE(path.stat().st_mode) & 0o777,
                    }
                )
                files.append((path, relative))
            elif not path.is_dir():
                raise BackupError(f"Unsupported filesystem entry: {path}")

        created_at = datetime.now(timezone.utc).isoformat()
        manifest = {
            "format": _FORMAT,
            "version": _VERSION,
            "created_at": created_at,
            "file_count": len(entries),
            "total_bytes": sum(item["size"] for item in entries),
            "files": entries,
        }
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{archive_path.name}.", suffix=".tmp", dir=archive_path.parent
        )
        os.close(fd)
        temporary = Path(temp_name)
        try:
            with zipfile.ZipFile(
                temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
            ) as bundle:
                for path, relative in files:
                    bundle.write(path, arcname=relative)
                bundle.writestr(
                    _MANIFEST,
                    json.dumps(manifest, sort_keys=True, separators=(",", ":")),
                )
            self.verify(temporary)
            os.replace(temporary, archive_path)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        return BackupReport(
            archive=archive_path,
            file_count=len(entries),
            total_bytes=manifest["total_bytes"],
            created_at=created_at,
        )

    def verify(self, archive: str | Path) -> BackupReport:
        archive_path = Path(archive).expanduser().resolve(strict=True)
        try:
            with zipfile.ZipFile(archive_path, "r") as bundle:
                names = bundle.namelist()
                if len(names) != len(set(names)) or _MANIFEST not in names:
                    raise BackupError(
                        "Backup manifest is missing or archive has duplicate paths."
                    )
                raw = bundle.read(_MANIFEST)
                manifest = json.loads(raw)
                if not isinstance(manifest, dict):
                    raise BackupError("Backup manifest must be a JSON object.")
                if (
                    manifest.get("format") != _FORMAT
                    or manifest.get("version") != _VERSION
                    or not isinstance(manifest.get("files"), list)
                ):
                    raise BackupError("Unsupported or invalid backup manifest.")
                expected: dict[str, dict[str, Any]] = {}
                for item in manifest["files"]:
                    if not isinstance(item, dict):
                        raise BackupError("Manifest file entries must be objects.")
                    name = item.get("path")
                    if not isinstance(name, str):
                        raise BackupError("Manifest file paths must be strings.")
                    member = _safe_member(name)
                    if name in expected or name not in names:
                        raise BackupError(
                            "Manifest contains duplicate or missing files."
                        )
                    if not isinstance(item.get("size"), int) or item["size"] < 0:
                        raise BackupError("Invalid file size in backup manifest.")
                    if (
                        not isinstance(item.get("sha256"), str)
                        or len(item["sha256"]) != 64
                        or any(
                            char not in "0123456789abcdef"
                            for char in item["sha256"]
                        )
                    ):
                        raise BackupError("Invalid file digest in backup manifest.")
                    mode = item.get("mode", 0o600)
                    if not isinstance(mode, int) or mode < 0 or mode > 0o777:
                        raise BackupError("Invalid file mode in backup manifest.")
                    expected[member.as_posix()] = item
                if set(names) != set(expected) | {_MANIFEST}:
                    raise BackupError("Archive contains unlisted files.")
                total = 0
                for name, item in expected.items():
                    info = bundle.getinfo(name)
                    file_type = (info.external_attr >> 16) & 0o170000
                    if info.is_dir() or file_type not in {0, stat.S_IFREG}:
                        raise BackupError(f"Non-regular archive member: {name}")
                    hasher = hashlib.sha256()
                    size = 0
                    with bundle.open(info) as stream:
                        while chunk := stream.read(_CHUNK_SIZE):
                            hasher.update(chunk)
                            size += len(chunk)
                    if size != item["size"] or hasher.hexdigest() != item["sha256"]:
                        raise BackupError(f"Backup integrity check failed: {name}")
                    total += size
                if (
                    manifest.get("file_count") != len(expected)
                    or manifest.get("total_bytes") != total
                ):
                    raise BackupError(
                        "Backup manifest totals do not match its contents."
                    )
        except (zipfile.BadZipFile, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise BackupError("Backup archive is corrupt or malformed.") from exc
        return BackupReport(
            archive=archive_path,
            file_count=len(expected),
            total_bytes=total,
            created_at=str(manifest.get("created_at", "")),
        )

    def restore(
        self,
        archive: str | Path,
        destination: str | Path,
        *,
        confirm: bool = False,
    ) -> RestoreReport:
        report = self.verify(archive)
        target = Path(destination).expanduser().absolute()
        if target.exists():
            raise BackupError("Restore destination must not already exist.")
        if not confirm:
            return RestoreReport(target, report.file_count, report.total_bytes, False)

        target.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(
            tempfile.mkdtemp(prefix=f".{target.name}.restore-", dir=target.parent)
        )
        try:
            with zipfile.ZipFile(report.archive, "r") as bundle:
                manifest = json.loads(bundle.read(_MANIFEST))
                for item in manifest["files"]:
                    relative = _safe_member(item["path"])
                    output = staging.joinpath(*relative.parts)
                    output.parent.mkdir(parents=True, exist_ok=True)
                    with (
                        bundle.open(relative.as_posix()) as source,
                        output.open("xb") as dest,
                    ):
                        while chunk := source.read(_CHUNK_SIZE):
                            dest.write(chunk)
                    os.chmod(output, int(item.get("mode", 0o600)) & 0o777)
            # Keep the target absent until the complete staged tree is ready to publish.
            if target.exists():
                raise BackupError("Restore destination appeared during restore.")
            os.replace(staging, target)
        except Exception:
            import shutil

            shutil.rmtree(staging, ignore_errors=True)
            raise
        return RestoreReport(target, report.file_count, report.total_bytes, True)


__all__ = ["BackupError", "BackupManager", "BackupReport", "RestoreReport"]
