#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/watermark.py
Watermarking / fingerprinting par build.
Insère un identifiant unique dans le build pour tracer la source d'une fuite.
"""

import hashlib
import secrets
from pathlib import Path
from typing import Optional


def generate_watermark(build_id: Optional[str] = None) -> str:
    if not build_id:
        build_id = secrets.token_hex(8)
    return build_id


def embed_watermark(config: dict, target_files: list, watermark_id: Optional[str] = None) -> str:
    """
    Insère un watermark dans les fichiers cibles.
    Retourne l'ID de watermark utilisé.
    """
    wid = watermark_id or generate_watermark()
    marker = f"// SHIELD_WATERMARK:{wid}"
    for fpath in target_files:
        p = Path(fpath)
        if not p.exists():
            continue
        content = p.read_text(encoding="utf-8", errors="ignore")
        if marker not in content:
            # Insère en haut du fichier (après la ligne shebang si présente)
            lines = content.splitlines()
            insert_at = 0
            if lines and lines[0].startswith("#!"):
                insert_at = 1
            lines.insert(insert_at, marker)
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[+] Watermark {wid} inséré dans {len(target_files)} fichier(s).")
    return wid