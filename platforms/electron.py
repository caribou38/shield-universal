#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/electron.py
Protection pour applications Electron (main + renderer, asar).
"""

from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class ElectronPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        actions = []
        for p in Path(".").rglob("*.map"):
            try:
                p.unlink(); actions.append(str(p))
            except OSError: pass
        return actions

    def obfuscate(self) -> list:
        return [
            "Obfusquez les fichiers JS du renderer et du main avec javascript-obfuscator.",
            "Emballer l'application dans un archive .asar avec `asar pack` pour compliquer l'accès aux sources."
        ]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "electron-builder + asar",
            "note": "Dans electron-builder.json, activez `asar: true` et ne publiez pas les fichiers .map."
        }