import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

import github_connector as gh
import service_connectors as sc


class GitHubConnectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        sc._write(self.tmp.name, {"service_connectors": {"github": {"access_token": "github-test-token"}}})

    def tearDown(self):
        self.tmp.cleanup()

    @patch("github_connector.httpx.request")
    def test_lists_authorized_repositories_with_bounded_fields(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [{
            "full_name": "owner/project", "description": "Demo", "private": False,
            "default_branch": "main", "updated_at": "2026-12-19T00:00:00Z",
            "html_url": "https://github.com/owner/project",
        }])
        result = gh.list_repositories(self.tmp.name, 10)
        self.assertTrue(result["success"])
        self.assertEqual(result["repositories"][0]["full_name"], "owner/project")
        self.assertEqual(request.call_args.args[0], "GET")
        self.assertEqual(request.call_args.args[1], "https://api.github.com/user/repos")
        self.assertEqual(request.call_args.kwargs["headers"]["Authorization"], "Bearer github-test-token")
        self.assertEqual(request.call_args.kwargs["params"]["per_page"], 10)

    @patch("github_connector.httpx.request")
    def test_lists_issues_and_filters_pull_request_items(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [
            {"number": 4, "title": "Bug", "state": "open", "body": "Details",
             "html_url": "https://github.com/o/r/issues/4", "labels": [{"name": "bug"}]},
            {"number": 5, "title": "PR", "state": "open", "pull_request": {"url": "api"}},
        ])
        result = gh.list_issues(self.tmp.name, "owner/project", "open", 20)
        self.assertTrue(result["success"])
        self.assertEqual([item["number"] for item in result["issues"]], [4])
        self.assertIn("/repos/owner/project/issues", request.call_args.args[1])

    @patch("github_connector.httpx.request")
    def test_lists_pull_requests_and_workflow_runs(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [{
            "number": 8, "title": "Fix", "state": "open", "draft": True,
            "head": {"ref": "feature/fix"}, "base": {"ref": "main"},
            "html_url": "https://github.com/o/r/pull/8",
        }])
        pulls = gh.list_pull_requests(self.tmp.name, "owner/project")
        self.assertTrue(pulls["success"])
        self.assertTrue(pulls["pull_requests"][0]["draft"])
        request.return_value = Mock(status_code=200, json=lambda: {"workflow_runs": [{
            "id": 10, "name": "CI", "event": "pull_request", "status": "completed",
            "conclusion": "success", "run_number": 12, "head_branch": "main",
            "html_url": "https://github.com/o/r/actions/runs/10",
        }]})
        runs = gh.list_workflow_runs(self.tmp.name, "owner/project")
        self.assertTrue(runs["success"])
        self.assertEqual(runs["workflow_runs"][0]["conclusion"], "success")

    @patch("github_connector.httpx.request")
    def test_creates_issue_only_with_validated_explicit_payload(self, request):
        request.return_value = Mock(status_code=201, json=lambda: {
            "number": 9, "title": "Test issue", "state": "open",
            "html_url": "https://github.com/owner/project/issues/9",
        })
        result = gh.create_issue(self.tmp.name, {
            "repository": "owner/project", "title": "Test issue", "body": "Details",
        })
        self.assertTrue(result["success"])
        self.assertEqual(result["issue"]["number"], 9)
        self.assertEqual(request.call_args.args[0], "POST")
        self.assertEqual(request.call_args.kwargs["json"]["title"], "Test issue")

    def test_rejects_invalid_repository_state_and_issue_payload(self):
        with self.assertRaises(ValueError):
            gh.list_issues(self.tmp.name, "https://example.com/owner/project")
        with self.assertRaises(ValueError):
            gh.list_pull_requests(self.tmp.name, "owner/project", "unknown")
        with self.assertRaises(ValueError):
            gh.create_issue(self.tmp.name, {"repository": "owner/project", "title": ""})
        with self.assertRaises(ValueError):
            gh.create_issue(self.tmp.name, {"repository": "owner/project", "title": "x" * 201})

    def test_requires_authorized_github_account(self):
        sc._write(self.tmp.name, {"service_connectors": {}})
        with self.assertRaises(RuntimeError):
            gh.list_repositories(self.tmp.name)


    def test_rejects_dot_segments_and_malformed_provider_shapes(self):
        for repository in ("../repo", "owner/..", "./repo", "owner/."):
            with self.assertRaises(ValueError):
                gh.list_issues(self.tmp.name, repository)
        with patch("github_connector.httpx.request", return_value=Mock(status_code=200, json=lambda: {"unexpected": []})):
            result = gh.list_repositories(self.tmp.name)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("github_connector.httpx.request")
    def test_skips_malformed_nested_issue_and_pull_request_fields(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [
            None,
            {"number": 1, "title": "Issue", "labels": "invalid"},
        ])
        issues = gh.list_issues(self.tmp.name, "owner/project")
        self.assertTrue(issues["success"])
        self.assertEqual(issues["issues"][0]["labels"], [])
        request.return_value = Mock(status_code=200, json=lambda: [
            {"number": 2, "title": "PR", "head": "bad-shape", "base": None},
        ])
        pulls = gh.list_pull_requests(self.tmp.name, "owner/project")
        self.assertTrue(pulls["success"])
        self.assertEqual(pulls["pull_requests"][0]["head"], "")


if __name__ == "__main__":
    unittest.main()
