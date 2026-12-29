#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/android.py
Protection pour applications Android (Java/Kotlin, Gradle, R8/ProGuard).
"""

from pathlib import Path

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class AndroidPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        actions = []
        # Supprime les fichiers de debug si présents
        for p in Path(".").rglob("*.pdb"):
            try:
                p.unlink(); actions.append(str(p))
            except OSError: pass
        return actions

    def obfuscate(self) -> list:
        cfg = Path("proguard-rules.pro")
        if not cfg.exists():
            cfg.write_text("""# shield - Règles ProGuard/R8 pour Android
-keep class * extends android.app.Activity
-keep class * extends android.app.Application
-keepclassmembers class * {
    android.content.Context mContext;
}
""", encoding="utf-8")
            return ["proguard-rules.pro généré"]
        return []

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "R8 / ProGuard",
            "config": "proguard-rules.pro",
            "note": "Ajoutez `minifyEnabled true` et `proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'` dans build.gradle"
        }