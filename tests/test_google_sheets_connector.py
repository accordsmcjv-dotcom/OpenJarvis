import json
import tempfile
import unittest
from unittest.mock import Mock, patch

import google_sheets_connector as sheets


class StreamResponse:
    def __init__(self, payload, status=200):
        self.status_code = status
        self.body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_bytes(self):
        yield self.body


class GoogleSheetsConnectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.token_patch = patch("google_sheets_connector._token", return_value="test-token")
        self.token_patch.start()

    def tearDown(self):
        self.token_patch.stop()
        self.tmp.cleanup()

    @patch("google_sheets_connector.httpx.stream")
    def test_read_values_bounds_range_before_request(self, stream):
        stream.return_value = StreamResponse({"range": "Sheet1!A1:T100", "values": [["a", "b"]]})
        result = sheets.read_values(self.tmp.name, "abcdefghij123456", "Sheet1!A1:Z200")
        self.assertTrue(result["success"])
        self.assertEqual(result["values"], [["a", "b"]])
        self.assertIn("/Sheet1!A1:T100", stream.call_args.args[1])
        self.assertEqual(stream.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")
        self.assertFalse(stream.call_args.kwargs["follow_redirects"])
        self.assertFalse(stream.call_args.kwargs["trust_env"])

    @patch("google_sheets_connector.httpx.stream")
    def test_open_ended_range_is_bounded(self, stream):
        stream.return_value = StreamResponse({"values": []})
        result = sheets.read_values(self.tmp.name, "abcdefghij123456", "Sheet1!A:Z")
        self.assertTrue(result["success"])
        self.assertIn("/Sheet1!A1:T100", stream.call_args.args[1])

    @patch("google_sheets_connector.httpx.stream")
    def test_rejects_unsupported_named_range(self, stream):
        with self.assertRaises(ValueError):
            sheets.read_values(self.tmp.name, "abcdefghij123456", "MyNamedRange")
        stream.assert_not_called()

    @patch("google_sheets_connector.httpx.stream")
    def test_caps_response_bytes_while_streaming(self, stream):
        stream.return_value = StreamResponse(b"x" * (sheets.MAX_RESPONSE_BYTES + 1))
        result = sheets.read_values(self.tmp.name, "abcdefghij123456", "Sheet1!A1:B2")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 413)

    @patch("google_sheets_connector.httpx.stream")
    def test_handles_provider_errors_and_malformed_json(self, stream):
        stream.return_value = StreamResponse({}, status=403)
        result = sheets.read_values(self.tmp.name, "abcdefghij123456", "Sheet1!A1:B2")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        stream.return_value = StreamResponse(b"{bad json")
        result = sheets.read_values(self.tmp.name, "abcdefghij123456", "Sheet1!A1:B2")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    @patch("google_sheets_connector.httpx.post")
    def test_append_row_uses_user_entered_values(self, post):
        post.return_value = Mock(status_code=200, json=lambda: {"updates": {"updatedRange": "Sheet1!A3:B3"}})
        result = sheets.append_row(self.tmp.name, "abcdefghij123456", "Sheet1!A:B", ["Name", "100"])
        self.assertTrue(result["success"])
        self.assertEqual(post.call_args.kwargs["json"], {"values": [["Name", "100"]]})
        self.assertEqual(post.call_args.kwargs["params"]["valueInputOption"], "USER_ENTERED")

    def test_rejects_invalid_sheet_and_cells(self):
        with self.assertRaises(ValueError):
            sheets.read_values(self.tmp.name, "bad", "Sheet1!A1")
        with self.assertRaises(ValueError):
            sheets.append_row(self.tmp.name, "abcdefghij123456", "Sheet1!A:B", [])
        with self.assertRaises(ValueError):
            sheets.append_row(self.tmp.name, "abcdefghij123456", "Sheet1!A:B", ["x" * 5001])


if __name__ == "__main__":
    unittest.main()
