#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/ios.py
Protection pour iOS / macOS (Swift, Objective-C, Xcode).
"""

from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class IOSPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        actions = []
        for p in Path(".").rglob("*.dSYM"):
            try:
                import shutil
                shutil.rmtree(p)
                actions.append(str(p))
            except OSError: pass
        return actions

    def obfuscate(self) -> list:
        # iOS n'a pas d'obfuscateur officiel intégré ; on utilise des outils tiers (obfuscator-llvm, etc.)
        return ["Aucun obfuscateur natif Xcode. Utilisez O-LLVM ou obfuscator-llvm en phase de build."]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "O-LLVM / obfuscator-llvm",
            "note": "Activez -dead_strip, -Wl,-dead_strip dans Xcode, et signez l'app avec votre certificat de distribution."
        }