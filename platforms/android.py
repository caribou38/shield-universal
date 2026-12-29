#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Android platform descriptor (Java/Kotlin, Gradle, R8/ProGuard)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class AndroidPlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.pdb"]

    def obfuscate(self) -> list:
        return ["./gradlew assembleRelease  (R8 / ProGuard with proguard-rules.pro)"]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "R8 / ProGuard",
            "config": "proguard-rules.pro",
            "note": "Enable minifyEnabled in build.gradle and pass proguard-rules.pro; keep mapping files private.",
        }
