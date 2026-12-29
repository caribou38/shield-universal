#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/injector.py
Utilitaires pour injecter du code (leursres, anti-tamper, déchiffrement)
dans les fichiers source existants de manière sûre.
"""

from pathlib import Path
from typing import List


def inject_after_marker(file_path: str, marker: str, code: str) -> bool:
    """
    Insère `code` juste après la première ligne contenant `marker`.
    Retourne True si l'insertion a eu lieu.
    """
    p = Path(file_path)
    if not p.exists():
        return False
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    for i, line in enumerate(lines):
        if marker in line:
            lines.insert(i + 1, code)
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return True
    return False


def inject_at_top(file_path: str, code: str, after_shebang: bool = True) -> None:
    """
    Insère `code` au début du fichier (après shebang si présent).
    """
    p = Path(file_path)
    if not p.exists():
        return
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    insert_at = 0
    if after_shebang and lines and lines[0].startswith("#!"):
        insert_at = 1
    lines.insert(insert_at, code)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def append_if_missing(file_path: str, code: str, marker: str) -> bool:
    """
    Ajoute `code` à la fin du fichier si `marker` n'est pas déjà présent.
    """
    p = Path(file_path)
    if not p.exists():
        return False
    content = p.read_text(encoding="utf-8", errors="ignore")
    if marker in content:
        return False
    with p.open("a", encoding="utf-8") as f:
        f.write("\n" + code + "\n")
    return True