#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/web.py
Protection pour applications Web : JS/TS, React, Vue, Angular, Svelte, Vite, Webpack.
"""

import json
from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class WebPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        actions = []
        # Supprime les source maps en production
        for p in Path(".").rglob("*.map"):
            try:
                p.unlink()
                actions.append(f"supprimé {p}")
            except OSError:
                pass
        return actions

    def obfuscate(self) -> list:
        # Génère une config javascript-obfuscator si absente
        cfg = Path("javascript-obfuscator.json")
        if not cfg.exists():
            cfg.write_text(json.dumps({
                "compact": True,
                "controlFlowFlattening": True,
                "controlFlowFlatteningThreshold": 0.75,
                "numbersToExpressions": True,
                "simplify": True,
                "stringArray": True,
                "stringArrayThreshold": 0.75,
                "unicodeEscapeSequence": False
            }, indent=2), encoding="utf-8")
            return ["config javascript-obfuscator.json générée"]
        return []

    def inject_runtime_protections(self) -> list:
        # L'anti-tamper JS est déjà généré par core/anti_tamper via protector
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "javascript-obfuscator",
            "config": "javascript-obfuscator.json",
            "note": "Lancez `javascript-obfuscator input.js -o output.js --config javascript-obfuscator.json`"
        }