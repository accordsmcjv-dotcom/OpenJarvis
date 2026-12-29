"""Approval-gated Home Assistant media-player controls for private LAN devices."""

from __future__ import annotations

import ipaddress
import os
import re
from typing import Any
from urllib.parse import urlsplit

import httpx

from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_ENTITY = re.compile(r"^media_player\.[a-zA-Z0-9_]+$")
_SOURCE = re.compile(r"^[\w .-]{1,100}$")


def _private_home_assistant_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        address = ipaddress.ip_address(parsed.hostname or "")
        return (
            parsed.scheme in {"http", "https"}
            and address.is_private
            and not address.is_loopback
            and not address.is_link_local
            and not address.is_multicast
            and not address.is_reserved
            and parsed.port in (8123, 443, 8443)
            and not parsed.username
            and not parsed.password
            and parsed.path in {"", "/"}
            and not parsed.query
            and not parsed.fragment
        )
    except (ValueError, TypeError):
        return False


@ToolRegistry.register("control_home_assistant_tv")
class HomeAssistantTvTool(BaseTool):
    """Control a selected Home Assistant media player on a private LAN."""

    tool_id = "control_home_assistant_tv"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="control_home_assistant_tv",
            description=(
                "Control one configured Home Assistant media_player on the private LAN. "  # noqa: E501
                "Supported actions: turn_on, turn_off, set_volume, select_source. "
                "Every action requires explicit user confirmation."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["turn_on", "turn_off", "set_volume", "select_source"],
                    },  # noqa: E501
                    "entity_id": {
                        "type": "string",
                        "description": "Exact media_player entity ID.",
                    },  # noqa: E501
                    "volume": {"type": "number", "minimum": 0, "maximum": 1},
                    "source": {"type": "string", "maxLength": 100},
                },
                "required": ["action", "entity_id"],
                "additionalProperties": False,
            },
            category="device",
            requires_confirmation=True,
            required_capabilities=["network:fetch"],
            timeout_seconds=15.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        action = params.get("action")
        entity_id = params.get("entity_id")
        if action not in {"turn_on", "turn_off", "set_volume", "select_source"}:
            return ToolResult(
                tool_name=self.tool_id,
                content="Unsupported Home Assistant TV action.",
                success=False,
            )  # noqa: E501
        if not isinstance(entity_id, str) or not _ENTITY.fullmatch(entity_id):
            return ToolResult(
                tool_name=self.tool_id,
                content="A valid media_player entity ID is required.",
                success=False,
            )  # noqa: E501
        base_url = os.getenv("SHIVAM_HOME_ASSISTANT_URL", "").strip().rstrip("/")
        token = os.getenv("SHIVAM_HOME_ASSISTANT_TOKEN", "").strip()
        if not token or not _private_home_assistant_url(base_url):
            return ToolResult(
                tool_name=self.tool_id,
                content=(
                    "Configure a private-LAN Home Assistant URL and "
                    "long-lived access token."
                ),
                success=False,
            )  # noqa: E501
        service = action
        payload: dict[str, Any] = {"entity_id": entity_id}
        if action == "set_volume":
            volume = params.get("volume")
            if (
                isinstance(volume, bool)
                or not isinstance(volume, (int, float))
                or not 0 <= volume <= 1
            ):  # noqa: E501
                return ToolResult(
                    tool_name=self.tool_id,
                    content="Volume must be between 0 and 1.",
                    success=False,
                )  # noqa: E501
            service = "volume_set"
            payload["volume_level"] = float(volume)
        elif action == "select_source":
            source = params.get("source")
            if not isinstance(source, str) or not _SOURCE.fullmatch(source):
                return ToolResult(
                    tool_name=self.tool_id,
                    content="A valid media source is required.",
                    success=False,
                )  # noqa: E501
            service = "select_source"
            payload["source"] = source
        url = f"{base_url}/api/services/media_player/{service}"
        try:
            response = httpx.post(
                url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },  # noqa: E501
                json=payload,
                timeout=15.0,
            )
            if response.status_code >= 300:
                return ToolResult(
                    tool_name=self.tool_id,
                    content=(
                        "Home Assistant rejected the TV action "
                        f"(HTTP {response.status_code})."
                    ),
                    success=False,
                )  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Home Assistant accepted {action} for {entity_id}.",
                success=True,
            )  # noqa: E501
        except httpx.HTTPError:
            return ToolResult(
                tool_name=self.tool_id,
                content="Could not reach the configured Home Assistant device.",
                success=False,
            )  # noqa: E501
