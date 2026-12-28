"""Approval-gated Google Sheets row append tool."""

from __future__ import annotations

import re
from typing import Any, Dict
from urllib.parse import quote

import httpx

from openjarvis.connectors.google_auth import call_with_refresh
from openjarvis.connectors.oauth import resolve_google_credentials
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_SPREADSHEET_ID = re.compile(r"^[A-Za-z0-9_-]{10,200}$")
_RANGE = re.compile(
    r"^'?[\w .-]{1,100}'?![A-Z]{1,3}[1-9][0-9]*(?::[A-Z]{1,3}[1-9][0-9]*)?$"
)  # noqa: E501
_CREDENTIALS = str(DEFAULT_CONFIG_DIR / "connectors" / "google_sheets.json")


def _append_rows(
    token: str, spreadsheet_id: str, range_a1: str, values: list[list[Any]]
) -> Dict[str, Any]:  # noqa: E501
    url = (
        "https://sheets.googleapis.com/v4/spreadsheets/"
        + quote(spreadsheet_id, safe="")
        + "/values/"
        + quote(range_a1, safe="!:$' ")
        + ":append"
    )
    response = httpx.post(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
        json={"values": values, "majorDimension": "ROWS"},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Google Sheets returned an invalid append response")
    return payload


@ToolRegistry.register("google_sheets_append_rows")
class GoogleSheetsAppendTool(BaseTool):
    """Append validated rows after explicit interactive confirmation."""

    tool_id = "google_sheets_append_rows"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="google_sheets_append_rows",
            description="Append rows to a Google spreadsheet. This writes data and always requires explicit user confirmation.",  # noqa: E501
            parameters={
                "type": "object",
                "properties": {
                    "spreadsheet_id": {
                        "type": "string",
                        "minLength": 10,
                        "maxLength": 200,
                    },  # noqa: E501
                    "range": {
                        "type": "string",
                        "description": "A1 range such as Sheet1!A1:Z1.",
                    },  # noqa: E501
                    "values": {
                        "type": "array",
                        "items": {
                            "type": "array",
                            "items": {"type": ["string", "number", "boolean", "null"]},
                        },
                        "maxItems": 50,
                    },  # noqa: E501
                },
                "required": ["spreadsheet_id", "range", "values"],
                "additionalProperties": False,
            },
            category="productivity",
            requires_confirmation=True,
            required_capabilities=["network:fetch"],
            timeout_seconds=30.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        spreadsheet_id = params.get("spreadsheet_id")
        range_a1 = params.get("range")
        values = params.get("values")
        if not isinstance(spreadsheet_id, str) or not _SPREADSHEET_ID.fullmatch(
            spreadsheet_id
        ):  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content="Invalid Google spreadsheet ID.",
                success=False,
            )  # noqa: E501
        if (
            not isinstance(range_a1, str)
            or len(range_a1) > 200
            or not _RANGE.fullmatch(range_a1)
        ):  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content="Use a valid bounded A1 range, such as Sheet1!A1:Z1.",
                success=False,
            )  # noqa: E501
        if not isinstance(values, list) or not 1 <= len(values) <= 50:
            return ToolResult(
                tool_name=self.tool_id, content="Provide 1–50 rows.", success=False
            )  # noqa: E501
        normalized: list[list[Any]] = []
        total_chars = 0
        for row in values:
            if not isinstance(row, list) or not 1 <= len(row) <= 20:
                return ToolResult(
                    tool_name=self.tool_id,
                    content="Each row must contain 1–20 cells.",
                    success=False,
                )  # noqa: E501
            cells = []
            for cell in row:
                if cell is not None and not isinstance(cell, (str, int, float, bool)):
                    return ToolResult(
                        tool_name=self.tool_id,
                        content="Cells must be text, numbers, booleans or null.",
                        success=False,
                    )  # noqa: E501
                if isinstance(cell, str) and len(cell) > 1000:
                    return ToolResult(
                        tool_name=self.tool_id,
                        content="A cell exceeds 1,000 characters.",
                        success=False,
                    )  # noqa: E501
                total_chars += len(str(cell)) if cell is not None else 0
                cells.append(cell)
            normalized.append(cells)
        if total_chars > 20_000:
            return ToolResult(
                tool_name=self.tool_id,
                content="Append payload exceeds 20 KB.",
                success=False,
            )  # noqa: E501
        try:
            credentials = resolve_google_credentials(_CREDENTIALS)
            result = call_with_refresh(
                _append_rows, credentials, spreadsheet_id, range_a1, normalized
            )  # noqa: E501
            updates = result.get("updates", {}) if isinstance(result, dict) else {}
            count = updates.get("updatedRows", 0) if isinstance(updates, dict) else 0
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Google Sheets accepted the append ({count} rows).",
                success=True,
            )  # noqa: E501
        except (httpx.HTTPError, RuntimeError, ValueError) as exc:
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Google Sheets append failed: {exc}",
                success=False,
            )  # noqa: E501
            return ToolResult(tool_name=self.tool_id, content=f"Google Sheets append failed: {exc}", success=False)  # noqa: E501
