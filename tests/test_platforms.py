import tempfile
import unittest
from pathlib import Path

from core.protector import protect_project


class PlatformDescriptorTests(unittest.TestCase):
    def test_descriptors_are_non_destructive(self):
        from platforms.android import AndroidPlatform
        from platforms.base import BasePlatform
        from platforms.dotnet import DotNetPlatform
        from platforms.electron import ElectronPlatform
        from platforms.installer import InstallerPlatform
        from platforms.ios import IOSPlatform
        from platforms.native import NativePlatform
        from platforms.web import WebPlatform

        classes = [WebPlatform, ElectronPlatform, AndroidPlatform, IOSPlatform,
                   DotNetPlatform, NativePlatform, InstallerPlatform]
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "app.js.map").write_text("{}")
            old_cwd = Path.cwd()
            try:
                import os
                os.chdir(project)
                for cls in classes:
                    descriptor = cls({"output": "./shielded"})
                    self.assertIsInstance(descriptor, BasePlatform)
                    self.assertIsInstance(descriptor.strip_free_wins(), list)
                    self.assertTrue(descriptor.obfuscate())
                    self.assertIsInstance(descriptor.generate_build_config(), dict)
            finally:
                import os
                os.chdir(old_cwd)
            self.assertTrue((project / "app.js.map").exists())
            self.assertFalse((project / "javascript-obfuscator.json").exists())
            self.assertFalse((project / "proguard-rules.pro").exists())
            self.assertFalse((project / "confuserex2.crproj").exists())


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
