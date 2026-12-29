#!/usr/bin/env python3
# -*- coding: utf-8 -*-
""".NET platform descriptor (C#, ConfuserEx2, trimming)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class DotNetPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.pdb"]

    def obfuscate(self) -> list:
        return ["Confuser.CLI -n confuserex2.crproj  (on the published assembly)"]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "ConfuserEx2",
            "config": "confuserex2.crproj",
            "note": "Run ConfuserEx2 CLI on your release assembly; consider PublishTrimmed/Native AOT where suitable.",
        }
