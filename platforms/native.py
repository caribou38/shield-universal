#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Native platform descriptor (C/C++/Rust/Go, O-LLVM, Tigress, stripping)."""

try:
    from platforms.base import BasePlatform
except ImportError:
    from base import BasePlatform


class NativePlatform(BasePlatform):
    def strip_free_wins(self) -> list:
        return ["*.pdb"]

    def obfuscate(self) -> list:
        return [
            "clang with O-LLVM passes or Tigress on selected functions",
            "strip --strip-all <binary>",
            "objcopy --strip-debug <binary>",
        ]

    def inject_runtime_protections(self) -> list:
        return []

    def generate_build_config(self) -> dict:
        return {
            "tool": "O-LLVM / Tigress / strip",
            "note": "Use -fvisibility=hidden and LTO where suitable, then strip the final binary.",
        }
