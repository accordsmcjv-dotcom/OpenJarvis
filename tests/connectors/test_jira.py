from datetime import datetime

from openjarvis.connectors.jira import JiraConnector


class Response:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_jira_connect_validates_cloud_site_and_syncs_assigned_issues(
    monkeypatch, tmp_path
):
    connector = JiraConnector(str(tmp_path / "jira.json"))
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        if url.endswith("/myself"):
            return Response({"accountId": "acct-1"})
        return Response(
            {
                "issues": [
                    {
                        "id": "100",
                        "key": "SHI-10",
                        "fields": {
                            "summary": "Review permissions",
                            "updated": "2026-12-27T10:00:00Z",
                            "status": {"name": "In Progress"},
                            "issuetype": {"name": "Task"},
                            "project": {"name": "SHIVAM"},
                        },
                    }
                ]
            }
        )

    monkeypatch.setattr("openjarvis.connectors.jira.httpx.get", fake_get)
    connector.connect_with_credentials(
        "user@example.com", "api-token", base_url="company.atlassian.net"
    )
    assert connector.is_connected()
    docs = list(connector.sync())
    assert len(docs) == 1
    assert docs[0].title == "Review permissions"
    assert docs[0].metadata["issue_key"] == "SHI-10"
    assert isinstance(docs[0].timestamp, datetime)
    assert calls[0] == "https://company.atlassian.net/rest/api/3/myself"


def test_jira_rejects_non_atlassian_or_plain_http_sites(tmp_path):
    connector = JiraConnector(str(tmp_path / "jira.json"))
    for value in (
        "http://company.atlassian.net",
        "https://example.com",
        "https://user:pass@company.atlassian.net",
    ):
        try:
            connector.connect_with_credentials(
                "user@example.com", "token", base_url=value
            )
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted unsafe Jira URL: {value}")
