"""Tests for GitHub project tools and approval metadata."""

from unittest.mock import Mock, patch

from openjarvis.tools.github_projects import (
    GitHubCreateIssueTool,
    GitHubProjectReadTool,
    _repo_path,
)


def test_github_read_tool_bounds_actions_and_repo_validation():
    tool = GitHubProjectReadTool()
    assert tool.spec.requires_confirmation is False
    assert _repo_path("owner/repo") == "owner/repo"
    try:
        _repo_path("owner/../repo")
    except ValueError:
        pass
    else:
        raise AssertionError("unsafe repository path was accepted")


def test_github_issue_creation_requires_confirmation_and_validates(monkeypatch):
    tool = GitHubCreateIssueTool()
    assert tool.spec.requires_confirmation is True
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    response = Mock(status_code=201)
    response.json.return_value = {"html_url": "https://github.com/owner/repo/issues/3"}
    with patch(
        "openjarvis.tools.github_projects.httpx.request", return_value=response
    ) as request:  # noqa: E501
        result = tool.execute(repository="owner/repo", title="Review connector")
    assert result.success
    assert request.call_args.args[0] == "POST"
    assert request.call_args.kwargs["json"]["title"] == "Review connector"
    assert not tool.execute(repository="owner/repo", title="").success
