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


if __name__ == "__main__":
    unittest.main()
