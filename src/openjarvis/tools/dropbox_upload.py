"""Approval-gated upload of small text files to Dropbox."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import httpx

from openjarvis.connectors.oauth import load_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_CREDENTIALS = str(DEFAULT_CONFIG_DIR / "connectors" / "dropbox.json")
_ALLOWED = {".txt", ".md", ".csv", ".json"}
_FILENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,119}$")


@ToolRegistry.register("dropbox_upload_text_file")
class DropboxUploadTextFileTool(BaseTool):
    """Upload a root-level text file after explicit user approval."""

    tool_id = "dropbox_upload_text_file"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="dropbox_upload_text_file",
            description=(
                "Upload a small text, Markdown, CSV or JSON file to the Dropbox root. "
                "Always requires explicit user confirmation."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "minLength": 1, "maxLength": 120},
                    "content": {"type": "string", "maxLength": 1000000},
                },
                "required": ["filename", "content"],
                "additionalProperties": False,
            },
            category="productivity",
            requires_confirmation=True,
            required_capabilities=["network:fetch"],
            timeout_seconds=30.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        filename = params.get("filename")
        content = params.get("content")
        if not isinstance(filename, str) or not _FILENAME.fullmatch(filename):
            return ToolResult(
                tool_name=self.tool_id,
                content="Use a simple root-level filename.",
                success=False,
            )
        if Path(filename).suffix.lower() not in _ALLOWED or filename in {".", ".."}:
            return ToolResult(
                tool_name=self.tool_id,
                content="Only .txt, .md, .csv and .json files are allowed.",
                success=False,
            )
        if not isinstance(content, str) or len(content.encode("utf-8")) > 1_000_000:
            return ToolResult(
                tool_name=self.tool_id,
                content="File content must be text and at most 1 MB.",
                success=False,
            )
        tokens = load_tokens(_CREDENTIALS) or {}
        token = tokens.get("access_token") or tokens.get("token", "")
        if not isinstance(token, str) or not token:
            return ToolResult(
                tool_name=self.tool_id,
                content="Connect Dropbox with OAuth first.",
                success=False,
            )
        try:
            response = httpx.post(
                "https://content.dropboxapi.com/2/files/upload",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/octet-stream",
                    "Dropbox-API-Arg": json.dumps(
                        {
                            "path": f"/{filename}",
                            "mode": "add",
                            "autorename": True,
                            "mute": False,
                            "strict_conflict": False,
                        }
                    ),
                },
                content=content.encode("utf-8"),
                timeout=30.0,
            )
            response.raise_for_status()
            payload = response.json()
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Dropbox accepted {payload.get('name', filename)}.",
                success=True,
            )
        except (httpx.HTTPError, ValueError) as exc:
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Dropbox upload failed: {exc}",
                success=False,
            )
