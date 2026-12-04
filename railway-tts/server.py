#!/usr/bin/env python3
"""Minimal, isolated ElevenLabs TTS proxy for SHIVAM. No personal data is stored."""
import json
import os
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8080"))
VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "sY45IbgHsqwL3lqU9fLk")
MAX_TEXT_LENGTH = 1200
RATE_WINDOW_SECONDS = 60
RATE_LIMIT = 20
_requests = {}


class Handler(BaseHTTPRequestHandler):
    server_version = "SHIVAM-TTS/1.0"

    def send_bytes(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", os.environ.get("ALLOWED_ORIGIN", "*"))
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS, GET")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_bytes(204, "text/plain; charset=utf-8", b"")

    def do_GET(self):
        if self.path.rstrip("/") == "/health":
            body = json.dumps({"status": "online", "service": "SHIVAM TTS"}).encode()
            self.send_bytes(200, "application/json; charset=utf-8", body)
        else:
            self.send_bytes(404, "application/json", b'{"error":"not_found"}')

    def do_POST(self):
        if self.path.rstrip("/") != "/v1/speech/synthesize":
            self.send_bytes(404, "application/json", b'{"error":"not_found"}')
            return

        expected = os.environ.get("TTS_PROXY_TOKEN", "")
        supplied = self.headers.get("Authorization", "")
        if not expected or supplied != "Bearer " + expected:
            self.send_bytes(401, "application/json", b'{"error":"unauthorized"}')
            return

        now = time.time()
        ip = self.client_address[0]
        recent = [stamp for stamp in _requests.get(ip, []) if now - stamp < RATE_WINDOW_SECONDS]
        if len(recent) >= RATE_LIMIT:
            self.send_bytes(429, "application/json", b'{"error":"rate_limited"}')
            return
        recent.append(now)
        _requests[ip] = recent

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 16000:
                raise ValueError("invalid_request_size")
            payload = json.loads(self.rfile.read(length))
            text = str(payload.get("text", "")).strip()
            if not text or len(text) > MAX_TEXT_LENGTH:
                raise ValueError("text_must_be_1_to_1200_characters")
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            body = json.dumps({"error": str(exc)}).encode()
            self.send_bytes(400, "application/json; charset=utf-8", body)
            return

        api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
        if not api_key:
            self.send_bytes(503, "application/json", b'{"error":"tts_not_configured"}')
            return

        request_body = json.dumps({
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.8}
        }).encode()
        request = urllib.request.Request(
            "https://api.elevenlabs.io/v1/text-to-speech/" + VOICE_ID + "?output_format=mp3_44100_128",
            data=request_body,
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                audio = response.read()
            self.send_bytes(200, "audio/mpeg", audio)
        except urllib.error.HTTPError as exc:
            # Never return upstream headers or secrets to the client.
            self.send_bytes(502, "application/json", b'{"error":"voice_provider_error","status":' + str(exc.code).encode() + b'}')
        except Exception:
            self.send_bytes(502, "application/json", b'{"error":"voice_provider_unavailable"}')

    def log_message(self, fmt, *args):
        # Avoid logging spoken text or authorization headers.
        print("%s - %s" % (self.client_address[0], fmt % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("SHIVAM TTS listening on %s:%s" % (HOST, PORT), flush=True)
    server.serve_forever()
