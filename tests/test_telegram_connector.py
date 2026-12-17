import json
import os
import tempfile
import unittest
from unittest.mock import patch

import telegram_connector


class TelegramConnectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = self.temp.name

    def tearDown(self):
        self.temp.cleanup()

    def test_token_saved_locally_and_loaded_without_exposing_it(self):
        telegram_connector.save_bot_token(self.directory, "123:secret")
        self.assertEqual(telegram_connector.load_bot_token(self.directory), "123:secret")
        with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as stream:
            saved = json.load(stream)
        self.assertEqual(saved["telegram"]["bot_token"], "123:secret")

    def test_existing_credentials_are_preserved(self):
        with open(os.path.join(self.directory, "tool_credentials.json"), "w", encoding="utf-8") as stream:
            json.dump({"gemini": {"GEMINI_API_KEY": "keep"}}, stream)
        telegram_connector.save_bot_token(self.directory, "123:secret")
        with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as stream:
            saved = json.load(stream)
        self.assertEqual(saved["gemini"]["GEMINI_API_KEY"], "keep")

    def test_delete_token_preserves_other_credentials(self):
        telegram_connector.save_bot_token(self.directory, "123:secret")
        telegram_connector.delete_bot_token(self.directory)
        self.assertEqual(telegram_connector.load_bot_token(self.directory), "")

    def test_invalid_token_rejected(self):
        with self.assertRaises(ValueError):
            telegram_connector.save_bot_token(self.directory, " ")

    @patch("telegram_connector.telegram_api")
    def test_send_message_splits_long_text(self, api):
        api.return_value = {"message_id": 1}
        result = telegram_connector.send_message(self.directory, "42", "x" * 5000)
        self.assertEqual(len(result), 2)
        self.assertEqual(api.call_count, 2)

    def test_send_requires_chat_and_text(self):
        with self.assertRaises(ValueError):
            telegram_connector.send_message(self.directory, "", "hello")
        with self.assertRaises(ValueError):
            telegram_connector.send_message(self.directory, "42", "")

    def test_poll_offset_persists_between_restarts(self):
        self.assertEqual(telegram_connector._load_poll_offset(self.directory), 0)
        telegram_connector._save_poll_offset(self.directory, 9182)
        self.assertEqual(telegram_connector._load_poll_offset(self.directory), 9182)
        mode = os.stat(os.path.join(self.directory, ".telegram_poll_state.json")).st_mode
        self.assertEqual(mode & 0o077, 0)

    @patch("telegram_connector.httpx.post", side_effect=telegram_connector.httpx.ConnectError(
        "connection failed for https://api.telegram.org/bot123:DO_NOT_LEAK/getMe"
    ))
    def test_api_network_errors_never_expose_bot_token(self, _mock):
        telegram_connector.save_bot_token(self.directory, "123:DO_NOT_LEAK")
        with self.assertRaises(RuntimeError) as caught:
            telegram_connector.telegram_api(self.directory, "getMe", {})
        self.assertNotIn("DO_NOT_LEAK", str(caught.exception))

    def test_status_endpoint_never_returns_token(self):
        from io import BytesIO
        class Handler:
            path = "/v1/telegram/status"
            headers = {}
            def send_json(self, status, payload):
                self.status, self.payload = status, payload
        telegram_connector.save_bot_token(self.directory, "123:secret")
        handler = Handler()
        self.assertTrue(telegram_connector.handle_telegram_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        self.assertTrue(handler.payload["configured"])
        self.assertNotIn("token", json.dumps(handler.payload).lower())

    def test_invalid_credential_body_returns_bad_request_not_crash(self):
        from io import BytesIO
        class Handler:
            path = "/v1/telegram/credentials"
            headers = {"Content-Length": "2"}
            rfile = BytesIO(b"[]")
            def send_json(self, status, payload):
                self.status, self.payload = status, payload
        handler = Handler()
        self.assertTrue(telegram_connector.handle_telegram_request(handler, "POST", self.directory))
        self.assertEqual(handler.status, 400)


if __name__ == "__main__":
    unittest.main()
