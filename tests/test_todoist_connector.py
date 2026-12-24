import unittest
from unittest.mock import patch
import httpx
import service_connectors


class _Response:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


class TodoistConnectorTests(unittest.TestCase):
    def setUp(self):
        self.credentials = patch(
            "service_connectors._credentials",
            return_value={"todoist": {"api_token": "secret-token"}},
        )
        self.credentials.start()
        self.addCleanup(self.credentials.stop)

    @patch("httpx.get", return_value=_Response({
        "results": [
            {"id": "t1", "content": "Pay electricity bill", "description": "Before evening",
             "priority": 4, "due": {"date": "2026-12-21"}, "is_completed": False,
             "url": "https://app.todoist.com/app/task/t1"},
            {"id": "t2", "content": "Buy groceries", "priority": 1},
        ],
        "next_cursor": None,
    }))
    def test_lists_and_filters_tasks_and_sanitizes_urls(self, get):
        result = service_connectors.list_todoist_tasks("unused", 50, "electricity")
        self.assertTrue(result["success"])
        self.assertEqual(len(result["tasks"]), 1)
        self.assertEqual(result["tasks"][0]["title"], "Pay electricity bill")
        self.assertEqual(result["tasks"][0]["priority"], 4)
        self.assertEqual(result["tasks"][0]["url"], "https://app.todoist.com/app/task/t1")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer secret-token")

    @patch("httpx.get", return_value=_Response([
        {"id": "t1", "content": "Unsafe link", "url": "https://evil.example/steal"}
    ]))
    def test_rejects_unsafe_task_urls(self, _get):
        result = service_connectors.list_todoist_tasks("unused")
        self.assertEqual(result["tasks"][0]["url"], "")

    @patch("httpx.get", side_effect=[
        _Response({"results": [{"id": "t1", "content": "Other task"}], "next_cursor": "cursor-2"}),
        _Response({"results": [{"id": "t2", "content": "Find this task"}], "next_cursor": None}),
    ])
    def test_search_continues_to_next_page(self, get):
        result = service_connectors.list_todoist_tasks("unused", 10, "find")
        self.assertEqual([task["id"] for task in result["tasks"]], ["t2"])
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args_list[1].kwargs["params"]["cursor"], "cursor-2")

    @patch("service_connectors._credentials", return_value={})
    def test_requires_token(self, _credentials):
        with self.assertRaises(RuntimeError):
            service_connectors.list_todoist_tasks("unused")

    def test_rejects_invalid_limits_and_query(self):
        with self.assertRaises(ValueError):
            service_connectors.list_todoist_tasks("unused", 0)
        with self.assertRaises(ValueError):
            service_connectors.list_todoist_tasks("unused", 10, "x" * 201)

    @patch("httpx.get", side_effect=httpx.ConnectError("offline"))
    def test_handles_network_errors(self, _get):
        result = service_connectors.list_todoist_tasks("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("httpx.get", return_value=_Response(ValueError("bad json")))
    def test_handles_malformed_json(self, _get):
        result = service_connectors.list_todoist_tasks("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("httpx.get", return_value=_Response({"unexpected": "shape"}))
    def test_rejects_unexpected_payload_shape(self, _get):
        result = service_connectors.list_todoist_tasks("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("httpx.get", return_value=_Response({"results": [], "next_cursor": "next"}))
    def test_reports_more_pages_when_scan_is_bounded(self, get):
        result = service_connectors.list_todoist_tasks("unused", 1)
        self.assertTrue(result["success"])
        self.assertTrue(result["has_more"])
        self.assertEqual(result["pages_scanned"], 1)
        self.assertEqual(get.call_count, 1)


if __name__ == "__main__":
    unittest.main()
