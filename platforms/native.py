#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/native.py
Protection pour applications natives : C/C++, Rust, Go.
(O-LLVM, Tigress, stripping, anti-debug).
"""

from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class NativePlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        actions = []
        for p in Path(".").rglob("*.pdb"):
            try:
                p.unlink(); actions.append(str(p))
            except OSError: pass
        return actions

    def obfuscate(self) -> list:
        return [
            "Utilisez O-LLVM ou Tigress pour l'obfuscation du contrôle de flux et le changement d'opérandes.",
            "Compilez avec -flto et strippez les symboles : strip --strip-all binaire",
            "Supprimez les sections de debug : objcopy --strip-debug binaire"
        ]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "O-LLVM / Tigress / strip",
            "note": "Ajoutez -fvisibility=hidden, -fno-exceptions, -fno-rtti si pertinent, et strippez le binaire final."
        }