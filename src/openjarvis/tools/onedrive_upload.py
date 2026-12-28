"""Approval-gated OneDrive text-file upload tool."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from openjarvis.connectors.oauth import load_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_CREDENTIALS = DEFAULT_CONFIG_DIR / "connectors" / "onedrive.json"
_ALLOWED_EXTENSION = re.compile(r"\.(txt|md|csv|json)$", re.IGNORECASE)


@ToolRegistry.register("onedrive_upload_text_file")
class OneDriveUploadTool(BaseTool):
    """Upload a small text file only after interactive confirmation."""

    tool_id = "onedrive_upload_text_file"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="onedrive_upload_text_file",
            description="Upload a small text, Markdown, CSV or JSON file to the OneDrive root. Requires explicit user confirmation.",  # noqa: E501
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
        if (
            not isinstance(filename, str)
            or len(filename) > 120
            or filename in {"", ".", ".."}
        ):  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content="A valid filename is required.",
                success=False,
            )  # noqa: E501
        if (
            Path(filename).name != filename
            or "/" in filename
            or "\\" in filename
            or not _ALLOWED_EXTENSION.search(filename)
        ):  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content="Only root-level .txt, .md, .csv or .json filenames are accepted.",
                success=False,
            )  # noqa: E501
        if not isinstance(content, str) or len(content.encode("utf-8")) > 1_000_000:
            return ToolResult(
                tool_name=self.tool_id,
                content="File content must be text and at most 1 MB.",
                success=False,
            )  # noqa: E501
        tokens = load_tokens(str(_CREDENTIALS)) or {}
        token = tokens.get("access_token") or tokens.get("token", "")
        if not token:
            return ToolResult(
                tool_name=self.tool_id,
                content="OneDrive OAuth authorization is required.",
                success=False,
            )  # noqa: E501
        url = (
            "https://graph.microsoft.com/v1.0/me/drive/root:/"
            + quote(filename, safe="")
            + ":/content"
        )  # noqa: E501
        try:
            response = httpx.put(
                url,
                headers={
                    "Authorization": f"***",
                    "Content-Type": "text/plain; charset=utf-8",
                },  # noqa: E501
                content=content.encode("utf-8"),
                timeout=30.0,
            )
            response.raise_for_status()
            payload = response.json()
            web_url = payload.get("webUrl", "") if isinstance(payload, dict) else ""
            return ToolResult(
                tool_name=self.tool_id,
                content="OneDrive accepted the file upload."
                + (
                    f" {web_url}"
                    if isinstance(web_url, str) and web_url.startswith("https://")
                    else ""
                ),
                success=True,
            )  # noqa: E501
        except (httpx.HTTPError, ValueError) as exc:
            return ToolResult(
                tool_name=self.tool_id,
                content=f"OneDrive upload failed: {exc}",
                success=False,
            )  # noqa: E501
            return ToolResult(tool_name=self.tool_id, content=f"OneDrive upload failed: {exc}", success=False)  # noqa: E501
