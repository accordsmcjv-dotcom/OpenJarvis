from __future__ import annotations

from pathlib import Path

import pytest

from openjarvis.security.privacy_guardian import PrivacyGuardian


class _HostResult:
    def __init__(self, name: str, status: str):
        self.name = name
        self.status = status
        self.message = "check result"
        self.platform = "all"


class _HostScanner:
    def run_all(self):
        return [_HostResult("disk encryption", "warn"), _HostResult("sync", "ok")]

    def run_quick(self):
        return [_HostResult("disk encryption", "warn")]


def test_scan_text_redacts_secret_and_pii_without_echoing_values():
    guardian = PrivacyGuardian(host_scanner=_HostScanner())
    secret = "sk-" + "a" * 24
    text = f"contact private.user@example.com and key {secret}"

    report = guardian.scan_text(text)
    payload = report.to_dict()

    assert not report.clean
    assert "[REDACTED:" in report.redacted_text
    assert "private.user@example.com" not in report.redacted_text
    assert secret not in report.redacted_text
    assert all(secret not in str(item) for item in payload["findings"])
    assert all(
        "private.user@example.com" not in str(item) for item in payload["findings"]
    )
    assert {item["scanner"] for item in payload["findings"]} == {"secrets", "pii"}


def test_scan_text_rejects_non_string_input():
    with pytest.raises(TypeError, match="text must be a string"):
        PrivacyGuardian().scan_text(None)


def test_host_scan_uses_injected_scanner_and_summarizes():
    guardian = PrivacyGuardian(host_scanner=_HostScanner())

    report = guardian.review(include_host=True)

    assert report["host_summary"] == {"ok": 1, "warn": 1, "fail": 0, "skip": 0}
    assert report["data_boundaries"] is None
    assert len(report["host"]) == 2


def test_review_omits_host_scan_when_requested():
    report = PrivacyGuardian(host_scanner=_HostScanner()).review(include_host=False)

    assert report["host"] == []
    assert report["host_summary"]["warn"] == 0


def test_configuration_audit_uses_redacted_paths(tmp_path: Path):
    config = type("Config", (), {})()
    config.analytics = type("Analytics", (), {"enabled": False})()
    config.traces = type("Traces", (), {"enabled": False})()
    report = PrivacyGuardian().audit_configuration(config, tmp_path)

    payload = report.to_dict(show_paths=False)
    assert payload["schema_version"] == 1
    assert "findings" in payload
    assert str(tmp_path.resolve()) not in str(payload)
