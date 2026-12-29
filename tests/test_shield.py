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

    def test_cli_audit_flags_findings(self):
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
            # Planted honeytokens are secret-shaped literals and paths live under /Users,
            # so the report honestly lists findings.
            self.assertEqual(audit.returncode, 1, audit.stdout + audit.stderr)
            self.assertIn("finding(s)", audit.stdout)

    def test_cli_commands_registered(self):
        help_run = subprocess.run([sys.executable, str(SHIELD_PY), "--help"], capture_output=True, text=True)
        self.assertEqual(help_run.returncode, 0)
        self.assertIn("audit", help_run.stdout)
        self.assertIn("compare", help_run.stdout)
        protect_help = subprocess.run([sys.executable, str(SHIELD_PY), "protect", "--help"],
                                      capture_output=True, text=True)
        self.assertIn("--execute", protect_help.stdout)


if __name__ == "__main__":
    unittest.main()
