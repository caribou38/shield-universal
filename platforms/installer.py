#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Installer platform descriptor (MSI, DMG, deb, rpm)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class InstallerPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.map", "*.pdb", "*.mdb", "*.ids"]

    def obfuscate(self) -> list:
        return ["Sign the final installer with your code-signing certificate"]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "WiX / Inno Setup / electron-builder",
            "note": "Ship only the hardened, signed binary; keep source maps and symbols out of the installer.",
        }
