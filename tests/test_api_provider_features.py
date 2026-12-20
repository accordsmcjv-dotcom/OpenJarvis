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

    def test_gemini_stream_normalizes_model_and_uses_google_endpoint(self):
        response = Mock(status_code=200, extensions={})
        response.close = Mock()
        client = Mock()
        client.send.return_value = response
        payload = {"model": "gemini-direct/gemini-2.5-flash", "messages": [], "stream": True}
        with api_server.gemini_stream(client, {"Authorization": "Bearer key"}, payload) as upstream:
            self.assertIs(upstream, response)
        request = client.build_request.return_value
        self.assertIn("generativelanguage.googleapis.com", request.url)
        self.assertEqual(request.content and __import__("json").loads(request.content)["model"], "gemini-2.5-flash")
        response.close.assert_called_once()

    def test_openrouter_and_groq_are_absent_from_runtime_and_settings(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        paths = (
            "api_server.py",
            "frontend/android/app/src/main/python/api_server.py",
            "jarvis.py",
            "frontend/android/app/src/main/python/jarvis.py",
            "frontend/android/app/src/main/python/jarvis_source.txt",
            "frontend/src/pages/SettingsPage.tsx",
        )
        for relative in paths:
            source = (root / relative).read_text(encoding="utf-8").lower()
            self.assertNotIn("openrouter", source, relative)
            self.assertNotIn("groq_api_key", source, relative)

    def test_gemini_email_analysis_requires_key_and_valid_input(self):
        with patch.object(api_server, "get_gemini_api_key", return_value=""):
            with self.assertRaises(RuntimeError):
                api_server.gemini_email_analysis("summarize", "Email body")
        with self.assertRaises(ValueError):
            api_server.gemini_email_analysis("summarize", "")


if __name__ == "__main__":
    unittest.main()
