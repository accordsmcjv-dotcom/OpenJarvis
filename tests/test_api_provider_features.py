import unittest
from unittest.mock import Mock, patch

import api_server


class GeminiTavilyFeatureTests(unittest.TestCase):
    def test_tavily_search_uses_bearer_auth_and_bounds_results(self):
        with patch.object(api_server, "load_tool_credentials", return_value={
            "web_search": {"TAVILY_API_KEY": "tavily-secret"}
        }), patch.object(api_server.httpx, "post") as post:
            response = Mock(status_code=200)
            response.json.return_value = {
                "answer": "A short answer",
                "results": [{"title": "Result", "url": "https://example.test", "content": "Details"}],
            }
            post.return_value = response
            result = api_server.tavily_web_search("latest policy", 3)
        self.assertEqual(result["answer"], "A short answer")
        self.assertEqual(result["results"][0]["title"], "Result")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer tavily-secret")
        self.assertEqual(post.call_args.kwargs["json"]["max_results"], 3)

    def test_tavily_search_rejects_missing_key_and_invalid_limit(self):
        with patch.object(api_server, "load_tool_credentials", return_value={}):
            with self.assertRaises(ValueError):
                api_server.tavily_web_search("query")
        with patch.object(api_server, "load_tool_credentials", return_value={
            "web_search": {"TAVILY_API_KEY": "secret"}
        }):
            with self.assertRaises(ValueError):
                api_server.tavily_web_search("query", 11)

    def test_gemini_email_summary_uses_gemini_direct(self):
        with patch.object(api_server, "get_gemini_api_key", return_value="gemini-secret"), \
             patch.object(api_server.httpx, "post") as post:
            response = Mock(status_code=200)
            response.json.return_value = {
                "choices": [{"message": {"content": "मुख्य मुद्दे आणि कृतींचा सारांश."}}]
            }
            post.return_value = response
            result = api_server.gemini_email_analysis("summarize", "Subject: Test\\nEmail body")
        self.assertIn("सारांश", result["summary"])
        self.assertIn("generativelanguage.googleapis.com", post.call_args.args[0])
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer gemini-secret")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "gemini-2.5-flash")

    def test_gemini_email_classification_requires_valid_json(self):
        with patch.object(api_server, "get_gemini_api_key", return_value="gemini-secret"), \
             patch.object(api_server.httpx, "post") as post:
            response = Mock(status_code=200)
            response.json.return_value = {
                "choices": [{"message": {"content": '{"category":"work","priority":"high","action_items":["Reply"],"labels":["urgent"]}'}}]
            }
            post.return_value = response
            result = api_server.gemini_email_analysis("classify", "Please reply today.")
        self.assertEqual(result["category"], "work")
        self.assertEqual(result["priority"], "high")
        self.assertEqual(result["action_items"], ["Reply"])

    def test_gemini_email_analysis_requires_key_and_valid_input(self):
        with patch.object(api_server, "get_gemini_api_key", return_value=""):
            with self.assertRaises(RuntimeError):
                api_server.gemini_email_analysis("summarize", "Email body")
        with self.assertRaises(ValueError):
            api_server.gemini_email_analysis("summarize", "")


if __name__ == "__main__":
    unittest.main()
