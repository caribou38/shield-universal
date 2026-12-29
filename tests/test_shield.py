import json
import tempfile
import unittest
from pathlib import Path

from core.detector import detect_project
from core.protector import protect_project
from core.string_encryptor import encrypt_strings_for


class ShieldTests(unittest.TestCase):
    def test_detect_nested_android(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "app" / "src" / "main"
            folder.mkdir(parents=True)
            (folder / "AndroidManifest.xml").write_text("<manifest/>")
            self.assertIn("android", [item[0] for item in detect_project(root)])

    def test_web_copy_is_isolated_and_private_files_stay_out(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            secret = "sk_" + "live_" + "abcdefghijklmnopqrstuvwx"
            (project / "app.ts").write_text(f'const api = "{secret}";\n')
            (project / "old.js.map").write_text("debug")
            (project / ".env").write_text("TOKEN=secret")
            (project / "node_modules").mkdir()
            (project / "node_modules" / "x.js").write_text("ignored")
            shield_tree = project / "shield-universal"
            shield_tree.mkdir()
            (shield_tree / "internal.py").write_text("private tool")
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "seed": 3, "decoy_count": 4, "honeytoken_count": 2,
                      "steps": {"string_encryption": True}}
            self.assertTrue(protect_project(config, project))
            output = project / "shielded"
            self.assertFalse((output / "shield-universal").exists())
            self.assertFalse((output / "node_modules").exists())
            self.assertFalse((output / ".env").exists())
            self.assertFalse((output / "old.js.map").exists())
            self.assertTrue((output / "shield_decoys" / "index.ts").exists())
            self.assertTrue((output / "shield_protection.ts").exists())
            self.assertIn("shieldDec(", (output / "app.ts").read_text())
            self.assertTrue((project / "honeytokens.json").exists())
            self.assertFalse((output / "honeytokens.json").exists())
            self.assertTrue((project / "watermark-builds.json").exists())
            self.assertFalse((output / "watermark-builds.json").exists())
            self.assertNotIn(secret, (output / "app.ts").read_text())
            from core.protector import verify_output
            self.assertEqual(verify_output(output), [])

    def test_second_protection_cleans_old_output(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 2, "honeytoken_count": 1, "steps": {"watermark": False}}
            self.assertTrue(protect_project(config, project))
            stale = project / "shielded" / "stale.txt"
            stale.write_text("old")
            self.assertTrue(protect_project(config, project))
            self.assertFalse(stale.exists())

    def test_public_urls_are_not_rewritten(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "app.ts").write_text('const docs = "https://example.com/docs";\n')
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 2, "honeytoken_count": 1,
                      "steps": {"string_encryption": True, "watermark": False}}
            self.assertTrue(protect_project(config, project))
            self.assertIn("https://example.com/docs", (project / "shielded" / "app.ts").read_text())

    def test_electron_dependency_is_detected(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "package.json").write_text(json.dumps({"devDependencies": {"electron": "1.0.0"}}))
            self.assertIn("electron", [item[0] for item in detect_project(root)])

    def test_verify_detects_private_leak(self):
        from core.protector import verify_output
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            (output / "honeytokens.json").write_text("[]")
            self.assertTrue(any("honeytokens" in item for item in verify_output(output)))

    def test_snippet_for_unknown_language_raises(self):
        with self.assertRaises(ValueError):
            encrypt_strings_for("cobol", ["x"])


if __name__ == "__main__":
    unittest.main()
