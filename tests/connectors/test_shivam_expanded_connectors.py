from datetime import datetime

import pytest

from openjarvis.connectors.asana import AsanaConnector
from openjarvis.connectors.gitlab import GitLabConnector
from openjarvis.connectors.linear import LinearConnector


def test_asana_syncs_only_assigned_tasks(monkeypatch, tmp_path):
    connector = AsanaConnector(str(tmp_path / "asana.json"))
    connector.handle_callback("asana-token")
    calls = []

    def fake_get(token, path, params=None):
        calls.append(path)
        if path == "/users/me":
            return {"data": {"workspaces": [{"gid": "w1", "name": "Work"}]}}
        return {
            "data": [
                {
                    "gid": "t1",
                    "name": "Prepare release",
                    "completed": False,
                    "modified_at": "2026-12-27T10:00:00Z",
                    "permalink_url": "https://app.asana.com/t/t1",
                }
            ],
            "next_page": None,
        }

    monkeypatch.setattr("openjarvis.connectors.asana._get", fake_get)
    docs = list(connector.sync())
    assert connector.is_connected()
    assert calls == ["/users/me", "/tasks"]
    assert len(docs) == 1
    assert docs[0].source == "asana"
    assert docs[0].title == "Prepare release"


def test_gitlab_sync_reads_projects_issues_and_merge_requests(monkeypatch, tmp_path):
    connector = GitLabConnector(str(tmp_path / "gitlab.json"))
    connector.handle_callback("gitlab-token")

    def fake_get(token, path, params=None):
        if path == "/projects":
            return [
                {
                    "id": 12,
                    "name": "SHIVAM",
                    "last_activity_at": "2026-12-27T10:00:00Z",
                    "web_url": "https://gitlab.com/a/shivam",
                }
            ]
        if path.endswith("/issues"):
            return [
                {
                    "id": 20,
                    "title": "Fix sync",
                    "updated_at": "2026-12-27T11:00:00Z",
                    "web_url": "https://gitlab.com/a/shivam/issues/20",
                }
            ]
        if path.endswith("/merge_requests"):
            return [
                {
                    "id": 21,
                    "title": "Add tests",
                    "updated_at": "2026-12-27T12:00:00Z",
                    "web_url": "https://gitlab.com/a/shivam/merge_requests/21",
                }
            ]
        raise AssertionError(path)

    monkeypatch.setattr("openjarvis.connectors.gitlab._get", fake_get)
    docs = list(connector.sync())
    assert [doc.doc_type for doc in docs] == ["project", "issue", "merge_request"]
    assert connector.sync_status().items_synced == 3


def test_linear_sync_reads_assigned_issues(monkeypatch, tmp_path):
    connector = LinearConnector(str(tmp_path / "linear.json"))
    connector.handle_callback("linear-token")

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "data": {
                    "issues": {
                        "nodes": [
                            {
                                "id": "i1",
                                "identifier": "SHI-1",
                                "title": "Secure dispatcher",
                                "updatedAt": "2026-12-27T10:00:00Z",
                                "url": "https://linear.app/issue/SHI-1",
                                "state": {"name": "Todo"},
                                "team": {"name": "SHIVAM", "key": "SHI"},
                            }
                        ]
                    }
                }
            }

    monkeypatch.setattr(
        "openjarvis.connectors.linear.httpx.post",
        lambda *args, **kwargs: Response(),
    )
    docs = list(connector.sync())
    assert len(docs) == 1
    assert docs[0].metadata["identifier"] == "SHI-1"
    assert isinstance(docs[0].timestamp, datetime)


def test_asana_rejects_empty_personal_access_token(tmp_path):
    connector = AsanaConnector(str(tmp_path / "asana.json"))
    with pytest.raises(ValueError):
        connector.handle_callback("   ")
