"""Unified privacy review facade for host, application, and text data.

The guardian composes existing checks; it does not claim to monitor network
traffic, inspect private stores, or certify provider retention policies.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openjarvis.security.data_boundary_audit import (
    DataBoundaryReport,
    build_data_boundary_report,
)
from openjarvis.security.scanner import PIIScanner, SecretScanner


@dataclass(frozen=True, slots=True)
class PrivacyTextFinding:
    """Privacy-safe summary of a detected value; never includes matched text."""

    scanner: str
    pattern: str
    severity: str
    start: int
    end: int
    recommendation: str


@dataclass(frozen=True, slots=True)
class PrivacyTextReport:
    """Result of scanning caller-supplied text."""

    findings: tuple[PrivacyTextFinding, ...]
    redacted_text: str

    @property
    def clean(self) -> bool:
        return not self.findings

    def to_dict(self) -> dict[str, Any]:
        return {
            "clean": self.clean,
            "finding_count": len(self.findings),
            "findings": [
                {
                    "scanner": item.scanner,
                    "pattern": item.pattern,
                    "severity": item.severity,
                    "start": item.start,
                    "end": item.end,
                    "recommendation": item.recommendation,
                }
                for item in self.findings
            ],
            "redacted_text": self.redacted_text,
        }


class PrivacyGuardian:
    """Coordinate host, configuration-boundary, and text privacy checks.

    Host checks are injectable for deterministic tests. The default host scan
    reuses the existing platform-aware PrivacyScanner. Configuration auditing
    only inspects config, environment-variable presence, and file existence;
    it does not read private user content from local stores.
    """

    def __init__(self, host_scanner: Any | None = None) -> None:
        self._host_scanner = host_scanner
        self._secret_scanner = SecretScanner()
        self._pii_scanner = PIIScanner()

    def scan_text(self, text: str) -> PrivacyTextReport:
        """Detect secrets and PII, returning redacted text and safe metadata."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        secret_result = self._secret_scanner.scan(text)
        pii_result = self._pii_scanner.scan(text)
        findings: list[PrivacyTextFinding] = []
        for scanner_name, result in (
            ("secrets", secret_result),
            ("pii", pii_result),
        ):
            for item in result.findings:
                findings.append(
                    PrivacyTextFinding(
                        scanner=scanner_name,
                        pattern=item.pattern_name,
                        severity=item.threat_level.value,
                        start=item.start,
                        end=item.end,
                        recommendation=(
                            "Remove or redact this value before sharing the text."
                        ),
                    )
                )
        # Apply both scanners' redaction methods; no raw match is exposed in
        # the report metadata.
        redacted = self._secret_scanner.redact(text)
        redacted = self._pii_scanner.redact(redacted)
        findings.sort(key=lambda item: (item.start, item.end, item.scanner))
        return PrivacyTextReport(tuple(findings), redacted)

    def audit_configuration(
        self,
        config: Any,
        root: Path | None,
        *,
        config_loaded: bool = True,
        config_error: str = "",
        root_error: str = "",
    ) -> DataBoundaryReport:
        """Audit configured data paths without opening private store contents."""
        return build_data_boundary_report(
            config,
            root,
            config_loaded=config_loaded,
            config_error=config_error,
            root_error=root_error,
        )

    def scan_host(self, *, quick: bool = False) -> list[Any]:
        """Run existing platform checks, omitting unavailable checks."""
        scanner = self._host_scanner
        if scanner is None:
            from openjarvis.cli.scan_cmd import PrivacyScanner

            scanner = PrivacyScanner()
        return scanner.run_quick() if quick else scanner.run_all()

    def review(
        self,
        *,
        config: Any | None = None,
        root: Path | None = None,
        include_host: bool = True,
        quick_host: bool = False,
    ) -> dict[str, Any]:
        """Return one JSON-safe review assembled from available check layers."""
        host_results = self.scan_host(quick=quick_host) if include_host else []
        boundary = (
            self.audit_configuration(config, root) if config is not None else None
        )
        host_summary = {
            status: sum(1 for item in host_results if item.status == status)
            for status in ("ok", "warn", "fail", "skip")
        }
        return {
            "schema_version": 1,
            "host": [
                {
                    "name": item.name,
                    "status": item.status,
                    "message": item.message,
                    "platform": item.platform,
                }
                for item in host_results
            ],
            "host_summary": host_summary,
            "data_boundaries": (
                boundary.to_dict(show_paths=False) if boundary is not None else None
            ),
            "scope": (
                "Configuration and host posture checks only; not network "
                "monitoring, provider-retention certification, or legal advice."
            ),
        }


__all__ = ["PrivacyGuardian", "PrivacyTextFinding", "PrivacyTextReport"]

# CI refresh after latest main integration.
