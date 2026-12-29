#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/base.py
Base descriptors for platform toolchains.

These classes are intentionally non-destructive: they describe artefacts to
remove, commands to run and starter configs. The actual copy/cleanup work on
the prepared copy is done by core/protector.py, so calling these helpers on
an original project can never delete or rewrite your sources.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List


class BasePlatform(ABC):
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.output = Path(self.config.get("output", "./shielded"))

    @abstractmethod
    def strip_free_wins(self) -> List[str]:
        """Artefact patterns the protector removes from the prepared copy."""

    @abstractmethod
    def obfuscate(self) -> List[str]:
        """External obfuscation commands, left for the user's toolchain."""

    @abstractmethod
    def inject_runtime_protections(self) -> List[str]:
        """Runtime helpers wired by the protector (usually none on its own)."""

    @abstractmethod
    def generate_build_config(self) -> dict:
        """Starter build configuration dict (tool + config + note)."""
