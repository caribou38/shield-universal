#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iOS/macOS platform descriptor (Swift, Objective-C, Xcode)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class IOSPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.dSYM"]

    def obfuscate(self) -> list:
        return ["Xcode release build with symbol stripping; archive dSYM files privately"]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "Xcode stripping / O-LLVM",
            "note": "Enable dead stripping in Xcode and sign with your distribution certificate.",
        }
