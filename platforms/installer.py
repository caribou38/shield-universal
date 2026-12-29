#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/installer.py
Protection pour les installateurs : MSI (Windows), DMG (macOS), deb/rpm (Linux).
"""

from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class InstallerPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return []

    def obfuscate(self) -> list:
        return [
            "Signez l'installeur avec votre certificat de code signing (EV recommandé).",
            "N'incluez pas de fichiers sources ni de symboles de debug dans l'installeur."
        ]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "WiX / Inno Setup / electron-builder / node-gyp",
            "note": "Vérifiez que l'installeur ne contient que le binaire durci, sans fichiers .map ni .pdb, et signez-le."
        }