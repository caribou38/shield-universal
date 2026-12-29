import tempfile
import unittest
from pathlib import Path

from listener import server


class ListenerTests(unittest.TestCase):
    def test_hit_is_stored_as_hash_not_plain_token(self):
        with tempfile.TemporaryDirectory() as root:
            old_file, old_webhook = server.HITS_FILE, server.WEBHOOK_URL
            server.HITS_FILE = Path(root) / "hits.json"
            server.WEBHOOK_URL = ""
            server._recent.clear()
            try:
                hit = server.record_hit({"token_id": "ht-test", "shape": "generic", "token": "not-a-real-secret"}, "127.0.0.1", "test")
                stored = server.HITS_FILE.read_text(encoding="utf-8")
                self.assertNotIn("not-a-real-secret", stored)
                self.assertEqual(hit["token_id"], "ht-test")
                self.assertEqual(len(server.load_hits()), 1)
            finally:
                server.HITS_FILE, server.WEBHOOK_URL = old_file, old_webhook
                server._recent.clear()

    def test_rate_limit_and_recent_pruning(self):
        import time

        with tempfile.TemporaryDirectory() as root:
            old_file, old_webhook = server.HITS_FILE, server.WEBHOOK_URL
            server.HITS_FILE = Path(root) / "hits.json"
            server.WEBHOOK_URL = ""
            server._recent.clear()
            try:
                server.record_hit({"token_id": "ht-1", "token": "x"}, "203.0.113.1", "test")
                with self.assertRaises(ValueError):
                    server.record_hit({"token_id": "ht-2", "token": "x"}, "203.0.113.1", "test")
                server._recent["198.51.100.9"] = time.monotonic() - 3600
                server.record_hit({"token_id": "ht-3", "token": "x"}, "203.0.113.2", "test")
                self.assertNotIn("198.51.100.9", server._recent)
            finally:
                server.HITS_FILE, server.WEBHOOK_URL = old_file, old_webhook
                server._recent.clear()

    def test_dashboard_does_not_use_inner_html_for_hits(self):
        page = (Path(__file__).resolve().parent.parent / "listener" / "static" / "dashboard.html").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", page)
        self.assertIn("textContent", page)

    def test_empty_admin_token_never_authorizes(self):
        import types

        fake = types.SimpleNamespace(headers={})
        old = server.ADMIN_TOKEN
        try:
            server.ADMIN_TOKEN = ""
            self.assertFalse(server.Handler.authorized(fake))
        finally:
            server.ADMIN_TOKEN = old


if __name__ == "__main__":
    unittest.main()
