import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.detector import detect_project
from core.executor import execute_obfuscator, execution_report_lines
from core.honeytokens import resolve_shapes
from core.measure import measure_dir, compare
from core.protector import protect_project
from core.string_encryptor import encrypt_strings_for

REPO_ROOT = Path(__file__).resolve().parent.parent
SHIELD_PY = REPO_ROOT / "shield.py"


def _install_fake_obfuscator(bin_dir: Path) -> None:
    """Create a fake javascript-obfuscator executable on disk (POSIX script + Windows .cmd)."""
    tool = bin_dir / "fake_obfuscator.py"
    tool.write_text(
        "import sys\n"
        "from pathlib import Path\n"
        "args = sys.argv[1:]\n"
        "src = Path(args[0])\n"
        "out = Path(args[args.index('--output') + 1])\n"
        "text = src.read_text(encoding='utf-8')\n"
        "out.write_text('/* obf */' + text.replace('hello', 'h'), encoding='utf-8')\n",
        encoding="utf-8",
    )
    python = sys.executable.replace('"', '')
    script = bin_dir / "javascript-obfuscator"
    script.write_text(f'#!/bin/sh\nexec "{python}" "{tool}" "$@"\n', encoding="utf-8")
    script.chmod(0o755)
    (bin_dir / "javascript-obfuscator.cmd").write_text(
        f'@"{python}" "{tool}" %*\n', encoding="utf-8"
    )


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
            (project / ".env.staging").write_text("TOKEN=staging-secret")
            (project / ".env.example").write_text("TOKEN=replace-me")
            (project / "key.pem").write_text("-----BEGIN " + "PRIVATE KEY-----")
            (project / "certs").mkdir()
            (project / "certs" / "id_rsa").write_text("private")
            (project / "certs" / "release.keystore").write_text("binary")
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
            self.assertFalse((output / ".env.staging").exists())
            self.assertTrue((output / ".env.example").exists())
            self.assertFalse((output / "key.pem").exists())
            self.assertFalse((output / "certs" / "id_rsa").exists())
            self.assertFalse((output / "certs" / "release.keystore").exists())
            self.assertFalse((output / "old.js.map").exists())
            self.assertIn("import { shieldDec } from \"./shield_strings\";", (output / "app.ts").read_text())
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

    def test_protect_plants_mixed_honeytoken_shapes(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 4,
                      "steps": {"watermark": False, "string_encryption": False}}
            self.assertTrue(protect_project(config, project))
            manifest = json.loads((project / "honeytokens.json").read_text(encoding="utf-8"))
            self.assertEqual(
                [record["shape"] for record in manifest],
                ["aws", "stripe-like", "jwt-like", "firebase"],
            )
            self.assertFalse((project / "shielded" / "honeytokens.json").exists())

    def test_protect_honours_single_honeytoken_shape(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 3, "honeytoken_shape": "generic",
                      "steps": {"watermark": False, "string_encryption": False}}
            self.assertTrue(protect_project(config, project))
            manifest = json.loads((project / "honeytokens.json").read_text(encoding="utf-8"))
            self.assertEqual({record["shape"] for record in manifest}, {"generic"})

    def test_resolve_shapes_rejects_unknown_names(self):
        self.assertEqual(resolve_shapes("aws,gcp"), ["aws", "gcp"])
        self.assertIn("stripe-like", resolve_shapes("mixed"))
        with self.assertRaises(ValueError):
            resolve_shapes("not-a-shape")

    def test_execute_runs_javascript_obfuscator_when_available(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as bindir:
            _install_fake_obfuscator(Path(bindir))
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "app.js").write_text('function hello() { return "hello world"; }\n')
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1,
                      "steps": {"string_encryption": False, "watermark": False, "execute": True}}
            with mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ.get("PATH", "")}):
                self.assertTrue(protect_project(config, project))
            output = project / "shielded"
            self.assertIn("/* obf */", (output / "app.js").read_text(encoding="utf-8"))
            self.assertIn("h()", (output / "app.js").read_text(encoding="utf-8"))
            self.assertTrue((output / "javascript-obfuscator.json").exists())
            report = (output / "shield-report.md").read_text(encoding="utf-8")
            self.assertIn("Obfuscated files: app.js", report)
            self.assertEqual(list(output.rglob("*.shield-obf.js")), [])
            from core.protector import verify_output
            self.assertEqual(verify_output(output), [])

    def test_execute_without_tool_still_prepares_the_copy(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "app.js").write_text("console.log('hello');\n")
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1,
                      "steps": {"string_encryption": False, "watermark": False, "execute": True}}
            with mock.patch.dict(os.environ, {"PATH": ""}):
                self.assertTrue(protect_project(config, project))
            report = (project / "shielded" / "shield-report.md").read_text(encoding="utf-8")
            self.assertIn("javascript-obfuscator not found", report)
            self.assertEqual((project / "shielded" / "app.js").read_text(encoding="utf-8"), "console.log('hello');\n")

    def test_execute_is_manual_for_other_platforms(self):
        with tempfile.TemporaryDirectory() as root:
            result = execute_obfuscator("android", Path(root))
            self.assertEqual(result["status"], "manual")
            self.assertIn("gradlew", result["command"])
            self.assertIn("Command: ", "\n".join(execution_report_lines(result)))

    def test_cli_init_protect_and_verify(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "app.ts").write_text("export const x = 1;\n")
            init = subprocess.run([sys.executable, str(SHIELD_PY), "init"], cwd=project, capture_output=True, text=True)
            self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
            config = json.loads((project / "shield.config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["honeytoken_shape"], "mixed")
            self.assertFalse(config["steps"]["execute"])
            protect = subprocess.run(
                [sys.executable, str(SHIELD_PY), "protect", "--i-own-this-code"],
                cwd=project, capture_output=True, text=True,
            )
            self.assertEqual(protect.returncode, 0, protect.stdout + protect.stderr)
            self.assertTrue((project / "shielded" / "shield-report.md").exists())
            verify = subprocess.run(
                [sys.executable, str(SHIELD_PY), "verify", str(project / "shielded")],
                cwd=project, capture_output=True, text=True,
            )
            self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)
            help_run = subprocess.run([sys.executable, str(SHIELD_PY), "protect", "--help"], capture_output=True, text=True)
            self.assertEqual(help_run.returncode, 0)
            self.assertIn("--execute", help_run.stdout)

    def test_protect_includes_audit_and_statistics(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            secret = "sk_" + "live_" + "abcdefghijklmnopqrstuvwx"
            (project / "app.ts").write_text(f'export const key = "{secret}";\n')
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 2, "honeytoken_count": 1,
                      "steps": {"string_encryption": True, "watermark": False, "audit": True}}
            self.assertTrue(protect_project(config, project))
            report = (project / "shielded" / "shield-report.md").read_text(encoding="utf-8")
            self.assertIn("## Copy statistics", report)
            self.assertIn("Sensitive literals remaining:", report)
            self.assertIn("## Audit", report)
            self.assertEqual((project / "shielded" / "app.ts").read_text().count(secret), 0)

    def test_audit_flags_private_files_and_secrets(self):
        from core.audit import audit_copy
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            (output / ".env").write_text("TOKEN=secret")
            secret = "AKIA" + "A" * 16
            (output / "app.js").write_text(f'const key = "{secret}";\n')
            findings = audit_copy(output)
            self.assertTrue(any(f["rule"] == "private-file" for f in findings))
            self.assertTrue(any(f["rule"] == "secret-literal" for f in findings))

    def test_audit_flags_debug_artefacts(self):
        from core.audit import audit_copy
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            (output / "app.js.map").write_text("{}")
            findings = audit_copy(output)
            self.assertTrue(any(f["rule"] == "debug-artefact" for f in findings))

    def test_measure_and_compare(self):
        with tempfile.TemporaryDirectory() as before_root, tempfile.TemporaryDirectory() as after_root:
            before = Path(before_root)
            after = Path(after_root)
            (before / "a.js").write_text("const x = 1;\n")
            (after / "a.js").write_text("/* obf */const x = 1;\n")
            (after / "shield-report.md").write_text("report")
            ma = measure_dir(before)
            mb = measure_dir(after)
            self.assertEqual(ma["files"], 1)
            self.assertEqual(mb["files"], 2)
            table = compare(before, after)
            self.assertIn("## Before / after measurement", table)
            self.assertIn(str(ma["files"]), table)
            self.assertIn(str(mb["files"]), table)

    def test_cli_audit_clean_after_protect(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            subprocess.run([sys.executable, str(SHIELD_PY), "init"], cwd=project, check=True,
                           capture_output=True, text=True)
            protect = subprocess.run(
                [sys.executable, str(SHIELD_PY), "protect", "--i-own-this-code"],
                cwd=project, capture_output=True, text=True,
            )
            self.assertEqual(protect.returncode, 0, protect.stdout + protect.stderr)
            audit = subprocess.run(
                [sys.executable, str(SHIELD_PY), "audit", str(project / "shielded")],
                capture_output=True, text=True,
            )
            # Planted honeytokens are generated artefacts; they must not turn a
            # normal protect run into an audit failure.
            self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
            self.assertIn("No sensitive artefact detected", audit.stdout)

    def test_cli_commands_registered(self):
        help_run = subprocess.run([sys.executable, str(SHIELD_PY), "--help"], capture_output=True, text=True)
        self.assertEqual(help_run.returncode, 0)
        self.assertIn("audit", help_run.stdout)
        self.assertIn("compare", help_run.stdout)
        protect_help = subprocess.run([sys.executable, str(SHIELD_PY), "protect", "--help"],
                                      capture_output=True, text=True)
        self.assertIn("--execute", protect_help.stdout)

    def test_string_encryption_wires_relative_import_in_subfolders(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "src").mkdir()
            secret = "sk_" + "live_" + "abcdefghijklmnopqrstuvwx"
            (project / "src" / "app.ts").write_text(f'export const key = "{secret}";\n')
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1,
                      "steps": {"string_encryption": True, "watermark": False,
                                "honeytokens": False, "audit": False}}
            self.assertTrue(protect_project(config, project))
            text = (project / "shielded" / "src" / "app.ts").read_text(encoding="utf-8")
            self.assertIn('import { shieldDec } from "../shield_strings";', text)
            self.assertNotIn(secret, text)

    def test_audit_scans_config_files_and_embedded_paths_not_folder_path(self):
        from core.audit import audit_copy
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            secret = "AIza" + "A" * 24
            (output / "firebase.json").write_text(json.dumps({"api_key": secret}))
            (output / ".env.example").write_text("TOKEN=replace-me\n")
            (output / "clean.ts").write_text("export const x = 1;\n")
            (output / "leaky.ts").write_text('export const p = "/Users/alice/work/app.ts";\n')
            findings = audit_copy(output)
            self.assertTrue(any(f["rule"] == "secret-literal" and f["file"] == "firebase.json" for f in findings))
            self.assertTrue(any(f["rule"] == "user-path" and f["file"] == "leaky.ts" for f in findings))
            self.assertFalse(any(f["file"] == "clean.ts" for f in findings))
            self.assertFalse(any(f["file"] == ".env.example" and f["rule"] == "private-file" for f in findings))
            self.assertTrue(all(not f["file"].startswith(("/", "\\")) and ":" not in f["file"].split("/")[0] for f in findings))

    def test_audit_skips_generated_honeytoken_file(self):
        from core.audit import audit_copy
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            secret = "AKIA" + "A" * 16
            (output / "legacy_credentials.ts").write_text(f'export const bait = "{secret}";\n')
            findings = audit_copy(output)
            self.assertEqual(findings, [])

    def test_measure_counts_identity_and_ignores_planted_tokens_as_secrets(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            secret = "AKIA" + "A" * 16
            (output / "legacy_credentials.ts").write_text(f'export const bait = "{secret}";\n')
            (output / "shield_build_identity.ts").write_text('export const id = "abc";\n')
            stats = measure_dir(output)
            self.assertEqual(stats["protection_files"], 2)
            self.assertEqual(stats["sensitive_literals"], 0)

    def test_execute_targets_only_matching_bundles(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as bindir:
            _install_fake_obfuscator(Path(bindir))
            output = Path(root)
            (output / "dist").mkdir()
            (output / "dist" / "bundle.js").write_text("console.log('hello dist');\n")
            (output / "app.js").write_text("console.log('hello root');\n")
            (output / "shield_decoys").mkdir()
            (output / "shield_decoys" / "decoy.js").write_text("console.log('hello decoy');\n")
            (output / "legacy_credentials.js").write_text("console.log('hello bait');\n")
            with mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ.get("PATH", "")}):
                result = execute_obfuscator("web", output, output, targets=["dist/**/*.js"])
            self.assertEqual(result["status"], "executed")
            self.assertEqual(result["processed"], ["dist/bundle.js"])
            self.assertIn("h dist", (output / "dist" / "bundle.js").read_text(encoding="utf-8"))
            self.assertIn("hello root", (output / "app.js").read_text(encoding="utf-8"))
            self.assertIn("hello decoy", (output / "shield_decoys" / "decoy.js").read_text(encoding="utf-8"))
            self.assertIn("hello bait", (output / "legacy_credentials.js").read_text(encoding="utf-8"))

    def test_js_string_encryption_output_is_valid_javascript(self):
        import shutil as _shutil

        node = _shutil.which("node")
        if not node:
            self.skipTest("node not available")
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            secret = "sk_" + "live_" + "abcdefghijklmnopqrstuvwx"
            (project / "app.js").write_text(f'const k = "{secret}";\n')
            # A secret embedded in a longer string must not be rewritten.
            (project / "url.js").write_text(f'const u = "https://example.com/{secret}";\n')
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1,
                      "steps": {"string_encryption": True, "watermark": False,
                                "honeytokens": False, "audit": False}}
            self.assertTrue(protect_project(config, project))
            output = project / "shielded"
            text = (output / "app.js").read_text(encoding="utf-8")
            self.assertIn('const k = shieldDec("', text)
            self.assertNotIn(f'"{secret}"', text)
            self.assertIn(secret, (output / "url.js").read_text(encoding="utf-8"))
            self.assertTrue((output / "shield_strings.js").exists())
            self.assertFalse((output / "shield_strings.ts").exists())
            check_file = output / "check.mjs"
            check_file.write_text(text, encoding="utf-8")
            result = subprocess.run([node, "--check", str(check_file)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_clean_refuses_unmarked_existing_folder(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            victim = project / "src"
            victim.mkdir()
            (victim / "keep.txt").write_text("user data")
            config = {"platform": "web", "output": "./src", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1, "steps": {"watermark": False}}
            self.assertFalse(protect_project(config, project))
            self.assertEqual((victim / "keep.txt").read_text(encoding="utf-8"), "user data")

    def test_electron_package_detects_as_electron_only(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "package.json").write_text(json.dumps({"devDependencies": {"electron": "1.0.0"}}))
            self.assertEqual([item[0] for item in detect_project(root)], ["electron"])

    def test_android_java_project_gets_java_artifacts(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "build.gradle").write_text("plugins {}\n")
            (project / "Main.java").write_text("public class Main {}\n")
            config = {"platform": "android", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1,
                      "steps": {"watermark": True, "string_encryption": False}}
            self.assertTrue(protect_project(config, project))
            output = project / "shielded"
            self.assertTrue((output / "shield_protection.java").exists())
            self.assertTrue((output / "legacy_credentials.java").exists())
            self.assertTrue((output / "shield_build_identity.java").exists())
            self.assertTrue(list((output / "shield_decoys").glob("*.java")))

    def test_web_js_project_gets_js_decoys(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "app.js").write_text("console.log(1);\n")
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1, "steps": {"watermark": False}}
            self.assertTrue(protect_project(config, project))
            output = project / "shielded"
            self.assertTrue((output / "shield_decoys" / "index.js").exists())
            self.assertTrue((output / "shield_protection.js").exists())
            protection = (output / "shield_protection.js").read_text(encoding="utf-8")
            self.assertNotIn("string[]", protection)

    def test_execute_default_excludes_build_configs(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as bindir:
            _install_fake_obfuscator(Path(bindir))
            output = Path(root)
            (output / "app.js").write_text("console.log('hello app');\n")
            (output / "webpack.config.js").write_text("console.log('hello config');\n")
            with mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ.get("PATH", "")}):
                result = execute_obfuscator("web", output, output)
            self.assertEqual(result["processed"], ["app.js"])
            self.assertIn("hello config", (output / "webpack.config.js").read_text(encoding="utf-8"))

    def test_execute_ignores_local_bin_by_default(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root)
            (project / "package.json").write_text("{}")
            (project / "app.js").write_text("console.log('hello');\n")
            bin_dir = project / "node_modules" / ".bin"
            bin_dir.mkdir(parents=True)
            _install_fake_obfuscator(bin_dir)
            config = {"platform": "web", "output": "./shielded", "clean": True,
                      "decoy_count": 1, "honeytoken_count": 1,
                      "steps": {"string_encryption": False, "watermark": False, "execute": True}}
            with mock.patch.dict(os.environ, {"PATH": ""}):
                self.assertTrue(protect_project(config, project))
            report = (project / "shielded" / "shield-report.md").read_text(encoding="utf-8")
            self.assertIn("not found on PATH", report)
            self.assertEqual((project / "shielded" / "app.js").read_text(encoding="utf-8"), "console.log('hello');\n")

    def test_verify_detects_debug_and_unwired_shielddec(self):
        from core.protector import verify_output

        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            (output / "app.js.map").write_text("{}")
            (output / "app.js").write_text('const k = shieldDec("abc");\n')
            failures = verify_output(output)
            self.assertTrue(any("debug artefact" in f for f in failures))
            self.assertTrue(any("shieldDec used without" in f for f in failures))

    def test_audit_does_not_flag_id_prefixed_user_files(self):
        from core.audit import audit_copy

        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            (output / "id_helper.ts").write_text("export const x = 1;\n")
            (output / "id_rsa").write_text("not copied in real runs")
            findings = audit_copy(output)
            self.assertFalse(any(f["file"] == "id_helper.ts" for f in findings))
            self.assertTrue(any(f["file"] == "id_rsa" and f["rule"] == "private-file" for f in findings))

    def test_verify_reports_audit_secret_in_config(self):
        from core.protector import verify_output

        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            (output / "shield-report.md").write_text("report")
            secret = "AIza" + "A" * 24
            (output / "firebase.json").write_text(json.dumps({"api_key": secret}))
            failures = verify_output(output)
            self.assertTrue(any("audit[secret-literal]" in f for f in failures))

    def test_decoy_count_zero_is_rejected(self):
        from core.decoys import generate_decoys

        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                generate_decoys("js", 0, str(Path(root) / "out"))


if __name__ == "__main__":
    unittest.main()
