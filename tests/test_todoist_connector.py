import unittest
from unittest.mock import patch
import service_connectors

class _Response:
    status_code = 200
    def json(self):
        return [
            {"id":"t1","content":"Pay electricity bill","description":"Before evening","priority":4,
             "due":{"date":"2026-12-21"},"is_completed":False,"url":"https://todoist.com/showTask?id=t1"},
            {"id":"t2","content":"Buy groceries","priority":1,"is_completed":False},
        ]

class TodoistConnectorTests(unittest.TestCase):
    @patch("service_connectors._credentials", return_value={"todoist":{"api_token":"secret-token"}})
    @patch("httpx.get", return_value=_Response())
    def test_lists_and_filters_tasks(self, get, credentials):
        result = service_connectors.list_todoist_tasks("unused", 50, "electricity")
        self.assertTrue(result["success"])
        self.assertEqual(len(result["tasks"]), 1)
        self.assertEqual(result["tasks"][0]["title"], "Pay electricity bill")
        self.assertEqual(result["tasks"][0]["priority"], 4)
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer secret-token")

    @patch("service_connectors._credentials", return_value={})
    def test_requires_token(self, credentials):
        with self.assertRaises(RuntimeError):
            service_connectors.list_todoist_tasks("unused")

    @patch("service_connectors._credentials", return_value={"todoist":{"api_token":"x"}})
    def test_rejects_invalid_limits_and_query(self, credentials):
        with self.assertRaises(ValueError): service_connectors.list_todoist_tasks("unused", 0)
        with self.assertRaises(ValueError): service_connectors.list_todoist_tasks("unused", 10, "x" * 201)

if __name__ == "__main__":
    unittest.main()
