#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/watermark.py
Per-build watermark / fingerprint.

Inserts a unique identifier into a build to trace a leak source. The
identifier is interpolated into generated source code and comments, so it is
validated strictly: anything outside a safe character set is replaced by a
random token instead of being trusted (no quotes, newlines or comment breaks).
"""

import re
import secrets
from pathlib import Path
from typing import Optional

SAFE_ID = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")


def generate_watermark(build_id: Optional[str] = None) -> str:
    if build_id and SAFE_ID.fullmatch(str(build_id).strip()):
        return str(build_id).strip()
    return secrets.token_hex(8)


def embed_watermark(config: dict, target_files: list, watermark_id: Optional[str] = None) -> str:
    """
    Insert a watermark at the top of the target files.
    Returns the watermark ID used.
    """
    wid = generate_watermark(watermark_id)
    marker = f"// SHIELD_WATERMARK:{wid}"
    for fpath in target_files:
        p = Path(fpath)
        if not p.exists():
            continue
        content = p.read_text(encoding="utf-8", errors="ignore")
        if marker not in content:
            lines = content.splitlines()
            insert_at = 1 if lines and lines[0].startswith("#!") else 0
            lines.insert(insert_at, marker)
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[+] Watermark {wid} inserted in {len(target_files)} file(s).")
    return wid
