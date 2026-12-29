import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from core.anti_tamper import generate_anti_tamper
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
                shielded = project / "shielded"
                self.assertTrue((shielded / "shield_decoys").exists())
                if marker == "Cargo.toml":
                    runtime = shielded / "shield_protection.rs"
                    self.assertTrue(runtime.exists())
                    self.assertIn("shield_environment_signals", runtime.read_text(encoding="utf-8"))
                else:
                    runtime = shielded / "shield_artifacts" / "shield_protection.go"
                    self.assertTrue(runtime.exists())
                    text = runtime.read_text(encoding="utf-8")
                    self.assertIn("package shieldartifacts", text)
                    self.assertIn("func EnvironmentSignals()", text)

    def test_rust_runtime_snippet_compiles(self):
        rustc = shutil.which("rustc")
        if not rustc:
            self.skipTest("rustc not available")
        with tempfile.TemporaryDirectory() as root:
            src = Path(root) / "main.rs"
            src.write_text(
                generate_anti_tamper("native", "rust")
                + '\nfn main() { println!("{}", shield_environment_signals().len()); }\n',
                encoding="utf-8",
            )
            exe = Path(root) / "prog"
            compile_run = subprocess.run([rustc, str(src), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(compile_run.returncode, 0, compile_run.stdout + compile_run.stderr)
            run = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
