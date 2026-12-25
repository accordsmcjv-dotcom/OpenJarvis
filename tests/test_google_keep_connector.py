import unittest
from unittest.mock import patch
import httpx
import service_connectors


class _Response:
    status_code = 200
    def __init__(self, payload): self.payload = payload
    def json(self): return self.payload


class GoogleKeepConnectorTests(unittest.TestCase):
    def setUp(self):
        self.credentials = patch("service_connectors._credentials",
            return_value={"google_keep": {"access_token": "test-token"}})
        self.credentials.start()
        self.addCleanup(self.credentials.stop)

    @patch("httpx.get")
    def test_searches_across_pages_and_skips_trashed_notes(self, get):
        get.side_effect = [
            _Response({"notes": [
                {"name": "notes/old", "title": "Old", "trashed": True},
                {"name": "notes/1", "title": "House", "body": {"text": {"text": "floor plan"}}}
            ], "nextPageToken": "page-2"}),
            _Response({"notes": [
                {"name": "notes/2", "title": "Garden", "body": {"text": {"text": "brick elevation"}}}
            ]})
        ]
        result = service_connectors.list_google_keep_notes("unused", 20, "brick")
        self.assertTrue(result["success"])
        self.assertEqual([n["name"] for n in result["notes"]], ["notes/2"])
        self.assertEqual(result["pages_scanned"], 2)
        self.assertEqual(get.call_args_list[1].kwargs["params"]["pageToken"], "page-2")

    @patch("httpx.get")
    def test_bounds_pagination_to_ten_pages(self, get):
        get.side_effect = [_Response({"notes": [], "nextPageToken": "p" + str(i)})
                          for i in range(10)]
        result = service_connectors.list_google_keep_notes("unused", 100)
        self.assertTrue(result["success"])
        self.assertTrue(result["has_more"])
        self.assertEqual(result["pages_scanned"], 10)
        self.assertEqual(get.call_count, 10)

    @patch("httpx.get")
    def test_returns_and_accepts_continuation_token(self, get):
        get.side_effect = [
            _Response({"notes": [{"name": "notes/1", "title": "First"}],
                       "nextPageToken": "page-2"}),
            _Response({"notes": [{"name": "notes/2", "title": "Second"}]})
        ]
        first = service_connectors.list_google_keep_notes("unused", 1)
        self.assertEqual(first["next_page_token"], "page-2")
        self.assertTrue(first["has_more"])

        second = service_connectors.list_google_keep_notes(
            "unused", 1, page_token=first["next_page_token"])
        self.assertEqual([n["name"] for n in second["notes"]], ["notes/2"])
        self.assertIsNone(second["next_page_token"])
        self.assertEqual(get.call_args_list[1].kwargs["params"]["pageToken"], "page-2")

    @patch("httpx.get")
    def test_notes_http_route_forwards_pagination_and_query(self, get):
        from unittest.mock import Mock
        get.return_value = _Response({
            "notes": [{"name": "notes/2", "title": "Second"}]
        })
        handler = Mock()
        handler.path = "/v1/connectors/google_keep/notes?page_size=1&query=second&page_token=page-2"

        handled = service_connectors.handle_request(handler, "GET", "unused")

        self.assertTrue(handled)
        status, payload = handler.send_json.call_args.args
        self.assertEqual(status, 200)
        self.assertEqual(payload["notes"][0]["name"], "notes/2")
        self.assertEqual(get.call_args.kwargs["params"], {"pageSize": 1, "pageToken": "page-2"})

    @patch("httpx.get", side_effect=httpx.ConnectError("offline"))
    def test_network_error_is_normalized(self, get):
        result = service_connectors.list_google_keep_notes("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("httpx.get", return_value=_Response([]))
    def test_rejects_wrong_payload_shape(self, get):
        result = service_connectors.list_google_keep_notes("unused")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("httpx.get", return_value=_Response({"notes": "not-a-list"}))
    def test_rejects_non_list_notes(self, get):
        result = service_connectors.list_google_keep_notes("unused")
        self.assertFalse(result["success"])

    @patch("service_connectors._credentials", return_value={})
    def test_requires_authorized_account(self, credentials):
        with self.assertRaises(RuntimeError):
            service_connectors.list_google_keep_notes("unused")

    @patch("httpx.get")
    def test_validates_page_size_and_query(self, get):
        with self.assertRaises(ValueError):
            service_connectors.list_google_keep_notes("unused", 0)
        with self.assertRaises(ValueError):
            service_connectors.list_google_keep_notes("unused", 10, "x" * 201)
        get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
