"""Bounded GitHub project read actions and approval-gated issue creation."""

from __future__ import annotations

import os
import re
from typing import Any, Dict

import httpx

from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec

_API = "https://api.github.com"
_REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")


def _github_request(
    method: str,
    path: str,
    *,
    params: Dict[str, Any] | None = None,
    payload: Dict[str, Any] | None = None,
) -> Any:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Configure GITHUB_TOKEN before using GitHub project tools.")
    if not path.startswith("/") or path.startswith("//") or ".." in path.split("/"):
        raise ValueError("Invalid GitHub API path.")
    response = httpx.request(
        method,
        _API + path,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",  # noqa: E501
            "X-GitHub-Api-Version": "2022-11-28",
        },
        params=params,
        json=payload,
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()


def _repo_path(value: Any) -> str:
    if not isinstance(value, str) or not _REPO.fullmatch(value):
        raise ValueError("Repository must use owner/name format.")
    if value.startswith(".") or "/." in value:
        raise ValueError("Invalid repository name.")
    return value


@ToolRegistry.register("github_project_read")
class GitHubProjectReadTool(BaseTool):
    """Read repositories, issues, pull requests, and workflow runs."""

    tool_id = "github_project_read"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="github_project_read",
            description="Read authorized GitHub repositories, open issues, pull requests, or workflow runs.",  # noqa: E501
            parameters={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "repositories",
                            "issues",
                            "pull_requests",
                            "workflow_runs",
                        ],
                    },  # noqa: E501
                    "repository": {
                        "type": "string",
                        "description": "owner/name, required except for repositories.",
                    },  # noqa: E501
                },
                "required": ["action"],
                "additionalProperties": False,
            },
            category="project_management",
            required_capabilities=["network:fetch"],
            timeout_seconds=25.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        action = params.get("action")
        try:
            if action == "repositories":
                data = _github_request(
                    "GET", "/user/repos", params={"per_page": 50, "sort": "updated"}
                )  # noqa: E501
            else:
                repo = _repo_path(params.get("repository"))
                if action == "issues":
                    data = _github_request(
                        "GET",
                        f"/repos/{repo}/issues",
                        params={"state": "open", "per_page": 50},
                    )  # noqa: E501
                    data = [
                        item
                        for item in data
                        if isinstance(item, dict) and "pull_request" not in item
                    ]  # noqa: E501
                elif action == "pull_requests":
                    data = _github_request(
                        "GET",
                        f"/repos/{repo}/pulls",
                        params={"state": "open", "per_page": 50},
                    )  # noqa: E501
                elif action == "workflow_runs":
                    data = _github_request(
                        "GET", f"/repos/{repo}/actions/runs", params={"per_page": 20}
                    )  # noqa: E501
                    data = (
                        data.get("workflow_runs", []) if isinstance(data, dict) else []
                    )  # noqa: E501
                else:
                    return ToolResult(
                        tool_name=self.tool_id,
                        content="Unsupported GitHub read action.",
                        success=False,
                    )  # noqa: E501
            if not isinstance(data, list):
                return ToolResult(
                    tool_name=self.tool_id,
                    content="GitHub returned an unexpected response.",
                    success=False,
                )  # noqa: E501
            return ToolResult(
                tool_name=self.tool_id,
                content=str(data[:50]),
                success=True,  # noqa: E501
                metadata={"count": min(len(data), 50), "action": action},
            )
        except (httpx.HTTPError, RuntimeError, ValueError) as exc:
            return ToolResult(tool_name=self.tool_id, content=str(exc), success=False)


@ToolRegistry.register("github_create_issue")
class GitHubCreateIssueTool(BaseTool):
    """Create an issue only after the interactive ToolExecutor confirmation gate approves it."""  # noqa: E501

    tool_id = "github_create_issue"
    is_local = False

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="github_create_issue",
            description="Create a GitHub issue in an authorized repository. Requires explicit user confirmation.",  # noqa: E501
            parameters={
                "type": "object",
                "properties": {
                    "repository": {"type": "string"},
                    "title": {"type": "string", "minLength": 1, "maxLength": 256},
                    "body": {"type": "string", "maxLength": 10000},
                    "labels": {
                        "type": "array",
                        "items": {"type": "string", "maxLength": 50},
                        "maxItems": 10,
                    },  # noqa: E501
                },
                "required": ["repository", "title"],
                "additionalProperties": False,
            },
            category="project_management",
            requires_confirmation=True,
            required_capabilities=["network:fetch"],
            timeout_seconds=20.0,
        )

    def execute(self, **params: Any) -> ToolResult:
        try:
            repo = _repo_path(params.get("repository"))
            title = params.get("title")
            body = params.get("body", "")
            labels = params.get("labels", [])
            if not isinstance(title, str) or not title.strip() or len(title) > 256:
                raise ValueError("Issue title must be 1–256 characters.")
            if not isinstance(body, str) or len(body) > 10000:
                raise ValueError("Issue body must be at most 10,000 characters.")
            if (
                not isinstance(labels, list)
                or len(labels) > 10
                or any(
                    not isinstance(label, str) or not label.strip() or len(label) > 50
                    for label in labels  # noqa: E501
                )
            ):
                raise ValueError("At most 10 valid labels may be supplied.")
            result = _github_request(
                "POST",
                f"/repos/{repo}/issues",
                payload={"title": title.strip(), "body": body, "labels": labels},
            )  # noqa: E501
            if not isinstance(result, dict) or not isinstance(
                result.get("html_url"), str
            ):  # noqa: E501
                raise ValueError("GitHub returned an invalid issue response.")
            return ToolResult(
                tool_name=self.tool_id,
                content=f"Created issue: {result['html_url']}",
                success=True,
            )  # noqa: E501
        except (httpx.HTTPError, RuntimeError, ValueError) as exc:
            return ToolResult(tool_name=self.tool_id, content=str(exc), success=False)
