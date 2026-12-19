import unittest
from unittest.mock import patch
import service_connectors


class _Response:
    status_code = 200
    def __init__(self, payload):
        self.payload = payload
    def json(self):
        return self.payload


class MicrosoftTodoConnectorTests(unittest.TestCase):
    @patch("service_connectors._credentials", return_value={"microsoft_todo":{"access_token":"test-token"}})
    @patch("httpx.get")
    def test_lists_tasks_from_lists_and_filters_titles(self, get, credentials):
        get.side_effect = [
            _Response({"value":[{"id":"list-1","displayName":"Personal"}]}),
            _Response({"value":[
                {"id":"task-1","title":"Pay electricity bill","status":"notStarted",
                 "importance":"high","dueDateTime":{"dateTime":"2026-12-22T00:00:00Z"},
                 "body":{"content":"Before evening"}},
                {"id":"task-2","title":"Buy groceries","status":"completed","importance":"normal"}
            ]})
        ]
        result = service_connectors.list_microsoft_todo_tasks("unused", 20, "electricity")
        self.assertTrue(result["success"])
        self.assertEqual(len(result["tasks"]), 1)
        self.assertEqual(result["tasks"][0]["title"], "Pay electricity bill")
        self.assertEqual(result["tasks"][0]["list_name"], "Personal")
        self.assertEqual(result["tasks"][0]["importance"], "high")
        self.assertEqual(get.call_args_list[1].kwargs["headers"]["Authorization"], "Bearer test-token")

    @patch("service_connectors._credentials", return_value={})
    def test_requires_authorized_microsoft_account(self, credentials):
        with self.assertRaises(RuntimeError):
            service_connectors.list_microsoft_todo_tasks("unused")

    @patch("service_connectors._credentials", return_value={"microsoft_todo":{"access_token":"x"}})
    def test_validates_limit_and_query(self, credentials):
        with self.assertRaises(ValueError):
            service_connectors.list_microsoft_todo_tasks("unused", 0)
        with self.assertRaises(ValueError):
            service_connectors.list_microsoft_todo_tasks("unused", 10, "x" * 201)


if __name__ == "__main__":
    unittest.main()
