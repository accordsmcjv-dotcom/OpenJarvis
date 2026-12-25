import json
import os
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit
from io import BytesIO
from unittest.mock import patch, Mock

import service_connectors as sc


class Handler:
    def __init__(self, path, method="GET", body=b""):
        self.path, self.headers, self.rfile = path, {"Content-Length": str(len(body))}, BytesIO(body)
        self.status, self.payload = None, None
    def send_json(self, status, payload):
        self.status, self.payload = status, payload


class ServiceConnectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = self.tmp.name
    def tearDown(self):
        self.tmp.cleanup()

    def test_zapier_credentials_accept_only_https_catch_hook_url(self):
        valid = "https://hooks.zapier.com/hooks/catch/123456/abcdef/"
        sc.save_credentials(self.directory, "zapier", {"webhook_url": valid})
        self.assertTrue(sc.status(self.directory, "zapier")["connected"])
        for url in ("http://hooks.zapier.com/hooks/catch/123/a/", "https://example.com/hooks/catch/123/a/",
                    "https://hooks.zapier.com.evil.test/hooks/catch/123/a/", "https://hooks.zapier.com/hooks/catch/123/a/?x=1", "https://hooks.zapier.com:8443/hooks/catch/123/a/", "https://hooks.zapier.com:bad/hooks/catch/123/a/"):
            with self.assertRaises(ValueError):
                sc.save_credentials(self.directory, "zapier", {"webhook_url": url})

    def test_zapier_webhook_sends_only_explicit_event_and_data(self):
        url = "https://hooks.zapier.com/hooks/catch/123456/abcdef/"
        sc.save_credentials(self.directory, "zapier", {"webhook_url": url})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            result = sc.trigger_zapier_webhook(self.directory, {"event":"task.completed","data":{"title":"Paint house"}})
        self.assertTrue(result["success"])
        self.assertEqual(post.call_args.args[0], url)
        self.assertEqual(post.call_args.kwargs["json"], {"source":"SHIVAM","event":"task.completed","data":{"title":"Paint house"}})
        self.assertFalse(post.call_args.kwargs["follow_redirects"])
        self.assertFalse(post.call_args.kwargs["trust_env"])

    def test_zapier_webhook_validates_payload_and_connection_test_does_not_trigger(self):
        with self.assertRaises(RuntimeError):
            sc.trigger_zapier_webhook(self.directory, {"event":"ping","data":{}})
        sc.save_credentials(self.directory, "zapier", {"webhook_url":"https://hooks.zapier.com/hooks/catch/123/abc/"})
        self.assertTrue(sc.test_connection(self.directory, "zapier")["success"])
        for payload in ({"event":"","data":{}}, {"event":"x","data":[]}, {"event":"x","data":{"a":"z"*13000}}):
            with self.assertRaises(ValueError):
                sc.trigger_zapier_webhook(self.directory, payload)

    def test_zapier_trigger_route_requires_post_and_uses_configured_hook(self):
        sc.save_credentials(self.directory, "zapier", {"webhook_url":"https://hooks.zapier.com/hooks/catch/123/abc/"})
        handler = Handler("/v1/connectors/zapier/trigger", "POST",
                          json.dumps({"event":"manual.test","data":{"message":"hello"}}).encode())
        with patch.object(sc, "trigger_zapier_webhook", return_value={"success":True,"event":"manual.test"}) as trigger:
            self.assertTrue(sc.handle_request(handler, "POST", self.directory))
        trigger.assert_called_once_with(self.directory, {"event":"manual.test","data":{"message":"hello"}})
        self.assertEqual(handler.status, 200)

    def test_catalog_lists_all_supported_connectors_without_secrets(self):
        items = sc.catalog(self.directory)
        self.assertGreaterEqual(len(items), 15)
        self.assertNotIn("access_token", json.dumps(items).lower())
        self.assertNotIn("client_secret", json.dumps(items).lower())
        self.assertIn("whatsapp", {x["id"] for x in items})
        self.assertEqual(sc.CONNECTORS["microsoft_outlook"]["scopes"], ["User.Read", "Mail.Read"])

    def test_manual_credentials_saved_and_status_never_returns_secret(self):
        sc.save_credentials(self.directory, "whatsapp", {"access_token": "secret", "phone_number_id": "123"})
        result = sc.status(self.directory, "whatsapp")
        self.assertTrue(result["connected"])
        self.assertNotIn("secret", json.dumps(result))
        mode = os.stat(os.path.join(self.directory, "tool_credentials.json")).st_mode
        self.assertEqual(mode & 0o077, 0)

    def test_manual_credentials_require_exact_fields(self):
        with self.assertRaises(ValueError):
            sc.save_credentials(self.directory, "whatsapp", {"access_token": "x"})
        with self.assertRaises(ValueError):
            sc.save_credentials(self.directory, "google_maps", {"api_key": "x", "extra": "bad"})

    def test_home_assistant_url_is_validated(self):
        with self.assertRaises(ValueError):
            sc.save_credentials(self.directory, "home_assistant", {"base_url": "file:///tmp", "token": "x"})

    def test_disconnect_preserves_other_credentials(self):
        sc.save_credentials(self.directory, "whatsapp", {"access_token": "secret", "phone_number_id": "123"})
        with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as f:
            data = json.load(f)
        data["gemini"] = {"GEMINI_API_KEY": "keep"}
        with open(os.path.join(self.directory, "tool_credentials.json"), "w", encoding="utf-8") as f:
            json.dump(data, f)
        sc.disconnect(self.directory, "whatsapp")
        with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["gemini"]["GEMINI_API_KEY"], "keep")

    def test_oauth_start_uses_state_and_pkce_and_persists_pending_flow(self):
        with patch.dict(os.environ, {"GOOGLE_CLIENT_ID": "client-id", "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}):
            url = sc.begin_oauth(self.directory, "google_gmail", "https://example.test/v1/connectors/google_gmail/oauth/callback")
        self.assertIn("code_challenge_method=S256", url)
        self.assertIn("state=", url)
        with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as f:
            pending = json.load(f)["service_connectors"]["_oauth_pending"]
        self.assertEqual(pending["connector_id"], "google_gmail")

    def test_oauth_rejects_unregistered_redirect_uri(self):
        with patch.dict(os.environ, {"GOOGLE_CLIENT_ID": "id", "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}):
            with self.assertRaises(ValueError):
                sc.begin_oauth(self.directory, "google_gmail", "https://attacker.test/callback")

    def test_oauth_start_requires_client_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                sc.begin_oauth(self.directory, "google_calendar", "https://example.test/callback")

    def test_oauth_callback_rejects_wrong_state(self):
        with self.assertRaises(ValueError):
            sc.finish_oauth(self.directory, "code", "wrong")

    def test_oauth_callback_stores_tokens_without_exposing_them(self):
        with patch.dict(os.environ, {"GOOGLE_CLIENT_ID": "id", "GOOGLE_CLIENT_SECRET": "secret", "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}), \
             patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"access_token": "private-token", "refresh_token": "refresh"}
            url = sc.begin_oauth(self.directory, "google_gmail", "https://example.test/v1/connectors/google_gmail/oauth/callback")
            with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as f:
                state = json.load(f)["service_connectors"]["_oauth_pending"]["state"]
            result = sc.finish_oauth(self.directory, "auth-code", state)
        self.assertTrue(result["success"])
        self.assertNotIn("private-token", json.dumps(sc.status(self.directory, "google_gmail")))

    def test_test_connection_never_reports_secret_in_error(self):
        sc.save_credentials(self.directory, "whatsapp", {"access_token": "secret", "phone_number_id": "123"})
        with patch("httpx.get") as get:
            get.return_value.status_code = 401
            result = sc.test_connection(self.directory, "whatsapp")
        self.assertFalse(result["success"])
        self.assertNotIn("secret", json.dumps(result))

    def test_gmail_send_builds_plain_text_message_and_uses_authorized_token(self):
        sc._write(self.directory, {"service_connectors": {"google_gmail": {"access_token": "gmail-private-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "gmail-message-123"}
            result = sc.send_gmail_message(self.directory, {
                "to": "person@example.com", "subject": "Hello", "body": "A test message"
            })
        self.assertTrue(result["success"])
        self.assertEqual(result["message_id"], "gmail-message-123")
        self.assertEqual(post.call_args.args[0], "https://gmail.googleapis.com/gmail/v1/users/me/messages/send")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer gmail-private-token")
        import base64
        from email import message_from_bytes
        raw = post.call_args.kwargs["json"]["raw"]
        decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
        message = message_from_bytes(decoded)
        self.assertEqual(message["To"], "person@example.com")
        self.assertEqual(message["Subject"], "Hello")
        self.assertEqual(message.get_payload(), "A test message\n")

    def test_gmail_send_rejects_invalid_recipient_and_header_injection(self):
        sc._write(self.directory, {"service_connectors": {"google_gmail": {"access_token": "token"}}})
        with self.assertRaises(ValueError):
            sc.send_gmail_message(self.directory, {"to": "not-an-email", "subject": "Hi", "body": "Body"})
        with self.assertRaises(ValueError):
            sc.send_gmail_message(self.directory, {"to": "person@example.com", "subject": "Hi\nBcc: bad@example.com", "body": "Body"})

    def test_gmail_send_requires_authorized_account_and_handles_provider_rejection(self):
        with self.assertRaises(RuntimeError):
            sc.send_gmail_message(self.directory, {"to": "person@example.com", "subject": "Hi", "body": "Body"})
        sc._write(self.directory, {"service_connectors": {"google_gmail": {"access_token": "token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.send_gmail_message(self.directory, {"to": "person@example.com", "subject": "Hi", "body": "Body"})
        self.assertFalse(result["success"])
        self.assertNotIn("token", json.dumps(result))

    def test_gmail_send_route_requires_explicit_post_and_returns_provider_result(self):
        sc._write(self.directory, {"service_connectors": {"google_gmail": {"access_token": "token"}}})
        handler = Handler("/v1/connectors/google_gmail/send", "POST",
                          json.dumps({"to": "person@example.com", "subject": "Hi", "body": "Body"}).encode())
        with patch.object(sc, "send_gmail_message", return_value={"success": True, "message_id": "msg-1"}) as send:
            handled = sc.handle_request(handler, "POST", self.directory)
        self.assertTrue(handled)
        self.assertEqual(handler.status, 200)
        send.assert_called_once()

    def test_google_calendar_create_event_uses_authorized_token_and_timezone(self):
        sc._write(self.directory, {"service_connectors": {"google_calendar": {"access_token": "calendar-private-token"}}})
        payload = {"summary": "Planning", "description": "Quarterly review",
                   "start": "2026-12-20T10:00:00+05:30", "end": "2026-12-20T11:00:00+05:30"}
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "event-123", "htmlLink": "https://calendar.google.com/event"}
            result = sc.create_google_calendar_event(self.directory, payload)
        self.assertTrue(result["success"])
        self.assertEqual(result["event_id"], "event-123")
        self.assertEqual(post.call_args.args[0], "https://www.googleapis.com/calendar/v3/calendars/primary/events")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer calendar-private-token")
        self.assertEqual(post.call_args.kwargs["json"]["summary"], "Planning")
        self.assertEqual(post.call_args.kwargs["json"]["start"]["dateTime"], payload["start"])

    def test_google_calendar_create_event_rejects_missing_timezone_and_invalid_range(self):
        sc._write(self.directory, {"service_connectors": {"google_calendar": {"access_token": "token"}}})
        with self.assertRaises(ValueError):
            sc.create_google_calendar_event(self.directory, {"summary": "No timezone",
                "start": "2026-12-20T10:00:00", "end": "2026-12-20T11:00:00"})
        with self.assertRaises(ValueError):
            sc.create_google_calendar_event(self.directory, {"summary": "Bad range",
                "start": "2026-12-20T11:00:00+05:30", "end": "2026-12-20T10:00:00+05:30"})

    def test_google_calendar_create_event_requires_authorization_and_handles_provider_error(self):
        payload = {"summary": "Review", "start": "2026-12-20T10:00:00+05:30", "end": "2026-12-20T11:00:00+05:30"}
        with self.assertRaises(RuntimeError):
            sc.create_google_calendar_event(self.directory, payload)
        sc._write(self.directory, {"service_connectors": {"google_calendar": {"access_token": "token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.create_google_calendar_event(self.directory, payload)
        self.assertFalse(result["success"])
        self.assertNotIn("token", json.dumps(result))

    def test_google_calendar_create_route_requires_post_and_returns_result(self):
        sc._write(self.directory, {"service_connectors": {"google_calendar": {"access_token": "token"}}})
        payload = {"summary": "Review", "start": "2026-12-20T10:00:00+05:30", "end": "2026-12-20T11:00:00+05:30"}
        handler = Handler("/v1/connectors/google_calendar/create", "POST", json.dumps(payload).encode())
        with patch.object(sc, "create_google_calendar_event", return_value={"success": True, "event_id": "event-1"}) as create:
            handled = sc.handle_request(handler, "POST", self.directory)
        self.assertTrue(handled)
        self.assertEqual(handler.status, 200)
        create.assert_called_once()


    def test_google_drive_lists_files_with_limited_fields_and_auth(self):
        sc._write(self.directory, {"service_connectors": {"google_drive": {"access_token": "drive-token"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"files": [{"id": "f1", "name": "notes.txt", "mimeType": "text/plain"}]}
            result = sc.list_google_drive_files(self.directory)
        self.assertTrue(result["success"])
        self.assertEqual(result["files"][0]["id"], "f1")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer drive-token")
        self.assertIn("fields", get.call_args.kwargs["params"])

    def test_google_drive_creates_text_file_and_validates_input(self):
        sc._write(self.directory, {"service_connectors": {"google_drive": {"access_token": "drive-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "new-file", "name": "notes.txt", "mimeType": "text/plain"}
            result = sc.create_google_drive_text_file(self.directory, {"name": "notes.txt", "content": "नमस्कार"})
        self.assertTrue(result["success"])
        self.assertEqual(result["file"]["id"], "new-file")
        self.assertIn("multipart/related", post.call_args.kwargs["headers"]["Content-Type"])
        with self.assertRaises(ValueError):
            sc.create_google_drive_text_file(self.directory, {"name": "../bad", "content": "x"})
        with self.assertRaises(ValueError):
            sc.create_google_drive_text_file(self.directory, {"name": "empty.txt", "content": ""})

    def test_google_drive_actions_require_authorization_and_route(self):
        with self.assertRaises(RuntimeError):
            sc.list_google_drive_files(self.directory)
        sc._write(self.directory, {"service_connectors": {"google_drive": {"access_token": "drive-token"}}})
        handler = Handler("/v1/connectors/google_drive/files", "GET")
        with patch.object(sc, "list_google_drive_files", return_value={"success": True, "files": []}):
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)

    def test_google_maps_geocodes_address_and_returns_map_link(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "OK", "results": [{
                "formatted_address": "Nagpur, Maharashtra, India",
                "place_id": "place-1",
                "geometry": {"location": {"lat": 21.1458, "lng": 79.0882}},
            }]}
            result = sc.geocode_google_maps_address(self.directory, {"address": "Nagpur"})
        self.assertTrue(result["success"])
        self.assertEqual(result["latitude"], 21.1458)
        self.assertEqual(result["longitude"], 79.0882)
        self.assertIn("google.com/maps", result["maps_url"])
        self.assertEqual(get.call_args.kwargs["params"]["key"], "maps-secret")

    def test_google_maps_geocode_validates_address_and_api_errors(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with self.assertRaises(ValueError):
            sc.geocode_google_maps_address(self.directory, {"address": " "})
        with self.assertRaises(ValueError):
            sc.geocode_google_maps_address(self.directory, {"address": "x" * 501})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "ZERO_RESULTS", "results": []}
            result = sc.geocode_google_maps_address(self.directory, {"address": "unknown place"})
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 404)
        sc._write(self.directory, {})
        with self.assertRaises(RuntimeError):
            sc.geocode_google_maps_address(self.directory, {"address": "Nagpur"})

    def test_google_maps_geocode_route_uses_post_and_returns_result(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        handler = Handler("/v1/connectors/google_maps/geocode", "POST", json.dumps({"address": "Nagpur"}).encode())
        expected = {"success": True, "latitude": 21.1458, "longitude": 79.0882}
        with patch.object(sc, "geocode_google_maps_address", return_value=expected) as geocode:
            self.assertTrue(sc.handle_request(handler, "POST", self.directory))
        self.assertEqual(handler.status, 200)
        geocode.assert_called_once_with(self.directory, {"address": "Nagpur"})

    def test_google_maps_zero_results_and_provider_errors(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "ZERO_RESULTS", "routes": []}
            result = sc.get_google_maps_directions(self.directory, {"origin": "A", "destination": "B"})
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 404)
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "REQUEST_DENIED"}
            result = sc.search_google_maps_nearby(self.directory, {"latitude": 21, "longitude": 79})
        self.assertFalse(result["success"])
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "OK", "results": "invalid"}
            result = sc.search_google_maps_nearby(self.directory, {"latitude": 21, "longitude": 79})
        self.assertFalse(result["success"])
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.side_effect = ValueError("bad json")
            result = sc.get_google_maps_directions(self.directory, {"origin": "A", "destination": "B"})
        self.assertFalse(result["success"])

    def test_google_maps_place_link_encodes_names_and_place_ids(self):
        from urllib.parse import urlsplit, parse_qs
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "OK", "results": [
                {"name": "Cafe & Bakery", "place_id": "place/id?1", "geometry": {"location": {"lat": 21.1, "lng": 79.1}}}
            ]}
            result = sc.search_google_maps_nearby(self.directory, {"latitude": 21.1, "longitude": 79.1})
        query = parse_qs(urlsplit(result["places"][0]["maps_url"]).query)
        self.assertEqual(query["query"], ["Cafe & Bakery"])
        self.assertEqual(query["query_place_id"], ["place/id?1"])

    def test_google_maps_directions_returns_route_and_limited_steps(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "OK", "routes": [{
                "summary": "NH 44", "legs": [{"start_address": "Nagpur", "end_address": "Pune",
                    "distance": {"text": "700 km"}, "duration": {"text": "12 hours"},
                    "steps": [{"html_instructions": "Head south", "distance": {"text": "1 km"},
                               "duration": {"text": "2 mins"}}]}]}]}
            result = sc.get_google_maps_directions(self.directory, {
                "origin": "Nagpur", "destination": "Pune", "mode": "driving"})
        self.assertTrue(result["success"])
        self.assertEqual(result["distance"], "700 km")
        self.assertEqual(result["steps"][0]["instruction"], "Head south")
        self.assertIn("maps/dir", result["maps_url"])
        self.assertEqual(get.call_args.kwargs["params"]["key"], "maps-secret")

    def test_google_maps_directions_validates_inputs_and_route_mode(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with self.assertRaises(ValueError):
            sc.get_google_maps_directions(self.directory, {"origin": "", "destination": "Pune"})
        with self.assertRaises(ValueError):
            sc.get_google_maps_directions(self.directory, {"origin": "Nagpur", "destination": "Pune", "mode": "flying"})

    def test_google_maps_nearby_search_is_bounded_and_returns_place_metadata(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"status": "OK", "results": [{
                "name": "Central Mall", "vicinity": "Wardha Road", "rating": 4.2,
                "place_id": "place-2", "geometry": {"location": {"lat": 21.1, "lng": 79.1}},
                "types": ["shopping_mall"]}]}
            result = sc.search_google_maps_nearby(self.directory, {
                "latitude": 21.1458, "longitude": 79.0882, "radius": 2000, "type": "restaurant"})
        self.assertTrue(result["success"])
        self.assertEqual(result["places"][0]["name"], "Central Mall")
        self.assertEqual(get.call_args.kwargs["params"]["radius"], 2000)

    def test_google_maps_nearby_search_rejects_invalid_coordinates_radius_and_type(self):
        sc._write(self.directory, {"service_connectors": {"google_maps": {"api_key": "maps-secret"}}})
        with self.assertRaises(ValueError):
            sc.search_google_maps_nearby(self.directory, {"latitude": 100, "longitude": 0})
        with self.assertRaises(ValueError):
            sc.search_google_maps_nearby(self.directory, {"latitude": 21, "longitude": 79, "radius": 60000})
        with self.assertRaises(ValueError):
            sc.search_google_maps_nearby(self.directory, {"latitude": 21, "longitude": 79, "type": "unsafe_type"})

    def test_google_maps_directions_and_places_routes_dispatch(self):
        for action, method, fn, payload in [
            ("directions", "POST", "get_google_maps_directions",
             {"origin": "Nagpur", "destination": "Pune"}),
            ("places", "POST", "search_google_maps_nearby",
             {"latitude": 21.1, "longitude": 79.1}),
        ]:
            handler = Handler("/v1/connectors/google_maps/" + action, method, json.dumps(payload).encode())
            with patch.object(sc, fn, return_value={"success": True}) as call:
                self.assertTrue(sc.handle_request(handler, method, self.directory))
            self.assertEqual(handler.status, 200)
            call.assert_called_once_with(self.directory, payload)

    def test_meta_social_connectors_are_catalogued_and_use_shared_app_credentials(self):
        ids = {item["id"] for item in sc.catalog(self.directory)}
        self.assertTrue({"facebook_pages", "instagram_business"}.issubset(ids))
        self.assertEqual(sc.CONNECTORS["facebook_pages"]["auth"], "meta")
        self.assertEqual(sc.CONNECTORS["instagram_business"]["auth"], "meta")
        with patch.dict(os.environ, {"META_APP_ID": "meta-app", "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}):
            url = sc.begin_oauth(self.directory, "facebook_pages", "https://example.test/v1/connectors/facebook_pages/oauth/callback")
        params = parse_qs(urlsplit(url).query)
        self.assertIn("pages_show_list", params["scope"][0])
        self.assertIn("state", params)
        self.assertNotIn("code_challenge", params)

    def test_meta_oauth_exchanges_code_and_upgrades_to_long_lived_token(self):
        with patch.dict(os.environ, {"META_APP_ID": "meta-app", "META_APP_SECRET": "meta-secret",
                                     "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}), patch("httpx.get") as get:
            sc.begin_oauth(self.directory, "facebook_pages", "https://example.test/v1/connectors/facebook_pages/oauth/callback")
            with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as f:
                state = json.load(f)["service_connectors"]["_oauth_pending"]["state"]
            short = Mock(status_code=200)
            short.json.return_value = {"access_token": "short-lived", "expires_in": 3600}
            long = Mock(status_code=200)
            long.json.return_value = {"access_token": "long-lived", "expires_in": 5184000}
            get.side_effect = [short, long]
            result = sc.finish_oauth(self.directory, "meta-code", state)
        self.assertTrue(result["success"])
        self.assertEqual(get.call_count, 2)
        self.assertNotIn("long-lived", json.dumps(sc.status(self.directory, "facebook_pages")))

    def test_facebook_and_instagram_connection_checks_validate_page_linkage(self):
        sc._write(self.directory, {"service_connectors": {
            "facebook_pages": {"access_token": "fb-token"},
            "instagram_business": {"access_token": "ig-token"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"data": [{"id": "123456789", "name": "My Page"}]}
            facebook = sc.test_connection(self.directory, "facebook_pages")
            self.assertTrue(facebook["success"])
            get.return_value.json.return_value = {"data": [{"id": "123456789", "instagram_business_account": {"id": "ig-1"}}]}
            instagram = sc.test_connection(self.directory, "instagram_business")
            self.assertTrue(instagram["success"])
            get.return_value.json.return_value = {"data": [{"id": "123456789"}]}
            missing = sc.test_connection(self.directory, "instagram_business")
        self.assertFalse(missing["success"])

    def test_asana_authorization_omits_unsupported_scope_and_pkce_parameters(self):
        with patch.dict(os.environ, {"ASANA_CLIENT_ID": "asana-client", "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}):
            url = sc.begin_oauth(self.directory, "asana", "https://example.test/v1/connectors/asana/oauth/callback")
        params = parse_qs(urlsplit(url).query)
        self.assertNotIn("scope", params)
        self.assertNotIn("code_challenge", params)

    def test_spotify_token_exchange_uses_http_basic_client_auth(self):
        with patch.dict(os.environ, {"SPOTIFY_CLIENT_ID": "spotify-id", "SPOTIFY_CLIENT_SECRET": "spotify-secret",
                                     "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://example.test"}), patch("httpx.post") as post:
            sc.begin_oauth(self.directory, "spotify", "https://example.test/v1/connectors/spotify/oauth/callback")
            with open(os.path.join(self.directory, "tool_credentials.json"), encoding="utf-8") as f:
                state = json.load(f)["service_connectors"]["_oauth_pending"]["state"]
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"access_token": "spotify-token", "expires_in": 3600}
            sc.finish_oauth(self.directory, "auth-code", state)
        self.assertTrue(post.call_args.kwargs["headers"]["Authorization"].startswith("Basic "))

    def test_additional_oauth_connectors_are_in_catalog_and_have_provider_config(self):
        expected = {"dropbox", "asana", "spotify", "jira", "gitlab", "linear"}
        self.assertTrue(expected.issubset({item["id"] for item in sc.catalog(self.directory)}))
        for connector_id in expected:
            self.assertIn(sc.CONNECTORS[connector_id]["auth"], sc.OAUTH)

    def test_twilio_and_icloud_credentials_are_validated_and_not_exposed(self):
        sc.save_credentials(self.directory, "twilio", {"account_sid": "AC123", "auth_token": "twilio-secret"})
        self.assertTrue(sc.status(self.directory, "twilio")["connected"])
        self.assertNotIn("twilio-secret", json.dumps(sc.status(self.directory, "twilio")))
        with self.assertRaises(ValueError):
            sc.save_credentials(self.directory, "twilio", {"account_sid": "bad", "auth_token": "x"})
        sc.save_credentials(self.directory, "icloud", {"apple_id": "user@example.com", "app_specific_password": "private"})
        self.assertTrue(sc.status(self.directory, "icloud")["connected"])
        self.assertNotIn("private", json.dumps(sc.status(self.directory, "icloud")))

    def test_jira_lists_current_user_issues_from_accessible_site(self):
        sc._write(self.directory, {"service_connectors": {"jira": {"access_token": "jira-token", "expires_at": 9999999999}}})
        with patch("httpx.get") as get:
            get.side_effect = [
                Mock(status_code=200, json=Mock(return_value=[{"id":"cloud-1","name":"My Jira","url":"https://example.atlassian.net"}])),
                Mock(status_code=200, json=Mock(return_value={"issues":[{"id":"10001","key":"OPS-12","fields":{"summary":"Fix login","project":{"name":"Operations"},"status":{"name":"Open"},"issuetype":{"name":"Bug"},"priority":{"name":"High"},"updated":"2026-12-18T10:00:00.000+0000"}}],"total":1}))
            ]
            result = sc.list_jira_issues(self.directory, 20)
        self.assertTrue(result["success"])
        self.assertEqual(result["issues"][0]["key"], "OPS-12")
        self.assertEqual(result["issues"][0]["status"], "Open")
        self.assertEqual(get.call_args_list[1].kwargs["params"]["maxResults"], 20)
        self.assertEqual(get.call_args_list[1].kwargs["headers"]["Authorization"], "Bearer jira-token")

    def test_jira_issue_listing_requires_auth_valid_limit_and_handles_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_jira_issues(self.directory)
        sc._write(self.directory, {"service_connectors": {"jira": {"access_token": "jira-token", "expires_at": 9999999999}}})
        for size in (0, 51, "bad"):
            with self.assertRaises(ValueError):
                sc.list_jira_issues(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 401
            result = sc.list_jira_issues(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 401)

    def test_jira_issue_route_is_read_only(self):
        handler = Handler("/v1/connectors/jira/issues?max_results=10")
        expected = {"success": True, "issues": []}
        with patch.object(sc, "list_jira_issues", return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "10")

    def test_jira_oauth_scopes_are_read_only(self):
        self.assertEqual(sc.CONNECTORS["jira"]["scopes"], ["read:me", "read:jira-work", "offline_access"])


    def test_linear_lists_current_user_issues_read_only(self):
        sc._write(self.directory, {"service_connectors": {"linear": {"access_token": "linear-token", "expires_at": 9999999999}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"data": {
                "viewer": {"id": "user-1", "name": "Test User"},
                "issues": {"nodes": [{"id": "issue-1", "identifier": "OPS-42", "title": "Fix sync",
                    "url": "https://linear.app/acme/issue/OPS-42", "priority": 2,
                    "state": {"name": "Todo"}, "team": {"name": "Operations", "key": "OPS"},
                    "project": {"name": "Mobile"}, "updatedAt": "2026-12-18T10:00:00Z"}],
                    "pageInfo": {"hasNextPage": True, "endCursor": "cursor-1"}}}}
            result = sc.list_linear_issues(self.directory, 20)
        self.assertTrue(result["success"])
        self.assertEqual(result["issues"][0]["identifier"], "OPS-42")
        self.assertEqual(result["issues"][0]["status"], "Todo")
        self.assertEqual(post.call_args.args[0], "https://api.linear.app/graphql")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer linear-token")
        self.assertEqual(post.call_args.kwargs["json"]["variables"]["limit"], 20)
        self.assertTrue(result["has_more"])

    def test_linear_issue_listing_requires_auth_bounds_and_handles_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_linear_issues(self.directory)
        sc._write(self.directory, {"service_connectors": {"linear": {"access_token": "linear-token", "expires_at": 9999999999}}})
        for size in (0, 51, "bad"):
            with self.assertRaises(ValueError):
                sc.list_linear_issues(self.directory, size)
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"errors": [{"message": "denied"}]}
            result = sc.list_linear_issues(self.directory)
        self.assertFalse(result["success"])

    def test_linear_issue_route_is_read_only_and_oauth_scope_is_read_only(self):
        handler = Handler("/v1/connectors/linear/issues?max_results=10")
        with patch.object(sc, "list_linear_issues", return_value={"success": True, "issues": []}) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "10")
        self.assertEqual(sc.CONNECTORS["linear"]["scopes"], ["read"])

    def test_linear_connection_check_uses_graphql_post(self):
        sc._write(self.directory, {"service_connectors": {"linear": {"access_token": "linear-token", "expires_at": 9999999999}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"data": {"viewer": {"id": "u1", "name": "Me"}}}
            result = sc.test_connection(self.directory, "linear")
        self.assertTrue(result["success"])
        self.assertEqual(result["account"]["id"], "u1")

    def test_spotify_refresh_uses_http_basic_client_auth(self):
        sc._write(self.directory, {"service_connectors": {"spotify": {
            "access_token": "old-token", "refresh_token": "refresh-token", "expires_at": 0}}})
        with patch.dict(os.environ, {"SPOTIFY_CLIENT_ID": "spotify-id", "SPOTIFY_CLIENT_SECRET": "spotify-secret"}), patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"access_token": "new-token", "expires_in": 3600}
            result = sc._refresh_access_token(self.directory, "spotify", sc._credentials(self.directory)["spotify"])
        self.assertEqual(result["access_token"], "new-token")
        self.assertTrue(post.call_args.kwargs["headers"]["Authorization"].startswith("Basic "))
        self.assertNotIn("client_secret", post.call_args.kwargs["data"])

    def test_spotify_lists_playlists_read_only_with_bounded_limit(self):
        sc._write(self.directory, {"service_connectors": {"spotify": {"access_token": "spotify-token", "expires_at": 9999999999}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"items": [{"id": "p1", "name": "Road Trip", "description": "Drive mix", "public": False, "owner": {"display_name": "Me"}, "tracks": {"total": 42}, "external_urls": {"spotify": "https://open.spotify.com/playlist/p1"}}], "total": 1, "next": None}
            result = sc.list_spotify_playlists(self.directory, 20)
        self.assertTrue(result["success"])
        self.assertEqual(result["playlists"][0]["track_count"], 42)
        self.assertEqual(get.call_args.kwargs["params"], {"limit": 20, "offset": 0})
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer spotify-token")
        for size in (0, 51, "bad"):
            with self.assertRaises(ValueError):
                sc.list_spotify_playlists(self.directory, size)

    def test_spotify_playlists_require_auth_and_handle_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_spotify_playlists(self.directory)
        sc._write(self.directory, {"service_connectors": {"spotify": {"access_token": "spotify-token", "expires_at": 9999999999}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.list_spotify_playlists(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)

    def test_spotify_playlists_route_is_read_only(self):
        handler = Handler("/v1/connectors/spotify/playlists?limit=10")
        expected = {"success": True, "playlists": []}
        with patch.object(sc, "list_spotify_playlists", return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "10")

    def test_dropbox_uses_post_connection_probe(self):
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token": "dropbox-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            result = sc.test_connection(self.directory, "dropbox")
        self.assertTrue(result["success"])
        post.assert_called_once()


    def test_whatsapp_send_validates_and_sends_cloud_api_text(self):
        sc.save_credentials(self.directory, "whatsapp", {"access_token": "wa-secret", "phone_number_id": "12345"})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"messages": [{"id": "wamid.1"}]}
            result = sc.send_whatsapp_message(self.directory, {"to": "919876543210", "text": "नमस्कार"})
        self.assertTrue(result["success"])
        self.assertEqual(post.call_args.kwargs["json"]["messaging_product"], "whatsapp")
        self.assertNotIn("wa-secret", json.dumps(result))
        with self.assertRaises(ValueError):
            sc.send_whatsapp_message(self.directory, {"to": "bad", "text": "hello"})

    def test_facebook_publish_uses_page_access_token_not_user_token(self):
        sc._write(self.directory, {"service_connectors": {"facebook_pages": {"access_token": "user-token"}}})
        with patch("httpx.get") as get, patch("httpx.post") as post:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"data": [{"id": "123456789", "access_token": "page-token"}]}
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "123456789_98765"}
            result = sc.publish_facebook_post(self.directory, {"page_id": "123456789", "message": "Hello"})
        self.assertTrue(result["success"])
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer page-token")
        self.assertNotIn("page-token", json.dumps(result))

    def test_instagram_publish_creates_then_publishes_media(self):
        sc._write(self.directory, {"service_connectors": {"instagram_business": {"access_token": "user-token"}}})
        with patch("httpx.get") as get, patch("httpx.post") as post:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"data": [{"id": "123456789", "access_token": "page-token",
                "instagram_business_account": {"id": "ig-1"}}]}
            created, published = Mock(status_code=200), Mock(status_code=200)
            created.json.return_value = {"id": "container-1"}
            published.json.return_value = {"id": "media-1"}
            post.side_effect = [created, published]
            result = sc.publish_instagram_image(self.directory, {"page_id": "123456789",
                "image_url": "https://cdn.example/image.jpg", "caption": "Hello"})
        self.assertTrue(result["success"])
        self.assertEqual(post.call_count, 2)
        self.assertIn("/media_publish", post.call_args.args[0])

    def test_routes_return_catalog_and_status(self):
        handler = Handler("/v1/connectors")
        self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        handler = Handler("/v1/connectors/whatsapp/status")
        self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.payload["connected"], False)


    def test_google_contacts_lists_normalized_contacts_with_bearer_token(self):
        sc._write(self.directory, {"service_connectors": {"google_contacts": {"access_token": "contacts-token"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"connections": [{
                "resourceName": "people/c123",
                "names": [{"displayName": "Asha Patil"}],
                "emailAddresses": [{"value": "asha@example.com"}],
                "phoneNumbers": [{"value": "+919876543210"}],
                "organizations": [{"name": "Example Ltd"}],
            }], "nextPageToken": "next-page"}
            result = sc.list_google_contacts(self.directory)
        self.assertTrue(result["success"])
        self.assertEqual(result["contacts"][0]["name"], "Asha Patil")
        self.assertEqual(result["contacts"][0]["emails"], ["asha@example.com"])
        self.assertEqual(result["contacts"][0]["phones"], ["+919876543210"])
        self.assertEqual(result["contacts"][0]["organization"], "Example Ltd")
        self.assertEqual(result["nextPageToken"], "next-page")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer contacts-token")
        self.assertEqual(get.call_args.kwargs["params"]["pageSize"], 100)

    def test_google_contacts_requires_authorization_and_bounds_page_size(self):
        with self.assertRaises(RuntimeError):
            sc.list_google_contacts(self.directory)
        sc._write(self.directory, {"service_connectors": {"google_contacts": {"access_token": "contacts-token"}}})
        for size in (0, 101, "invalid"):
            with self.assertRaises(ValueError):
                sc.list_google_contacts(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.list_google_contacts(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)

    def test_google_contacts_route_returns_contact_list(self):
        handler = Handler("/v1/connectors/google_contacts/contacts")
        expected = {"success": True, "contacts": []}
        with patch.object(sc, "list_google_contacts", return_value=expected) as list_contacts:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        self.assertEqual(handler.payload, expected)
        list_contacts.assert_called_once_with(self.directory)


    def test_google_photos_picker_create_session_and_list_selected_media(self):
        sc._write(self.directory, {"service_connectors": {"google_photos": {"access_token": "photos-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "session-1", "pickerUri": "https://photos.google.test/picker", "pollingConfig": {"pollInterval": "2s"}}
            created = sc.create_google_photos_picker_session(self.directory, 25)
        self.assertTrue(created["success"])
        self.assertEqual(created["session_id"], "session-1")
        self.assertEqual(post.call_args.kwargs["json"]["pickingConfig"]["maxItemCount"], "25")
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"mediaItems": [{"id": "photo-1", "type": "PHOTO", "createTime": "2026-12-18T10:00:00Z", "mediaFile": {"filename": "family.jpg", "mimeType": "image/jpeg", "baseUrl": "https://media.example", "mediaFileMetadata": {"width": 1200, "height": 800}}}]}
            listed = sc.list_google_photos_picker_items(self.directory, "session-1")
        self.assertTrue(listed["success"])
        self.assertEqual(listed["media_items"][0]["filename"], "family.jpg")
        self.assertEqual(get.call_args.kwargs["params"]["sessionId"], "session-1")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer photos-token")

    def test_google_photos_picker_session_status_and_delete(self):
        sc._write(self.directory, {"service_connectors": {"google_photos": {"access_token": "photos-token"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"id": "session-1", "mediaItemsSet": True}
            status = sc.get_google_photos_picker_session(self.directory, "session-1")
        self.assertTrue(status["media_items_set"])
        with patch("httpx.delete") as delete:
            delete.return_value.status_code = 200
            result = sc.delete_google_photos_picker_session(self.directory, "session-1")
        self.assertTrue(result["success"])
        self.assertTrue(delete.call_args.args[0].endswith("/sessions/session-1"))

    def test_google_photos_picker_validates_auth_and_limits_and_handles_errors(self):
        with self.assertRaises(RuntimeError):
            sc.create_google_photos_picker_session(self.directory)
        sc._write(self.directory, {"service_connectors": {"google_photos": {"access_token": "photos-token"}}})
        for size in (0, 2001, "invalid"):
            with self.assertRaises(ValueError):
                sc.create_google_photos_picker_session(self.directory, size)
        for session_id in ("", "../bad"):
            with self.assertRaises(ValueError):
                sc.get_google_photos_picker_session(self.directory, session_id)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            failed = sc.list_google_photos_picker_items(self.directory, "session-1")
        self.assertFalse(failed["success"])
        self.assertEqual(failed["status_code"], 403)

    def test_google_photos_picker_routes_create_status_list_and_delete(self):
        with patch.object(sc, "create_google_photos_picker_session", return_value={"success": True, "session_id": "s1"}) as create:
            handler = Handler("/v1/connectors/google_photos/session", method="POST", body=b"{}")
            self.assertTrue(sc.handle_request(handler, "POST", self.directory))
            self.assertEqual(handler.payload["session_id"], "s1")
            create.assert_called_once_with(self.directory, 200)
        with patch.object(sc, "get_google_photos_picker_session", return_value={"success": True, "media_items_set": False}):
            handler = Handler("/v1/connectors/google_photos/session?session_id=s1")
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        with patch.object(sc, "list_google_photos_picker_items", return_value={"success": True, "media_items": []}) as listing:
            handler = Handler("/v1/connectors/google_photos/media_items?session_id=s1&page_size=20")
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
            listing.assert_called_once_with(self.directory, "s1", "20", "")
        with patch.object(sc, "delete_google_photos_picker_session", return_value={"success": True}):
            handler = Handler("/v1/connectors/google_photos/session?session_id=s1")
            self.assertTrue(sc.handle_request(handler, "DELETE", self.directory))

    def test_google_photos_connection_test_creates_and_cleans_temporary_session(self):
        sc._write(self.directory, {"service_connectors": {"google_photos": {"access_token": "photos-token"}}})
        with patch("httpx.post") as post, patch("httpx.delete") as delete:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "probe-1", "pickerUri": "https://photos.google.test/picker"}
            delete.return_value.status_code = 200
            result = sc.test_connection(self.directory, "google_photos")
        self.assertTrue(result["success"])
        self.assertTrue(result["account"]["session_cleanup"])
        self.assertNotIn("photos-token", json.dumps(result))
        delete.assert_called_once()
    def test_google_tasks_lists_normalized_tasks_with_bearer_token(self):
        sc._write(self.directory, {"service_connectors": {"google_tasks": {"access_token": "tasks-token"}}})
        with patch("httpx.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"items": [
                {"id": "task-1", "title": "Pay bill", "notes": "Electricity", "status": "needsAction", "due": "2026-12-20T00:00:00.000Z"},
                {"id": "task-2", "title": "Done", "status": "completed"}], "nextPageToken": "next"}
            result = sc.list_google_tasks(self.directory)
        self.assertTrue(result["success"])
        self.assertEqual(result["tasks"][0]["title"], "Pay bill")
        self.assertEqual(result["tasks"][1]["status"], "completed")
        self.assertEqual(result["nextPageToken"], "next")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer tasks-token")
        self.assertEqual(get.call_args.kwargs["params"]["maxResults"], 100)

    def test_google_tasks_create_validates_and_posts_task(self):
        sc._write(self.directory, {"service_connectors": {"google_tasks": {"access_token": "tasks-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id": "new-1", "title": "Buy milk", "status": "needsAction"}
            result = sc.create_google_task(self.directory, {"title": " Buy milk ", "notes": "2 litres",
                "due": "2026-12-20T10:00:00+05:30"})
        self.assertTrue(result["success"])
        self.assertEqual(result["task"]["id"], "new-1")
        self.assertEqual(post.call_args.kwargs["json"]["title"], "Buy milk")
        self.assertEqual(post.call_args.kwargs["json"]["due"], "2026-12-20T04:30:00Z")
        for payload in ({}, {"title": " "}, {"title": "x", "notes": "n" * 8193},
                        {"title": "x", "due": "2026-12-20"}):
            with self.assertRaises(ValueError):
                sc.create_google_task(self.directory, payload)

    def test_google_tasks_requires_auth_bounds_page_and_handles_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_google_tasks(self.directory)
        sc._write(self.directory, {"service_connectors": {"google_tasks": {"access_token": "tasks-token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_google_tasks(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.list_google_tasks(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)

    def test_google_tasks_routes_list_and_create(self):
        handler = Handler("/v1/connectors/google_tasks/tasks")
        expected = {"success": True, "tasks": []}
        with patch.object(sc, "list_google_tasks", return_value=expected):
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.payload, expected)
        body = json.dumps({"title": "Task"}).encode()
        handler = Handler("/v1/connectors/google_tasks/tasks", method="POST", body=body)
        expected = {"success": True, "task": {"id": "1"}}
        with patch.object(sc, "create_google_task", return_value=expected) as create:
            self.assertTrue(sc.handle_request(handler, "POST", self.directory))
        self.assertEqual(handler.payload, expected)
        create.assert_called_once_with(self.directory, {"title": "Task"})



    def test_outlook_inbox_lists_bounded_message_metadata_read_only(self):
        sc._write(self.directory, {"service_connectors": {"microsoft_outlook": {"access_token": "outlook-token"}}})
        response = Mock(status_code=200)
        response.json.return_value = {"value": [{
            "id": "message-1", "subject": "Meeting notes",
            "from": {"emailAddress": {"name": "Alex", "address": "alex@example.com"}},
            "receivedDateTime": "2026-12-18T10:00:00Z", "isRead": False,
            "bodyPreview": "Please review the notes.", "webLink": "https://outlook.office.com/mail/id/message-1",
            "hasAttachments": True,
        }], "@odata.nextLink": "https://graph.microsoft.com/v1.0/next"}
        with patch("httpx.get", return_value=response) as get:
            result = sc.list_outlook_messages(self.directory, 10)
        self.assertTrue(result["success"])
        self.assertEqual(result["messages"][0]["from_address"], "alex@example.com")
        self.assertFalse(result["messages"][0]["is_read"])
        self.assertEqual(result["messages"][0]["preview"], "Please review the notes.")
        self.assertEqual(result["next_link"], "https://graph.microsoft.com/v1.0/next")
        self.assertEqual(get.call_args.args[0], "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer outlook-token")
        self.assertEqual(get.call_args.kwargs["params"]["$top"], 10)
        self.assertNotIn("body", get.call_args.kwargs["params"]["$select"].split(","))

    def test_outlook_inbox_requires_auth_validates_limit_and_handles_graph_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_outlook_messages(self.directory)
        sc._write(self.directory, {"service_connectors": {"microsoft_outlook": {"access_token": "secret-token"}}})
        for size in (0, 51, "invalid"):
            with self.assertRaises(ValueError):
                sc.list_outlook_messages(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.list_outlook_messages(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        self.assertNotIn("secret-token", json.dumps(result))

    def test_outlook_inbox_route_uses_requested_page_size(self):
        handler = Handler("/v1/connectors/microsoft_outlook/messages?max_results=15")
        expected = {"success": True, "messages": []}
        with patch.object(sc, "list_outlook_messages", return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.payload, expected)
        listing.assert_called_once_with(self.directory, "15")

    def test_youtube_channel_and_uploads_use_authorized_readonly_token(self):
        sc._write(self.directory, {"service_connectors": {"youtube": {"access_token": "youtube-token"}}})
        channel_response = Mock(status_code=200)
        channel_response.json.return_value = {"items": [{
            "id": "channel-1", "snippet": {"title": "My Channel", "customUrl": "@mychannel"},
            "statistics": {"viewCount": "123", "subscriberCount": "7", "videoCount": "2"},
            "contentDetails": {"relatedPlaylists": {"uploads": "uploads-1"}},
        }]}
        uploads_response = Mock(status_code=200)
        uploads_response.json.return_value = {"items": [{
            "snippet": {"title": "First video", "description": "desc", "publishedAt": "2026-01-01T00:00:00Z",
                        "thumbnails": {"medium": {"url": "https://img.example/thumb.jpg"}},
                        "resourceId": {"videoId": "video-1"}},
            "contentDetails": {"videoId": "video-1"}}], "nextPageToken": "next"}
        with patch("httpx.get", side_effect=[channel_response, channel_response, uploads_response]) as get:
            channel = sc.get_youtube_channel(self.directory)
            uploads = sc.list_youtube_uploads(self.directory, 10)
        self.assertEqual(channel["channel"]["title"], "My Channel")
        self.assertEqual(uploads["videos"][0]["url"], "https://www.youtube.com/watch?v=video-1")
        self.assertEqual(uploads["next_page_token"], "next")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer youtube-token")

    def test_youtube_requires_auth_validates_page_size_and_handles_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.get_youtube_channel(self.directory)
        sc._write(self.directory, {"service_connectors": {"youtube": {"access_token": "token"}}})
        for size in (0, 51, "invalid"):
            with self.assertRaises(ValueError):
                sc.list_youtube_uploads(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.get_youtube_channel(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        self.assertNotIn("token", json.dumps(result))

    def test_youtube_routes_channel_and_video_list(self):
        handler = Handler("/v1/connectors/youtube/channel")
        expected = {"success": True, "channel": {"id": "c1"}}
        with patch.object(sc, "get_youtube_channel", return_value=expected):
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.payload, expected)
        handler = Handler("/v1/connectors/youtube/videos?max_results=10&page_token=next")
        expected = {"success": True, "videos": []}
        with patch.object(sc, "list_youtube_uploads", return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.payload, expected)
        listing.assert_called_once_with(self.directory, "10", "next")

    def test_trello_oauth1_request_token_and_authorize_url(self):
        with patch.dict(os.environ, {"TRELLO_API_KEY": "trello-key", "TRELLO_API_SECRET": "trello-secret",
                                     "SHIVAM_CONNECTOR_REDIRECT_BASE": "https://api.example.test"}):
            with patch("httpx.post") as post:
                post.return_value.status_code = 200
                post.return_value.text = "oauth_token=req-token&oauth_token_secret=req-secret&oauth_callback_confirmed=true"
                url = sc.begin_oauth(self.directory, "trello",
                    "https://api.example.test/v1/connectors/trello/oauth/callback")
        self.assertIn("OAuthAuthorizeToken", url)
        self.assertIn("oauth_token=req-token", url)
        self.assertIn("scope=read", url)
        self.assertNotIn("scope=read%2Cwrite", url)
        self.assertIn("oauth_signature=", post.call_args.kwargs["headers"]["Authorization"])
        pending = sc._credentials(self.directory)["_trello_oauth_pending"]
        self.assertEqual(pending["oauth_token_secret"], "req-secret")

    def test_trello_oauth1_callback_exchanges_and_persists_tokens(self):
        sc._write(self.directory, {"service_connectors": {"_trello_oauth_pending": {
            "oauth_token": "req-token", "oauth_token_secret": "req-secret",
            "redirect_uri": "https://api.example.test/v1/connectors/trello/oauth/callback",
            "expires_at": sc.time.time() + 600}}})
        with patch.dict(os.environ, {"TRELLO_API_KEY": "trello-key", "TRELLO_API_SECRET": "trello-secret"}):
            with patch("httpx.post") as post:
                post.return_value.status_code = 200
                post.return_value.text = "oauth_token=access-token&oauth_token_secret=access-secret"
                result = sc.finish_trello_oauth(self.directory, "req-token", "verified")
        self.assertTrue(result["success"])
        saved = sc._credentials(self.directory)["trello"]
        self.assertEqual(saved["access_token"], "access-token")
        self.assertEqual(saved["access_token_secret"], "access-secret")
        self.assertNotIn("access-secret", json.dumps(result))
        self.assertIn("oauth_verifier", post.call_args.kwargs["headers"]["Authorization"])

    def test_trello_oauth1_rejects_callback_token_mismatch(self):
        sc._write(self.directory, {"service_connectors": {"_trello_oauth_pending": {
            "oauth_token": "expected", "oauth_token_secret": "secret", "expires_at": sc.time.time() + 600}}})
        with self.assertRaises(ValueError):
            sc.finish_trello_oauth(self.directory, "attacker-token", "verifier")

    def test_trello_connection_uses_signed_oauth1_request(self):
        sc._write(self.directory, {"service_connectors": {"trello": {
            "access_token": "access-token", "access_token_secret": "access-secret"}}})
        with patch.dict(os.environ, {"TRELLO_API_KEY": "trello-key", "TRELLO_API_SECRET": "trello-secret"}):
            with patch("httpx.get") as get:
                get.return_value.status_code = 200
                get.return_value.json.return_value = {"id": "member-id", "username": "shivam"}
                result = sc.test_connection(self.directory, "trello")
        self.assertTrue(result["success"])
        self.assertEqual(result["account"]["username"], "shivam")
        self.assertTrue(get.call_args.kwargs["headers"]["Authorization"].startswith("OAuth "))


    def test_onedrive_lists_bounded_root_file_metadata(self):
        sc._write(self.directory, {"service_connectors": {"microsoft_onedrive": {"access_token": "drive-token"}}})
        response = Mock(status_code=200)
        response.json.return_value = {"value": [
            {"id":"f1","name":"notes.txt","size":12,"file":{"mimeType":"text/plain"},
             "lastModifiedDateTime":"2026-12-18T10:00:00Z","webUrl":"https://drive.example/f1"},
            {"id":"d1","name":"Docs","size":0,"folder":{"childCount":2}}], "@odata.nextLink":"https://graph.microsoft.com/next"}
        with patch("httpx.get", return_value=response) as get:
            result = sc.list_onedrive_files(self.directory, 20)
        self.assertTrue(result["success"])
        self.assertEqual(result["files"][0]["name"], "notes.txt")
        self.assertFalse(result["files"][0]["is_folder"])
        self.assertTrue(result["files"][1]["is_folder"])
        self.assertEqual(result["next_link"], "https://graph.microsoft.com/next")
        self.assertEqual(get.call_args.kwargs["params"]["$top"], 20)
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer drive-token")

    def test_onedrive_list_requires_auth_validates_limit_and_hides_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_onedrive_files(self.directory)
        sc._write(self.directory, {"service_connectors": {"microsoft_onedrive": {"access_token":"secret-drive-token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_onedrive_files(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.list_onedrive_files(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        self.assertNotIn("secret-drive-token", json.dumps(result))

    def test_onedrive_text_upload_validates_and_sends_utf8_content(self):
        sc._write(self.directory, {"service_connectors": {"microsoft_onedrive": {"access_token":"drive-token"}}})
        with patch("httpx.put") as put:
            put.return_value.status_code = 201
            put.return_value.json.return_value = {"id":"new-file","name":"notes.txt","size":8,"webUrl":"https://drive.example/new-file"}
            result = sc.upload_onedrive_text_file(self.directory, {"name":" notes.txt ","content":"नमस्कार"})
        self.assertTrue(result["success"])
        self.assertEqual(result["file"]["id"], "new-file")
        self.assertEqual(put.call_args.kwargs["content"], "नमस्कार".encode("utf-8"))
        self.assertIn("notes.txt", put.call_args.args[0])
        for payload in ({"name":"../secret.txt","content":"x"}, {"name":"a.txt","content":""},
                        {"name":"a.txt","content":"x"*1_000_001}, {"name":"bad/name","content":"x"}):
            with self.assertRaises(ValueError):
                sc.upload_onedrive_text_file(self.directory, payload)

    def test_onedrive_routes_list_and_upload(self):
        handler = Handler("/v1/connectors/microsoft_onedrive/files?max_results=12")
        expected = {"success":True,"files":[]}
        with patch.object(sc,"list_onedrive_files",return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"12")
        handler = Handler("/v1/connectors/microsoft_onedrive/upload",method="POST",body=json.dumps({"name":"a.txt","content":"x"}).encode())
        expected = {"success":True,"file":{"id":"1"}}
        with patch.object(sc,"upload_onedrive_text_file",return_value=expected) as upload:
            self.assertTrue(sc.handle_request(handler,"POST",self.directory))
        self.assertEqual(handler.payload,expected)
        upload.assert_called_once_with(self.directory,{"name":"a.txt","content":"x"})


    def test_dropbox_lists_root_metadata_with_bounded_limit(self):
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token": "drop-token"}}})
        response = Mock(status_code=200)
        response.json.return_value = {"entries": [
            {".tag":"file","id":"id:file1","name":"notes.txt","path_display":"/notes.txt","size":12,
             "server_modified":"2026-12-18T10:00:00Z"},
            {".tag":"folder","id":"id:folder1","name":"Docs","path_display":"/Docs"}],
            "has_more":True,"cursor":"cursor-value"}
        with patch("httpx.post", return_value=response) as post:
            result = sc.list_dropbox_files(self.directory, 25)
        self.assertTrue(result["success"])
        self.assertEqual(result["files"][0]["name"], "notes.txt")
        self.assertFalse(result["files"][0]["is_folder"])
        self.assertTrue(result["files"][1]["is_folder"])
        self.assertTrue(result["has_more"])
        self.assertEqual(post.call_args.kwargs["json"]["limit"], 25)
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer drop-token")

    def test_dropbox_list_auth_validation_and_provider_error(self):
        with self.assertRaises(RuntimeError):
            sc.list_dropbox_files(self.directory)
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token":"private-token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_dropbox_files(self.directory, size)
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.list_dropbox_files(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        self.assertNotIn("private-token", json.dumps(result))

    def test_dropbox_upload_validates_utf8_and_uses_add_mode(self):
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token":"drop-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id":"id:new","name":"notes.txt","size":9,"path_display":"/notes.txt"}
            result = sc.upload_dropbox_text_file(self.directory, {"name":" notes.txt ","content":"नमस्कार"})
        self.assertTrue(result["success"])
        self.assertEqual(result["file"]["id"], "id:new")
        self.assertEqual(post.call_args.kwargs["content"], "नमस्कार".encode("utf-8"))
        self.assertEqual(json.loads(post.call_args.kwargs["headers"]["Dropbox-API-Arg"])["mode"], "add")
        for payload in ({"name":"../secret.txt","content":"x"},{"name":"bad/name","content":"x"},
                        {"name":"bad\\\\name","content":"x"},{"name":"a.txt","content":""},
                        {"name":"a.txt","content":"x"*1_000_001}):
            with self.assertRaises(ValueError):
                sc.upload_dropbox_text_file(self.directory, payload)

    def test_dropbox_routes_list_and_upload(self):
        handler = Handler("/v1/connectors/dropbox/files?max_results=12")
        expected = {"success":True,"files":[]}
        with patch.object(sc,"list_dropbox_files",return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"12")
        handler = Handler("/v1/connectors/dropbox/upload",method="POST",
            body=json.dumps({"name":"a.txt","content":"x"}).encode())
        with patch.object(sc,"upload_dropbox_text_file",return_value={"success":True}) as upload:
            self.assertTrue(sc.handle_request(handler,"POST",self.directory))
        upload.assert_called_once_with(self.directory,{"name":"a.txt","content":"x"})
    def test_notion_lists_shared_pages_read_only(self):
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "notion-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"results": [
                {"object":"page","id":"page-1","url":"https://www.notion.so/page-1",
                 "properties":{"Name":{"type":"title","title":[{"plain_text":"Project notes"}]}},
                 "last_edited_time":"2026-12-18T10:00:00Z","parent":{"type":"workspace"}}],
                 "has_more":True,"next_cursor":"cursor"}
            result = sc.list_notion_pages(self.directory, 20, "project")
        self.assertTrue(result["success"])
        self.assertEqual(result["pages"][0]["title"], "Project notes")
        self.assertEqual(post.call_args.args[0], "https://api.notion.com/v1/search")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer notion-token")
        self.assertEqual(post.call_args.kwargs["json"]["query"], "project")
        self.assertTrue(result["has_more"])

    def test_notion_page_listing_requires_auth_validates_and_handles_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_notion_pages(self.directory)
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_notion_pages(self.directory, size)
        with self.assertRaises(ValueError):
            sc.list_notion_pages(self.directory, 10, "x" * 201)
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.list_notion_pages(self.directory)
        self.assertFalse(result["success"])

    def test_notion_pages_route(self):
        handler = Handler("/v1/connectors/notion/pages?max_results=12&query=notes")
        with patch.object(sc, "list_notion_pages", return_value={"success": True, "pages": []}) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "12", "notes")


    def test_notion_lists_shared_pages_read_only(self):
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "notion-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"results": [
                {"object":"page","id":"page-1","url":"https://www.notion.so/page-1",
                 "properties":{"Name":{"type":"title","title":[{"plain_text":"Project notes"}]}},
                 "last_edited_time":"2026-12-18T10:00:00Z","parent":{"type":"workspace"}}],
                 "has_more":True,"next_cursor":"cursor"}
            result = sc.list_notion_pages(self.directory, 20, "project")
        self.assertTrue(result["success"])
        self.assertEqual(result["pages"][0]["title"], "Project notes")
        self.assertEqual(post.call_args.args[0], "https://api.notion.com/v1/search")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer notion-token")
        self.assertEqual(post.call_args.kwargs["json"]["query"], "project")
        self.assertTrue(result["has_more"])

    def test_notion_page_listing_requires_auth_validates_and_handles_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_notion_pages(self.directory)
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_notion_pages(self.directory, size)
        with self.assertRaises(ValueError):
            sc.list_notion_pages(self.directory, 10, "x" * 201)
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.list_notion_pages(self.directory)
        self.assertFalse(result["success"])

    def test_notion_pages_route(self):
        handler = Handler("/v1/connectors/notion/pages?max_results=12&query=notes")
        with patch.object(sc, "list_notion_pages", return_value={"success": True, "pages": []}) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "12", "notes")



    def test_trello_lists_boards_with_signed_read_only_request_and_search(self):
        sc._write(self.directory, {"service_connectors": {"trello": {
            "access_token":"access-token","access_token_secret":"access-secret"}}})
        response=Mock(status_code=200)
        response.json.return_value=[
            {"id":"12345678abcdef01","name":"SHIVAM Roadmap","url":"https://trello.com/b/abc","closed":False},
            {"id":"87654321abcdef01","name":"Archive","url":"https://trello.com/b/old","closed":False}]
        with patch.dict(os.environ,{"TRELLO_API_KEY":"trello-key","TRELLO_API_SECRET":"trello-secret"}):
            with patch("httpx.get",return_value=response) as get:
                result=sc.list_trello_boards(self.directory,50,"roadmap")
        self.assertTrue(result["success"])
        self.assertEqual([x["name"] for x in result["boards"]],["SHIVAM Roadmap"])
        self.assertTrue(get.call_args.kwargs["headers"]["Authorization"].startswith("OAuth "))
        self.assertIn("filter=open",get.call_args.args[0])

    def test_trello_lists_cards_validates_board_id_and_filters_text(self):
        sc._write(self.directory, {"service_connectors": {"trello": {
            "access_token":"access-token","access_token_secret":"access-secret"}}})
        response=Mock(status_code=200)
        response.json.return_value=[
            {"id":"card1","name":"Wake word","desc":"Offline model","url":"https://trello.com/c/1","idList":"list1"},
            {"id":"card2","name":"UI","desc":"Panels","url":"https://trello.com/c/2","idList":"list2"}]
        with patch.dict(os.environ,{"TRELLO_API_KEY":"trello-key","TRELLO_API_SECRET":"trello-secret"}):
            with patch("httpx.get",return_value=response):
                result=sc.list_trello_cards(self.directory,"12345678abcdef01",100,"offline")
        self.assertTrue(result["success"])
        self.assertEqual([x["name"] for x in result["cards"]],["Wake word"])
        with self.assertRaises(ValueError):
            sc.list_trello_cards(self.directory,"bad/id")
        with self.assertRaises(ValueError):
            sc.list_trello_cards(self.directory,"12345678abcdef01",101)

    def test_trello_boards_and_cards_routes(self):
        handler=Handler("/v1/connectors/trello/boards?query=demo")
        with patch.object(sc,"list_trello_boards",return_value={"success":True,"boards":[]} ) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"50","demo")
        handler=Handler("/v1/connectors/trello/cards?board_id=12345678abcdef01")
        with patch.object(sc,"list_trello_cards",return_value={"success":True,"cards":[]} ) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"12345678abcdef01","100","")

    def test_trello_provider_errors_and_payload_shapes_are_normalized(self):
        import httpx
        sc._write(self.directory, {"service_connectors": {"trello": {
            "access_token":"access-token","access_token_secret":"access-secret"}}})
        with patch.dict(os.environ, {"TRELLO_API_SECRET":"trello-secret"}):
            with patch("httpx.get", side_effect=httpx.ConnectError("offline")):
                result=sc.list_trello_boards(self.directory)
            self.assertFalse(result["success"])
            self.assertEqual(result["status_code"], 502)
            response=Mock(status_code=200)
            response.json.return_value={"unexpected":"object"}
            with patch("httpx.get", return_value=response):
                result=sc.list_trello_cards(self.directory,"12345678abcdef01")
            self.assertFalse(result["success"])
            response.json.side_effect=ValueError("invalid json")
            with patch("httpx.get", return_value=response):
                result=sc.list_trello_boards(self.directory)
            self.assertFalse(result["success"])

    def test_trello_card_search_uses_real_newline_and_validates_items(self):
        sc._write(self.directory, {"service_connectors": {"trello": {
            "access_token":"access-token","access_token_secret":"access-secret"}}})
        response=Mock(status_code=200)
        response.json.return_value=[
            {"id":"card1","name":"Unrelated","desc":"other"},
            {"id":"card2","name":"Plan","desc":"offline\nmodel"},
            {"id":None,"name":"invalid","desc":"offline"}]
        with patch.dict(os.environ, {"TRELLO_API_SECRET":"trello-secret"}):
            with patch("httpx.get", return_value=response):
                result=sc.list_trello_cards(self.directory,"12345678abcdef01",100,"offline\nmodel")
        self.assertTrue(result["success"])
        self.assertEqual([card["id"] for card in result["cards"]],["card2"])

    def test_trello_connection_uses_signed_oauth1_request(self):
        sc._write(self.directory, {"service_connectors": {"trello": {
            "access_token": "access-token", "access_token_secret": "access-secret"}}})
        with patch.dict(os.environ, {"TRELLO_API_KEY": "trello-key", "TRELLO_API_SECRET": "trello-secret"}):
            with patch("httpx.get") as get:
                get.return_value.status_code = 200
                get.return_value.json.return_value = {"id": "member-id", "username": "shivam"}
                result = sc.test_connection(self.directory, "trello")
        self.assertTrue(result["success"])
        self.assertEqual(result["account"]["username"], "shivam")
        self.assertTrue(get.call_args.kwargs["headers"]["Authorization"].startswith("OAuth "))


    def test_onedrive_lists_bounded_root_file_metadata(self):
        sc._write(self.directory, {"service_connectors": {"microsoft_onedrive": {"access_token": "drive-token"}}})
        response = Mock(status_code=200)
        response.json.return_value = {"value": [
            {"id":"f1","name":"notes.txt","size":12,"file":{"mimeType":"text/plain"},
             "lastModifiedDateTime":"2026-12-18T10:00:00Z","webUrl":"https://drive.example/f1"},
            {"id":"d1","name":"Docs","size":0,"folder":{"childCount":2}}], "@odata.nextLink":"https://graph.microsoft.com/next"}
        with patch("httpx.get", return_value=response) as get:
            result = sc.list_onedrive_files(self.directory, 20)
        self.assertTrue(result["success"])
        self.assertEqual(result["files"][0]["name"], "notes.txt")
        self.assertFalse(result["files"][0]["is_folder"])
        self.assertTrue(result["files"][1]["is_folder"])
        self.assertEqual(result["next_link"], "https://graph.microsoft.com/next")
        self.assertEqual(get.call_args.kwargs["params"]["$top"], 20)
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer drive-token")

    def test_onedrive_list_requires_auth_validates_limit_and_hides_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_onedrive_files(self.directory)
        sc._write(self.directory, {"service_connectors": {"microsoft_onedrive": {"access_token":"secret-drive-token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_onedrive_files(self.directory, size)
        with patch("httpx.get") as get:
            get.return_value.status_code = 403
            result = sc.list_onedrive_files(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        self.assertNotIn("secret-drive-token", json.dumps(result))

    def test_onedrive_text_upload_validates_and_sends_utf8_content(self):
        sc._write(self.directory, {"service_connectors": {"microsoft_onedrive": {"access_token":"drive-token"}}})
        with patch("httpx.put") as put:
            put.return_value.status_code = 201
            put.return_value.json.return_value = {"id":"new-file","name":"notes.txt","size":8,"webUrl":"https://drive.example/new-file"}
            result = sc.upload_onedrive_text_file(self.directory, {"name":" notes.txt ","content":"नमस्कार"})
        self.assertTrue(result["success"])
        self.assertEqual(result["file"]["id"], "new-file")
        self.assertEqual(put.call_args.kwargs["content"], "नमस्कार".encode("utf-8"))
        self.assertIn("notes.txt", put.call_args.args[0])
        for payload in ({"name":"../secret.txt","content":"x"}, {"name":"a.txt","content":""},
                        {"name":"a.txt","content":"x"*1_000_001}, {"name":"bad/name","content":"x"}):
            with self.assertRaises(ValueError):
                sc.upload_onedrive_text_file(self.directory, payload)

    def test_onedrive_routes_list_and_upload(self):
        handler = Handler("/v1/connectors/microsoft_onedrive/files?max_results=12")
        expected = {"success":True,"files":[]}
        with patch.object(sc,"list_onedrive_files",return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"12")
        handler = Handler("/v1/connectors/microsoft_onedrive/upload",method="POST",body=json.dumps({"name":"a.txt","content":"x"}).encode())
        expected = {"success":True,"file":{"id":"1"}}
        with patch.object(sc,"upload_onedrive_text_file",return_value=expected) as upload:
            self.assertTrue(sc.handle_request(handler,"POST",self.directory))
        self.assertEqual(handler.payload,expected)
        upload.assert_called_once_with(self.directory,{"name":"a.txt","content":"x"})


    def test_dropbox_lists_root_metadata_with_bounded_limit(self):
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token": "drop-token"}}})
        response = Mock(status_code=200)
        response.json.return_value = {"entries": [
            {".tag":"file","id":"id:file1","name":"notes.txt","path_display":"/notes.txt","size":12,
             "server_modified":"2026-12-18T10:00:00Z"},
            {".tag":"folder","id":"id:folder1","name":"Docs","path_display":"/Docs"}],
            "has_more":True,"cursor":"cursor-value"}
        with patch("httpx.post", return_value=response) as post:
            result = sc.list_dropbox_files(self.directory, 25)
        self.assertTrue(result["success"])
        self.assertEqual(result["files"][0]["name"], "notes.txt")
        self.assertFalse(result["files"][0]["is_folder"])
        self.assertTrue(result["files"][1]["is_folder"])
        self.assertTrue(result["has_more"])
        self.assertEqual(post.call_args.kwargs["json"]["limit"], 25)
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer drop-token")

    def test_dropbox_list_auth_validation_and_provider_error(self):
        with self.assertRaises(RuntimeError):
            sc.list_dropbox_files(self.directory)
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token":"private-token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_dropbox_files(self.directory, size)
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.list_dropbox_files(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 403)
        self.assertNotIn("private-token", json.dumps(result))

    def test_dropbox_upload_validates_utf8_and_uses_add_mode(self):
        sc._write(self.directory, {"service_connectors": {"dropbox": {"access_token":"drop-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"id":"id:new","name":"notes.txt","size":9,"path_display":"/notes.txt"}
            result = sc.upload_dropbox_text_file(self.directory, {"name":" notes.txt ","content":"नमस्कार"})
        self.assertTrue(result["success"])
        self.assertEqual(result["file"]["id"], "id:new")
        self.assertEqual(post.call_args.kwargs["content"], "नमस्कार".encode("utf-8"))
        self.assertEqual(json.loads(post.call_args.kwargs["headers"]["Dropbox-API-Arg"])["mode"], "add")
        for payload in ({"name":"../secret.txt","content":"x"},{"name":"bad/name","content":"x"},
                        {"name":"bad\\\\name","content":"x"},{"name":"a.txt","content":""},
                        {"name":"a.txt","content":"x"*1_000_001}):
            with self.assertRaises(ValueError):
                sc.upload_dropbox_text_file(self.directory, payload)

    def test_dropbox_routes_list_and_upload(self):
        handler = Handler("/v1/connectors/dropbox/files?max_results=12")
        expected = {"success":True,"files":[]}
        with patch.object(sc,"list_dropbox_files",return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"12")
        handler = Handler("/v1/connectors/dropbox/upload",method="POST",
            body=json.dumps({"name":"a.txt","content":"x"}).encode())
        with patch.object(sc,"upload_dropbox_text_file",return_value={"success":True}) as upload:
            self.assertTrue(sc.handle_request(handler,"POST",self.directory))
        upload.assert_called_once_with(self.directory,{"name":"a.txt","content":"x"})
    def test_notion_lists_shared_pages_read_only(self):
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "notion-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"results": [
                {"object":"page","id":"page-1","url":"https://www.notion.so/page-1",
                 "properties":{"Name":{"type":"title","title":[{"plain_text":"Project notes"}]}},
                 "last_edited_time":"2026-12-18T10:00:00Z","parent":{"type":"workspace"}}],
                 "has_more":True,"next_cursor":"cursor"}
            result = sc.list_notion_pages(self.directory, 20, "project")
        self.assertTrue(result["success"])
        self.assertEqual(result["pages"][0]["title"], "Project notes")
        self.assertEqual(post.call_args.args[0], "https://api.notion.com/v1/search")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer notion-token")
        self.assertEqual(post.call_args.kwargs["json"]["query"], "project")
        self.assertTrue(result["has_more"])

    def test_notion_page_listing_requires_auth_validates_and_handles_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_notion_pages(self.directory)
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_notion_pages(self.directory, size)
        with self.assertRaises(ValueError):
            sc.list_notion_pages(self.directory, 10, "x" * 201)
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.list_notion_pages(self.directory)
        self.assertFalse(result["success"])

    def test_notion_pages_route(self):
        handler = Handler("/v1/connectors/notion/pages?max_results=12&query=notes")
        with patch.object(sc, "list_notion_pages", return_value={"success": True, "pages": []}) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "12", "notes")


    def test_notion_lists_shared_pages_read_only(self):
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "notion-token"}}})
        with patch("httpx.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"results": [
                {"object":"page","id":"page-1","url":"https://www.notion.so/page-1",
                 "properties":{"Name":{"type":"title","title":[{"plain_text":"Project notes"}]}},
                 "last_edited_time":"2026-12-18T10:00:00Z","parent":{"type":"workspace"}}],
                 "has_more":True,"next_cursor":"cursor"}
            result = sc.list_notion_pages(self.directory, 20, "project")
        self.assertTrue(result["success"])
        self.assertEqual(result["pages"][0]["title"], "Project notes")
        self.assertEqual(post.call_args.args[0], "https://api.notion.com/v1/search")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer notion-token")
        self.assertEqual(post.call_args.kwargs["json"]["query"], "project")
        self.assertTrue(result["has_more"])

    def test_notion_page_listing_requires_auth_validates_and_handles_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_notion_pages(self.directory)
        sc._write(self.directory, {"service_connectors": {"notion": {"access_token": "token"}}})
        for size in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_notion_pages(self.directory, size)
        with self.assertRaises(ValueError):
            sc.list_notion_pages(self.directory, 10, "x" * 201)
        with patch("httpx.post") as post:
            post.return_value.status_code = 403
            result = sc.list_notion_pages(self.directory)
        self.assertFalse(result["success"])

    def test_notion_pages_route(self):
        handler = Handler("/v1/connectors/notion/pages?max_results=12&query=notes")
        with patch.object(sc, "list_notion_pages", return_value={"success": True, "pages": []}) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        self.assertEqual(handler.status, 200)
        listing.assert_called_once_with(self.directory, "12", "notes")



if __name__ == "__main__":
    unittest.main()


    def test_asana_lists_user_tasks_from_first_workspace(self):
        sc._write(self.directory, {"service_connectors": {"asana": {"access_token": "asana-token"}}})
        user = Mock(status_code=200)
        user.json.return_value = {"data": {"workspaces": [{"gid":"workspace-1","name":"Personal"}]}}
        tasks = Mock(status_code=200)
        tasks.json.return_value = {"data": [{"gid":"task-1","name":"Pay bill","notes":"Electricity",
            "due_on":"2026-12-20","completed":False,"permalink_url":"https://app.asana.com/0/1/2"}]}
        with patch("httpx.get", side_effect=[user,tasks]) as get:
            result = sc.list_asana_tasks(self.directory, 25)
        self.assertTrue(result["success"])
        self.assertEqual(result["workspace"]["id"], "workspace-1")
        self.assertEqual(result["tasks"][0]["title"], "Pay bill")
        self.assertEqual(get.call_args_list[1].kwargs["params"]["workspace"], "workspace-1")
        self.assertEqual(get.call_args_list[1].kwargs["headers"]["Authorization"], "Bearer asana-token")

    def test_asana_task_auth_validation_and_provider_errors(self):
        with self.assertRaises(RuntimeError):
            sc.list_asana_tasks(self.directory)
        sc._write(self.directory, {"service_connectors": {"asana": {"access_token":"asana-token"}}})
        for limit in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                sc.list_asana_tasks(self.directory, limit)
        failed = Mock(status_code=401)
        with patch("httpx.get", return_value=failed):
            result = sc.list_asana_tasks(self.directory)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 401)
        self.assertNotIn("asana-token", json.dumps(result))

    def test_asana_create_task_validates_and_posts_to_workspace(self):
        sc._write(self.directory, {"service_connectors": {"asana": {"access_token":"asana-token"}}})
        user = Mock(status_code=200)
        user.json.return_value = {"data": {"workspaces": [{"gid":"workspace-1","name":"Personal"}]}}
        created = Mock(status_code=201)
        created.json.return_value = {"data":{"gid":"task-2","name":"Call bank","notes":"Today",
            "due_on":"2026-12-20","completed":False,"permalink_url":"https://app.asana.com/0/1/3"}}
        with patch("httpx.get", return_value=user), patch("httpx.post", return_value=created) as post:
            result = sc.create_asana_task(self.directory, {"title":" Call bank ","notes":"Today","due_on":"2026-12-20"})
        self.assertTrue(result["success"])
        self.assertEqual(result["task"]["id"], "task-2")
        self.assertEqual(post.call_args.kwargs["json"]["data"]["workspace"], "workspace-1")
        self.assertEqual(post.call_args.kwargs["json"]["data"]["due_on"], "2026-12-20")
        for payload in ({"title":""},{"title":"x","due_on":"20-12-2026"},{"title":"x","notes":"n"*10001}):
            with self.assertRaises(ValueError):
                sc.create_asana_task(self.directory, payload)

    def test_asana_task_routes_list_and_create(self):
        handler = Handler("/v1/connectors/asana/tasks?max_results=20")
        expected = {"success":True,"tasks":[]}
        with patch.object(sc,"list_asana_tasks",return_value=expected) as listing:
            self.assertTrue(sc.handle_request(handler,"GET",self.directory))
        listing.assert_called_once_with(self.directory,"20")
        handler = Handler("/v1/connectors/asana/tasks",method="POST",
            body=json.dumps({"title":"A task"}).encode())
        with patch.object(sc,"create_asana_task",return_value={"success":True,"task":{"id":"1"}}) as create:
            self.assertTrue(sc.handle_request(handler,"POST",self.directory))
        create.assert_called_once_with(self.directory,{"title":"A task"})
