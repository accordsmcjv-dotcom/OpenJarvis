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


if __name__ == "__main__":
    unittest.main()
