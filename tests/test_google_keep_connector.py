import unittest
from unittest.mock import patch
import service_connectors


class _Response:
    status_code = 200
    def __init__(self, payload): self.payload = payload
    def json(self): return self.payload


class GoogleKeepConnectorTests(unittest.TestCase):
    @patch("service_connectors._credentials", return_value={"google_keep":{"access_token":"test-token"}})
    @patch("httpx.get")
    def test_lists_and_searches_notes(self, get, credentials):
        get.return_value = _Response({"notes":[
            {"name":"notes/1","title":"House plan","body":{"text":{"text":"brick elevation"}},"createTime":"2026-12-01T00:00:00Z"},
            {"name":"notes/2","title":"Shopping","body":{"text":{"text":"milk"}}}
        ]})
        result = service_connectors.list_google_keep_notes("unused", 20, "brick")
        self.assertTrue(result["success"])
        self.assertEqual([n["title"] for n in result["notes"]], ["House plan"])
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")

    @patch("service_connectors._credentials", return_value={})
    def test_requires_authorized_account(self, credentials):
        with self.assertRaises(RuntimeError):
            service_connectors.list_google_keep_notes("unused")

    @patch("service_connectors._credentials", return_value={"google_keep":{"access_token":"x"}})
    def test_validates_page_size_and_query(self, credentials):
        with self.assertRaises(ValueError):
            service_connectors.list_google_keep_notes("unused", 0)
        with self.assertRaises(ValueError):
            service_connectors.list_google_keep_notes("unused", 10, "x" * 201)


if __name__ == "__main__":
    unittest.main()
