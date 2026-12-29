#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Electron platform descriptor (main + renderer, asar packaging)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class ElectronPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.map"]

    def obfuscate(self) -> list:
        return [
            "javascript-obfuscator <bundle.js> --output <bundle.js> --config javascript-obfuscator.json",
            "asar pack <app> <app.asar>  (packaging only; it does not hide code by itself)",
        ]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "electron-builder + asar",
            "note": "Enable asar in electron-builder.json and do not publish source maps.",
        }
