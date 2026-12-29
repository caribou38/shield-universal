#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platforms/base.py
Classe de base pour toutes les plateformes.
"""

from abc import ABC, abstractmethod
from typing import List


class BasePlatform(ABC):
    def __init__(self, config: dict):
        self.config = config
        self.output = Path(config.get("output", "./shielded")) if hasattr(__import__('pathlib').pathlib, 'Path') else None

    @abstractmethod
    def strip_free_wins(self) -> List[str]:
        """Supprime les source maps, symboles de debug, metadata."""
        pass

    @abstractmethod
    def obfuscate(self) -> List[str]:
        """Applique l'obfuscation spécifique à la plateforme."""
        pass

    @abstractmethod
    def inject_runtime_protections(self) -> List[str]:
        """Injecte anti-tamper, anti-debug, contrôle d'intégrité."""
        pass

    @abstractmethod
    def generate_build_config(self) -> dict:
        """Génère le fichier de configuration de build (ex: proguard, webpack...)."""
        pass


from pathlib import Path