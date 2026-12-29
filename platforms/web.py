#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Web platform descriptor (JS/TS, React, Vue, Angular, Svelte, Vite, Webpack)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class WebPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.map"]

    def obfuscate(self) -> list:
        return ["javascript-obfuscator <bundle.js> --output <bundle.js> --config javascript-obfuscator.json"]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "javascript-obfuscator",
            "config": "javascript-obfuscator.json",
            "note": "Run protect --execute on the final bundles, or run javascript-obfuscator yourself.",
        }
