#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Optional execution of external obfuscators on the prepared copy.

Shield stays dependency-free: tools are looked up on PATH first and started
with subprocess. Nothing is downloaded. A javascript-obfuscator found inside
the analysed project's node_modules/.bin is only executed when the caller
explicitly allows it (execute_allow_local_bin / --allow-local-obfuscator),
because that binary comes from the code under analysis. When a tool is
missing, the copy is still prepared and the report gives the command to run.
"""

import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

OBFUSCATABLE_SUFFIXES = {".js", ".cjs", ".mjs"}
JS_CONFIG = "javascript-obfuscator.json"
TIMEOUT_SECONDS = 300
TEMP_SUFFIX = ".shield-obf.js"

# Commands shown when Shield cannot run the external step automatically.
MANUAL_COMMANDS = {
    "web": "javascript-obfuscator <bundle.js> --output <bundle.js> --config javascript-obfuscator.json",
    "electron": "javascript-obfuscator <bundle.js> --output <bundle.js> --config javascript-obfuscator.json",
    "android": "./gradlew assembleRelease  (R8 / ProGuard with proguard-rules.pro)",
    "ios": "Xcode release build with symbol stripping, then archive the dSYM privately",
    "dotnet": "Confuser.CLI -n confuserex2.crproj  (ConfuserEx2 on the published assembly)",
    "native": "clang -mllvm -fla ... (O-LLVM) or tigress, then strip --strip-all",
    "installer": "Sign the final MSI / DMG / deb / rpm",
}


def _find_js_obfuscator(project_root: Optional[Path], allow_local_bin: bool = False) -> Optional[List[str]]:
    """Locate javascript-obfuscator on PATH.

    The project's own node_modules/.bin is only consulted when allow_local_bin
    is set: executing a binary shipped by the analysed repository would run
    that repository's code with the user's privileges.
    """
    exe = shutil.which("javascript-obfuscator")
    if exe:
        return [exe]
    if allow_local_bin and project_root is not None:
        bin_dir = Path(project_root) / "node_modules" / ".bin"
        names = (
            ("javascript-obfuscator.cmd", "javascript-obfuscator.bat", "javascript-obfuscator.exe", "javascript-obfuscator")
            if os.name == "nt"
            else ("javascript-obfuscator", "javascript-obfuscator.cmd", "javascript-obfuscator.bat")
        )
        for name in names:
            candidate = bin_dir / name
            if candidate.is_file():
                return [str(candidate)]
    return None


GENERATED_PREFIXES = ("legacy_credentials.", "shield_build_identity.", "shield_protection.", "shield_strings.")


def _is_generated_js(path: Path) -> bool:
    return path.name.startswith(GENERATED_PREFIXES)


def _is_build_config_js(path: Path) -> bool:
    """Build-tool config files (webpack.config.js, jest.config.js, …) are not
    application bundles and must never be obfuscated by default."""
    stem = path.name.lower()
    for suffix in OBFUSCATABLE_SUFFIXES:
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
            break
    return stem.endswith(".config") or stem in {"webpack", "vite", "rollup", "jest", "babel", "eslint", "tailwind", "postcss", "next", "nuxt", "astro", "svelte.config"}


def _js_targets(output: Path, patterns=None) -> List[Path]:
    output = Path(output)
    if patterns:
        found = []
        for pattern in patterns:
            for candidate in output.glob(str(pattern)):
                if (
                    candidate.is_file()
                    and candidate.suffix.lower() in OBFUSCATABLE_SUFFIXES
                    and "node_modules" not in candidate.parts
                ):
                    found.append(candidate)
        return sorted(set(found))

    # Default: every JS file except Shield's own generated artefacts, decoys
    # and build-tool configs. Prefer setting obfuscate_targets/execute_targets
    # to your final bundles.
    return sorted(
        path for path in output.rglob("*")
        if path.is_file()
        and path.suffix.lower() in OBFUSCATABLE_SUFFIXES
        and "node_modules" not in path.parts
        and "shield_decoys" not in path.parts
        and not _is_generated_js(path)
        and not _is_build_config_js(path)
    )


def execute_obfuscator(platform: str, output: Path, project_root: Optional[Path] = None, targets=None, allow_local_bin: bool = False) -> dict:
    """Try to run the external obfuscator for `platform` on the prepared copy.

    Returns a result dict with a status:
      - "executed": the tool ran on at least one file;
      - "skipped": the tool exists but there was nothing to process;
      - "unavailable": no tool was found, nothing was run;
      - "failed": the tool was found but every file failed;
      - "manual": Shield has no automatic runner for this platform.
    """
    output = Path(output)
    command_hint = MANUAL_COMMANDS.get(platform, "See docs/platforms/ for the external step.")

    if platform not in ("web", "electron"):
        return {
            "status": "manual",
            "tool": None,
            "processed": [],
            "failed": [],
            "message": f"No automatic external runner for {platform}; step left to your toolchain.",
            "command": command_hint,
        }

    tool = _find_js_obfuscator(project_root, allow_local_bin=allow_local_bin)
    if tool is None:
        return {
            "status": "unavailable",
            "tool": "javascript-obfuscator",
            "processed": [],
            "failed": [],
            "message": "javascript-obfuscator not found on PATH; nothing was executed (a copy inside the project's node_modules/.bin is ignored unless explicitly allowed).",
            "command": "npm i -g javascript-obfuscator, or rerun with --allow-local-obfuscator for a local install (or run: " + command_hint + ")",
        }

    targets_found = _js_targets(output, targets)
    if not targets_found:
        return {
            "status": "skipped",
            "tool": "javascript-obfuscator",
            "processed": [],
            "failed": [],
            "message": "No .js file in the copy to obfuscate (compile TypeScript first).",
            "command": command_hint,
        }

    config = output / JS_CONFIG
    processed: List[str] = []
    failed: List[str] = []
    for target in targets_found:
        rel = target.relative_to(output).as_posix()
        temp = target.with_name(target.stem + TEMP_SUFFIX)
        cmd = list(tool) + [str(target), "--output", str(temp)]
        if config.is_file():
            cmd += ["--config", str(config)]
        try:
            completed = subprocess.run(
                cmd, cwd=str(output), capture_output=True, text=True, timeout=TIMEOUT_SECONDS
            )
            if completed.returncode != 0 or not temp.is_file() or temp.stat().st_size == 0:
                detail = (completed.stderr or completed.stdout or "").strip().splitlines()
                failed.append(f"{rel}: " + (detail[-1] if detail else f"exit code {completed.returncode}"))
                if temp.exists():
                    temp.unlink()
                continue
            backup = target.with_name(target.stem + ".shield-backup" + target.suffix)
            shutil.copy2(target, backup)
            try:
                os.replace(temp, target)
            except OSError:
                os.replace(backup, target)
                raise
            else:
                backup.unlink(missing_ok=True)
            processed.append(rel)
        except (OSError, subprocess.SubprocessError) as exc:
            failed.append(f"{rel}: {exc}")
            if temp.exists():
                temp.unlink()

    if processed:
        message = f"javascript-obfuscator ran on {len(processed)} file(s) ({len(failed)} failed)."
        status = "executed"
    else:
        message = f"javascript-obfuscator failed on {len(failed)} file(s); see the report."
        status = "failed"
    return {
        "status": status,
        "tool": "javascript-obfuscator",
        "processed": processed,
        "failed": failed,
        "message": message,
        "command": command_hint if not processed else None,
    }


def execution_report_lines(result: Optional[dict]) -> List[str]:
    """Render an execution result as human-readable lines for shield-report.md and the CLI."""
    if result is None:
        return ["External obfuscator: not requested (step [8/8] skipped)."]
    lines = [f"External obfuscator: {result['message']}"]
    if result.get("processed"):
        lines.append("  Obfuscated files: " + ", ".join(result["processed"]))
    if result.get("failed"):
        lines.append("  Failures: " + "; ".join(result["failed"]))
    if result.get("command"):
        lines.append("  Command: " + result["command"])
    return lines
