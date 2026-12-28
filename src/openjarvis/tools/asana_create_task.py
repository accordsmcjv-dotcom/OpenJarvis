"""Approval-gated Asana task creation."""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx

from openjarvis.connectors.oauth import load_tokens
from openjarvis.core.config import DEFAULT_CONFIG_DIR
from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_CREDENTIALS = str(DEFAULT_CONFIG_DIR / "connectors" / "asana.json")


@ToolRegistry.register("asana_create_task")
class AsanaCreateTaskTool(BaseTool):
    """Create a task only after the ToolExecutor approval gate accepts it."""

    tool_id = "asana_create_task"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="asana_create_task",
            description=(
                "Create an Asana task in a selected workspace. "
                "Always requires explicit user confirmation."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": 256},
                    "workspace": {"type": "string", "minLength": 1, "maxLength": 100},
                    "notes": {"type": "string", "maxLength": 10000},
                    "due_on": {
                        "type": "string",
                        "description": "Optional YYYY-MM-DD date.",
                    },
                },
                "required": ["name", "workspace"],
                "additionalProperties": False,
            },
            category="project_management",
            requires_confirmation=True,
            required_capabilities=["network:fetch"],
            timeout_seconds=20.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        name = params.get("name")
        workspace = params.get("workspace")
        notes = params.get("notes", "")
        due_on = params.get("due_on")
        if not isinstance(name, str) or not name.strip() or len(name) > 256:
            return ToolResult(
                tool_name=self.tool_id,
                content="A valid task name is required.",
                success=False,
            )
        if (
            not isinstance(workspace, str)
            or not workspace.strip()
            or len(workspace) > 100
        ):
            return ToolResult(
                tool_name=self.tool_id,
                content="A valid Asana workspace ID is required.",
                success=False,
            )
        if not isinstance(notes, str) or len(notes) > 10000:
            return ToolResult(
                tool_name=self.tool_id,
                content="Task notes must be at most 10,000 characters.",
                success=False,
            )
        if due_on is not None:
            try:
                date.fromisoformat(due_on)
            except (TypeError, ValueError):
                return ToolResult(
                    tool_name=self.tool_id,
                    content="Due date must use YYYY-MM-DD.",
                    success=False,
                )
        tokens = load_tokens(_CREDENTIALS) or {}
        token = tokens.get("access_token") or tokens.get("token", "")
        if not isinstance(token, str) or not token:
            return ToolResult(
                tool_name=self.tool_id,
                content="Connect Asana with a personal access token first.",
                success=False,
            )
        data = {"name": name.strip(), "workspace": workspace.strip(), "notes": notes}
        if due_on:
            data["due_on"] = due_on
        try:
            response = httpx.post(
                "https://app.asana.com/api/1.0/tasks",
                headers={"Authorization": f"Bearer {token}"},
                json={"data": data},
                timeout=20.0,
            )
            response.raise_for_status()
            payload = response.json()
            task = payload.get("data", {}) if isinstance(payload, dict) else {}
            gid = task.get("gid", "")
            url = task.get("permalink_url", "")
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Created Asana task {gid}. {url}".strip(),
                success=True,
            )
        except (httpx.HTTPError, ValueError) as exc:
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Asana task creation failed: {exc}",
                success=False,
            )
