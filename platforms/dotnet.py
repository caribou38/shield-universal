#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/dotnet.py
Protection pour .NET / C# (ConfuserEx2, trimming, obfuscation).
"""

from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class DotNetPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        actions = []
        for p in Path(".").rglob("*.pdb"):
            try:
                p.unlink(); actions.append(str(p))
            except OSError: pass
        return actions

    def obfuscate(self) -> list:
        cfg = Path("confuserex2.crproj")
        if not cfg.exists():
            cfg.write_text("""<?xml version="1.0" encoding="utf-8"?>
<ConfuserEx2Project>
  <rule>
    <protection id="constants" />
    <protection id="anti-tamper" />
    <protection id="anti-debug" />
    <protection id="invalid-metadata" />
  </rule>
</ConfuserEx2Project>
""", encoding="utf-8")
            return ["confuserex2.crproj généré"]
        return []

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "ConfuserEx2",
            "config": "confuserex2.crproj",
            "note": "Lancez ConfuserEx2 CLI sur votre assembly de release. Activez <PublishTrimmed>true</PublishTrimmed> dans le csproj."
        }