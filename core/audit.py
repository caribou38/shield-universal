#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/audit.py
Scan a prepared copy for things that should not ship to end users.

Pure standard library: no network, no external tools, no install.
"""

import re
from pathlib import Path
from typing import List, Dict

SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".kt", ".java", ".swift", ".cs", ".cpp", ".cc", ".go", ".rs"}

PRIVATE_FILES = {".env", ".env.local", ".env.production", "honeytokens.json", "watermark-builds.json", "hits.json", ".gitignore"}
PRIVATE_DIRS = {".git", ".idea", ".vscode", "node_modules", "shield-universal", "listener", "client-sdk", ".venv", "venv"}
DEBUG_EXTENSIONS = (".map", ".pdb", ".mdb", ".ids")
DEBUG_DIR_SUFFIX = ".dSYM"

SECRET_PATTERN = re.compile(r"(?:sk_(?:live|test)_[A-Za-z0-9]+|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{20,})")
INTERNAL_URL_PATTERN = re.compile(
    r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|staging|dev\.|internal|test\.|qa\.)",
    re.IGNORECASE,
)
USER_PATH_PATTERN = re.compile(r"(?:/Users/|/home/|\\Users\\)[A-Za-z0-9_.-]+")

TODO_SECRET_PATTERN = re.compile(r"(?:TODO|FIXME|HACK|XXX).{0,80}(?:secret|key|token|password|credential)", re.IGNORECASE)


def _finding(severity: str, file: Path, line, message: str, rule: str) -> Dict:
    return {
        "severity": severity,
        "file": str(file),
        "line": line,
        "message": message,
        "rule": rule,
    }


def audit_copy(output: Path) -> List[Dict]:
    """Return a list of findings for a prepared copy."""
    output = Path(output).resolve()
    findings: List[Dict] = []

    if not output.is_dir():
        return [_finding("high", output, None, "output folder missing", "missing-output")]

    # --- private files that must never leave the project -----------------
    for name in PRIVATE_FILES:
        if (output / name).exists():
            findings.append(_finding("high", output / name, None, f"private file shipped: {name}", "private-file"))

    for path in output.rglob("*"):
        if not path.exists():
            continue
        if path.name in PRIVATE_DIRS and path.is_dir():
            findings.append(_finding("high", path, None, f"private directory shipped: {path.name}", "private-dir"))
            continue
        if path.is_file() and path.name.startswith(".env"):
            findings.append(_finding("high", path, None, f"environment file shipped: {path.name}", "private-file"))

    # --- debug artefacts --------------------------------------------------
    for ext in DEBUG_EXTENSIONS:
        for path in output.rglob("*" + ext):
            if path.is_file():
                findings.append(_finding("high", path, None, "debug artefact shipped", "debug-artefact"))

    for path in output.rglob("*" + DEBUG_DIR_SUFFIX):
        if path.is_dir():
            findings.append(_finding("high", path, None, "debug symbols directory shipped", "debug-dir"))

    # --- source scan -------------------------------------------------------
    for path in output.rglob("*"):
        if not path.is_file() or path.suffix not in SOURCE_SUFFIXES:
            continue
        if "shield_decoys" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for match in SECRET_PATTERN.finditer(text):
            line_no = text[: match.start()].count("\n") + 1
            findings.append(
                _finding("high", path, line_no, "possible secret literal in source", "secret-literal")
            )

        for match in INTERNAL_URL_PATTERN.finditer(text):
            line_no = text[: match.start()].count("\n") + 1
            findings.append(
                _finding("medium", path, line_no, "internal/staging URL in source", "internal-url")
            )

        for index, line in enumerate(text.splitlines(), 1):
            if TODO_SECRET_PATTERN.search(line):
                findings.append(_finding("low", path, index, "TODO/FIXME mentioning a secret", "todo-secret"))
                break

        if USER_PATH_PATTERN.search(str(path)):
            findings.append(_finding("medium", path, None, "build path may leak a username", "user-path"))

    return findings


def audit_summary(findings: List[Dict]) -> str:
    """Human-readable one-line summary."""
    high = sum(1 for f in findings if f["severity"] == "high")
    medium = sum(1 for f in findings if f["severity"] == "medium")
    low = sum(1 for f in findings if f["severity"] == "low")
    parts = []
    if high:
        parts.append(f"{high} critical")
    if medium:
        parts.append(f"{medium} medium")
    if low:
        parts.append(f"{low} low")
    if not parts:
        return "No sensitive artefact detected in the copy."
    return "; ".join(parts) + " detected."


def render_audit(findings: List[Dict]) -> List[str]:
    """Render findings as markdown lines for the shield report."""
    if not findings:
        return ["## Audit", "", "No sensitive artefact detected in the copy."]
    lines = ["## Audit", "", audit_summary(findings), "", "| Severity | File | Line | Rule | Message |", "|---|---|---|---|---|"]
    for f in findings[:50]:
        lines.append(f"| {f['severity']} | {f['file']} | {f['line'] or '-'} | {f['rule']} | {f['message']} |")
    if len(findings) > 50:
        lines.append(f"| … | … | … | … | {len(findings) - 50} more not shown |")
    return lines
