#!/usr/bin/env python3
"""Détection limitée et explicable des types de projets."""
import json
import os
from pathlib import Path
from typing import List, Tuple

SKIP = {".git", "node_modules", "__pycache__", "build", "dist", "shielded", ".venv", "venv"}
MARKERS = {
    "package.json": ("web", "Web / JS / TS", "platforms/web.md"),
    "deno.json": ("web", "Web / JS / TS (Deno)", "platforms/web.md"),
    "electron-builder.json": ("electron", "Electron", "platforms/web.md"),
    "build.gradle": ("android", "Android (Gradle)", "platforms/android.md"),
    "build.gradle.kts": ("android", "Android (Gradle Kotlin)", "platforms/android.md"),
    "AndroidManifest.xml": ("android", "Android", "platforms/android.md"),
    "Package.swift": ("ios", "iOS / macOS (Swift)", "platforms/apple.md"),
    "Cargo.toml": ("native", "Natif (Rust)", "platforms/native.md"),
    "go.mod": ("native", "Natif (Go)", "platforms/native.md"),
    "CMakeLists.txt": ("native", "Natif (C/C++)", "platforms/native.md"),
    "configure.ac": ("native", "Natif (C/C++)", "platforms/native.md"),
}
SUFFIXES = {
    ".xcodeproj": ("ios", "iOS / macOS (Xcode)", "platforms/apple.md"),
    ".xcworkspace": ("ios", "iOS / macOS (Xcode)", "platforms/apple.md"),
    ".csproj": ("dotnet", ".NET / C#", "platforms/dotnet.md"),
    ".sln": ("dotnet", ".NET / C#", "platforms/dotnet.md"),
    ".wixproj": ("installer", "Installateur Windows", "platforms/installers.md"),
    ".iss": ("installer", "Installateur Windows", "platforms/installers.md"),
}


def detect_project(root: str) -> List[Tuple[str, str, str]]:
    """Explore cinq niveaux, ignore les artefacts et retourne chaque plateforme une fois."""
    found, seen = [], set()
    root_path = Path(root).resolve()

    def consider(name: str):
        item = MARKERS.get(name)
        if item is None:
            item = next((value for suffix, value in SUFFIXES.items() if name.endswith(suffix)), None)
        if item and item[0] not in seen:
            seen.add(item[0])
            found.append(item)

    for current, directories, files in os.walk(root_path):
        current_path = Path(current)
        try:
            depth = len(current_path.relative_to(root_path).parts)
        except ValueError:
            continue
        directories[:] = [name for name in directories if name not in SKIP and not name.startswith(".")]
        if depth >= 5:
            directories[:] = []
        for name in files + directories:
            consider(name)
        if "package.json" in files:
            try:
                package = json.loads((current_path / "package.json").read_text(encoding="utf-8"))
                dependencies = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
                if "electron" in dependencies or "electron-builder" in dependencies:
                    consider("electron-builder.json")
            except (OSError, json.JSONDecodeError, AttributeError):
                pass
    return found


def native_language(root: Path) -> str:
    for current, directories, files in os.walk(root):
        directories[:] = [name for name in directories if name not in SKIP and not name.startswith(".")]
        if "Cargo.toml" in files:
            return "rust"
        if "go.mod" in files:
            return "go"
    return "cpp"


def describe(platform_key: str) -> str:
    return {
        "web": "Préparation Web : nettoyage, leurres et transformations à vérifier.",
        "electron": "Préparation Electron ; le packaging asar reste à configurer.",
        "android": "Préparation Android ; R8/ProGuard reste dans le build Gradle.",
        "ios": "Préparation Apple ; stripping et signature restent dans Xcode.",
        "dotnet": "Préparation .NET ; ConfuserEx2 reste externe.",
        "native": "Préparation native ; compilation et stripping restent externes.",
        "installer": "Un installateur doit distribuer une application déjà durcie et signée.",
    }.get(platform_key, "Plateforme inconnue.")
