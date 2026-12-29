#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/measure.py
Measure a prepared copy: size, file counts, sensitive literals, decoys.
Pure standard library: no network, no external tools, no install.
"""

from pathlib import Path
from typing import Dict

from core.audit import ADDITIONAL_SECRET_PATTERNS, SOURCE_SUFFIXES, SECRET_PATTERN, is_generated_shield_path


def measure_dir(path: Path) -> Dict:
    """Return simple statistics for a directory tree."""
    path = Path(path).resolve()
    files = [p for p in path.rglob("*") if p.is_file()]
    source_files = [p for p in files if p.suffix in SOURCE_SUFFIXES]
    total_size = sum(p.stat().st_size for p in files)
    secret_count = 0
    for p in source_files:
        # Planted honeytokens are secret-shaped by design; counting them as
        # "remaining sensitive literals" would make every protected copy look
        # worse than the original.
        if is_generated_shield_path(p, path):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        secret_count += len(SECRET_PATTERN.findall(text))
        for pattern in ADDITIONAL_SECRET_PATTERNS:
            secret_count += len(pattern.findall(text))
    decoy_count = sum(1 for p in files if "shield_decoys" in p.parts)
    honey_count = sum(
        1 for p in files
        if p.name.startswith("legacy_credentials.") or p.name.startswith("shield_build_identity.")
    )
    obfuscator_configs = {"javascript-obfuscator.json", "proguard-rules.pro", "confuserex2.crproj"}
    return {
        "files": len(files),
        "size_bytes": total_size,
        "source_files": len(source_files),
        "sensitive_literals": secret_count,
        "decoy_files": decoy_count,
        "protection_files": honey_count,
        "has_report": (path / "shield-report.md").exists(),
        "obfuscator_config_staged": any(p.name in obfuscator_configs for p in files),
    }


def _fmt_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} TB"


def compare(a: Path, b: Path) -> str:
    """Return a markdown table comparing two directories."""
    ma, mb = measure_dir(a), measure_dir(b)

    def delta(key: str, fmt=lambda v: str(v)) -> str:
        va, vb = ma[key], mb[key]
        d = vb - va
        pct = (d / va * 100) if va else 0.0
        sign = "+" if d > 0 else ""
        return f"{fmt(va)}|{fmt(vb)}|{sign}{d} ({pct:+.1f}%)"

    rows = [
        ("Files", delta("files")),
        ("Total size", delta("size_bytes", _fmt_size)),
        ("Source files", delta("source_files")),
        ("Sensitive literals", delta("sensitive_literals")),
        ("Decoy files", delta("decoy_files")),
        ("Protection/identity files", delta("protection_files")),
        ("Shield report", f"{'yes' if ma['has_report'] else 'no'}|{'yes' if mb['has_report'] else 'no'}|-"),
        ("Obfuscator config staged", f"{'yes' if ma['obfuscator_config_staged'] else 'no'}|{'yes' if mb['obfuscator_config_staged'] else 'no'}|-"),
    ]

    lines = [
        "## Before / after measurement",
        "",
        f"- **Before:** `{a}`",
        f"- **After:** `{b}`",
        "",
        "| Metric | Before | After | Delta |",
        "|---|---|---|---|",
    ]
    for metric, delta_str in rows:
        before_str, after_str, delta_str2 = delta_str.split("|")
        lines.append(f"| {metric} | {before_str} | {after_str} | {delta_str2} |")
    lines.append("")
    lines.append(
        "> The only measure that matters is before/after on a real build: remaining "
        "sensitive literals, modules to inspect, size, compile time, runtime performance "
        "and test results."
    )
    return "\n".join(lines)
