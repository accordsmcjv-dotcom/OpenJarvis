"""Explicit, approval-gated Zapier Catch Hook tool."""

from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib.parse import urlsplit

import httpx

from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_HOOK_PATH = re.compile(r"^/hooks/catch/[0-9]+/[A-Za-z0-9_-]+/?$")


def _valid_zapier_hook(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https"
            and parsed.hostname == "hooks.zapier.com"
            and parsed.port in (None, 443)
            and not parsed.username
            and not parsed.password
            and not parsed.query
            and not parsed.fragment
            and bool(_HOOK_PATH.fullmatch(parsed.path))
        )
    except ValueError:
        return False


@ToolRegistry.register("trigger_zapier_webhook")
class ZapierWebhookTool(BaseTool):
    """Send only an explicitly requested event to a configured Zapier hook."""

    tool_id = "trigger_zapier_webhook"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="trigger_zapier_webhook",
            description=(
                "Trigger a user-configured Zapier Catch Hook with an explicit event "
                "name and JSON data. This action always requires user confirmation."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "event": {"type": "string", "minLength": 1, "maxLength": 100},
                    "data": {"type": "object"},
                },
                "required": ["event", "data"],
                "additionalProperties": False,
            },
            category="automation",
            requires_confirmation=True,
            required_capabilities=["network:fetch"],
            timeout_seconds=20.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        event = params.get("event")
        data = params.get("data")
        if not isinstance(event, str) or not event.strip() or len(event) > 100:
            return ToolResult(
                tool_name=self.tool_id,
                content="A valid event name is required.",
                success=False,
            )  # noqa: E501
        if not isinstance(data, dict) or len(data) > 50:
            return ToolResult(
                tool_name=self.tool_id,
                content="Webhook data must be a JSON object with at most 50 fields.",
                success=False,
            )  # noqa: E501
        try:
            encoded = json.dumps(
                {"event": event.strip(), "data": data}, ensure_ascii=False
            )  # noqa: E501
        except (TypeError, ValueError):
            return ToolResult(
                tool_name=self.tool_id,
                content="Webhook data must contain JSON-safe values.",
                success=False,
            )  # noqa: E501
        if len(encoded.encode("utf-8")) > 20_000:
            return ToolResult(
                tool_name=self.tool_id,
                content="Webhook payload exceeds 20 KB.",
                success=False,
            )  # noqa: E501
        url = os.getenv("SHIVAM_ZAPIER_WEBHOOK_URL", "").strip()
        if not _valid_zapier_hook(url):
            return ToolResult(
                tool_name=self.tool_id,
                content="Configure a valid HTTPS Zapier Catch Hook URL first.",
                success=False,
            )  # noqa: E501
        try:
            response = httpx.post(
                url, json={"event": event.strip(), "data": data}, timeout=20.0
            )  # noqa: E501
            if response.status_code >= 300:
                return ToolResult(
                    tool_name=self.tool_id,
                    content=f"Zapier rejected the event (HTTP {response.status_code}).",
                    success=False,
                )  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Zapier accepted event '{event.strip()}'.",
                success=True,
            )  # noqa: E501
        except httpx.HTTPError:
            return ToolResult(
                tool_name=self.tool_id,
                content="Could not reach the configured Zapier hook.",
                success=False,
            )  # noqa: E501
            return ToolResult(tool_name=self.tool_id, content="Could not reach the configured Zapier hook.", success=False)  # noqa: E501
