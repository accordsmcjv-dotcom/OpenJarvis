import tempfile
import unittest
from unittest.mock import Mock, patch

import google_sheets_connector as sheets


class GoogleSheetsConnectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.token_patch = patch("google_sheets_connector._token", return_value="test-token")
        self.token_patch.start()

    def tearDown(self):
        self.token_patch.stop()
        self.tmp.cleanup()

    @patch("google_sheets_connector.httpx.get")
    def test_read_values_is_bounded(self, get):
        get.return_value = Mock(status_code=200, json=lambda: {"range": "Sheet1!A1:B2", "values": [["a", "b"]]})
        result = sheets.read_values(self.tmp.name, "abcdefghij123456", "Sheet1!A1:B2")
        self.assertTrue(result["success"])
        self.assertEqual(result["values"], [["a", "b"]])
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")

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
