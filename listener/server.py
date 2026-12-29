#!/usr/bin/env python3
"""Listener HTTP autonome pour les signalements explicites de honeytokens."""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = os.getenv("LISTENER_HOST", "127.0.0.1")
PORT = int(os.getenv("LISTENER_PORT", "8080"))
HITS_FILE = Path(os.getenv("HITS_FILE", "hits.json"))
_env_token = (os.getenv("LISTENER_ADMIN_TOKEN") or "").strip()
# An explicitly empty token must never mean "no authentication": generate one.
ADMIN_TOKEN = _env_token or secrets.token_urlsafe(24)
TOKEN_WAS_GENERATED = not _env_token
WEBHOOK_URL = os.getenv("HONEYTOKEN_WEBHOOK", "")
MAX_BODY = 16_384
_recent = {}
_recent_lock = threading.Lock()
_hits_lock = threading.Lock()
RATE_PRUNE_AFTER_SECONDS = 60


def load_hits():
    try:
        return json.loads(HITS_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []


def record_hit(payload, ip, user_agent):
    now = time.monotonic()
    with _recent_lock:
        # Keep the rate-limit map bounded even under many distinct IPs.
        stale = [key for key, ts in _recent.items() if now - ts > RATE_PRUNE_AFTER_SECONDS]
        for key in stale:
            del _recent[key]
        if now - _recent.get(ip, 0) < 1:
            raise ValueError("rate limited")
        _recent[ip] = now
    token = str(payload.get("token", ""))[:512]
    hit = {
        "token_id": str(payload.get("token_id", "unknown"))[:64],
        "shape": str(payload.get("shape", "generic"))[:32],
        "token_sha256": hashlib.sha256(token.encode()).hexdigest() if token else None,
        "ip": ip,
        "user_agent": user_agent[:256],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with _hits_lock:
        hits = (load_hits() + [hit])[-10_000:]
        temporary = HITS_FILE.with_suffix(".tmp")
        temporary.write_text(json.dumps(hits, indent=2), encoding="utf-8")
        temporary.replace(HITS_FILE)
    if WEBHOOK_URL:
        body = json.dumps({"text": f"Shield: honeytoken {hit['token_id']} ({hit['shape']}) depuis {ip}"}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request(WEBHOOK_URL, body, {"Content-Type": "application/json"}), timeout=5).read()
        except OSError:
            pass
    return hit


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, value):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if not ADMIN_TOKEN:
            return False
        supplied = (self.headers.get("X-Admin-Token", "") or "").encode("utf-8", "ignore")
        return hmac.compare_digest(supplied, ADMIN_TOKEN.encode("utf-8"))

    def do_POST(self):
        if self.path != "/api/hit":
            return self.reply(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise ValueError("invalid body size")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("invalid payload")
            hit = record_hit(payload, self.client_address[0], self.headers.get("User-Agent", ""))
            self.reply(202, {"status": "recorded", "id": hit["token_id"]})
        except (ValueError, json.JSONDecodeError) as error:
            self.reply(400, {"error": str(error)})

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"status": "ok"})
        if self.path == "/dashboard":
            page = Path(__file__).parent / "static" / "dashboard.html"
            try:
                body = page.read_bytes()
            except OSError:
                return self.reply(404, {"error": "dashboard not found"})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if not self.authorized():
            return self.reply(401, {"error": "unauthorized"})
        hits = load_hits()
        if self.path == "/api/hits":
            return self.reply(200, {"hits": hits[-100:], "count": len(hits)})
        if self.path == "/api/stats":
            return self.reply(200, {"total": len(hits), "unique_ips": len({hit["ip"] for hit in hits})})
        self.reply(404, {"error": "not found"})

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    if TOKEN_WAS_GENERATED:
        print(f"shield-listener: http://{HOST}:{PORT} ; generated admin token: {ADMIN_TOKEN}")
    else:
        print(f"shield-listener: http://{HOST}:{PORT} ; admin token: configured")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
