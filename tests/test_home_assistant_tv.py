import tempfile
import unittest
from unittest.mock import Mock, patch

import home_assistant_tv as ha
import service_connectors as sc


class HomeAssistantTvTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        sc._write(self.tmp.name, {"service_connectors": {"home_assistant": {
            "base_url": "http://192.168.1.50:8123", "token": "test-token"
        }}})

    def tearDown(self):
        self.tmp.cleanup()

    @patch("home_assistant_tv.httpx.request")
    def test_lists_only_media_player_entities(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [
            {"entity_id":"media_player.mi_tv","state":"on","attributes":{"friendly_name":"Mi TV","source_list":["YouTube"]}},
            {"entity_id":"light.living_room","state":"on","attributes":{}},
        ])
        result = ha.list_media_players(self.tmp.name)
        self.assertTrue(result["success"])
        self.assertEqual([x["entity_id"] for x in result["media_players"]], ["media_player.mi_tv"])
        self.assertEqual(request.call_args.args[1], "http://192.168.1.50:8123/api/states")
        self.assertFalse(request.call_args.kwargs["follow_redirects"])
        self.assertFalse(request.call_args.kwargs["trust_env"])

    @patch("home_assistant_tv.httpx.request")
    def test_turns_tv_on_using_selected_entity(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [])
        result = ha.control_media_player(self.tmp.name, {"entity_id":"media_player.mi_tv","action":"turn_on"})
        self.assertTrue(result["success"])
        self.assertEqual(request.call_args.args[1], "http://192.168.1.50:8123/api/services/media_player/turn_on")
        self.assertEqual(request.call_args.kwargs["json"], {"entity_id":"media_player.mi_tv"})

    @patch("home_assistant_tv.httpx.request")
    def test_volume_and_source_are_bounded(self, request):
        request.return_value = Mock(status_code=200, json=lambda: [])
        ha.control_media_player(self.tmp.name, {"entity_id":"media_player.mi_tv","action":"volume_set","volume_level":0.5})
        self.assertEqual(request.call_args.kwargs["json"]["volume_level"], 0.5)
        ha.control_media_player(self.tmp.name, {"entity_id":"media_player.mi_tv","action":"select_source","source":"YouTube"})
        self.assertEqual(request.call_args.kwargs["json"]["source"], "YouTube")

    def test_rejects_public_hostname_loopback_and_unsafe_ports(self):
        for url in ("https://attacker.example", "http://127.0.0.1:8123",
                    "http://169.254.169.254:8123", "http://192.168.1.50:8080",
                    "http://192.168.1.50:8123/path"):
            sc._write(self.tmp.name, {"service_connectors": {"home_assistant": {
                "base_url": url, "token": "secret"
            }}})
            with self.assertRaises(RuntimeError):
                ha.list_media_players(self.tmp.name)

    def test_rejects_invalid_entities_actions_and_volume(self):
        for payload in [
            {"entity_id":"light.room","action":"turn_on"},
            {"entity_id":"media_player.mi_tv","action":"delete"},
            {"entity_id":"media_player.mi_tv","action":"volume_set","volume_level":2},
            {"entity_id":"media_player.mi_tv","action":"select_source","source":"\n"},
        ]:
            with self.assertRaises(ValueError):
                ha.control_media_player(self.tmp.name, payload)

    @patch("home_assistant_tv.httpx.request")
    def test_rejects_malformed_states_payload(self, request):
        request.return_value = Mock(status_code=200, json=lambda: {"unexpected": []})
        result = ha.list_media_players(self.tmp.name)
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 502)

    def test_requires_saved_home_assistant_credentials(self):
        sc._write(self.tmp.name, {"service_connectors": {}})
        with self.assertRaises(RuntimeError):
            ha.list_media_players(self.tmp.name)


if __name__ == "__main__":
    unittest.main()
