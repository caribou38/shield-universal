import tempfile
import unittest
from pathlib import Path

from core.protector import protect_project


class PlatformGenerationTests(unittest.TestCase):
    def test_all_platform_generators_finish(self):
        cases = {
            "android": ("build.gradle", "plugins {}\n"),
            "ios": ("Package.swift", "// swift package\n"),
            "dotnet": ("app.csproj", "<Project />\n"),
            "electron": ("electron-builder.json", "{}\n"),
            "native": ("CMakeLists.txt", "cmake_minimum_required(VERSION 3.20)\n"),
            "installer": ("setup.iss", "[Setup]\n"),
        }
        for platform, (marker, content) in cases.items():
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as root:
                project = Path(root)
                (project / marker).write_text(content)
                config = {"platform": platform, "output": "./shielded", "clean": True,
                          "decoy_count": 2, "honeytoken_count": 1,
                          "steps": {"watermark": False, "string_encryption": False}}
                self.assertTrue(protect_project(config, project))
                self.assertTrue((project / "shielded" / "shield-report.md").exists())
                report = (project / "shielded" / "shield-report.md").read_text(encoding="utf-8")
                self.assertIn("## Copy statistics", report)
                self.assertIn("## Audit", report)
                staged = {
                    "android": "proguard-rules.pro",
                    "dotnet": "confuserex2.crproj",
                    "electron": "javascript-obfuscator.json",
                }.get(platform)
                if staged:
                    self.assertTrue((project / "shielded" / staged).exists(), staged)

    def test_rust_and_go_native_language_selection(self):
        for marker in ("Cargo.toml", "go.mod"):
            with self.subTest(marker=marker), tempfile.TemporaryDirectory() as root:
                project = Path(root)
                (project / marker).write_text("")
                config = {"platform": "native", "output": "./shielded", "clean": True,
                          "decoy_count": 2, "honeytoken_count": 1,
                          "steps": {"watermark": False, "string_encryption": False}}
                self.assertTrue(protect_project(config, project))
                self.assertTrue((project / "shielded" / "shield_decoys").exists())


if __name__ == "__main__":
    unittest.main()
