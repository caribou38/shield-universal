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
    "electron-builder.yml": ("electron", "Electron", "platforms/web.md"),
    "electron-builder.yaml": ("electron", "Electron", "platforms/web.md"),
    "build.gradle": ("android", "Android (Gradle)", "platforms/android.md"),
    "build.gradle.kts": ("android", "Android (Gradle Kotlin)", "platforms/android.md"),
    "AndroidManifest.xml": ("android", "Android", "platforms/android.md"),
    "Package.swift": ("ios", "iOS / macOS (Swift)", "platforms/apple.md"),
    "Cargo.toml": ("native", "Native (Rust)", "platforms/native.md"),
    "go.mod": ("native", "Native (Go)", "platforms/native.md"),
    "CMakeLists.txt": ("native", "Native (C/C++)", "platforms/native.md"),
    "configure.ac": ("native", "Native (C/C++)", "platforms/native.md"),
}
SUFFIXES = {
    ".xcodeproj": ("ios", "iOS / macOS (Xcode)", "platforms/apple.md"),
    ".xcworkspace": ("ios", "iOS / macOS (Xcode)", "platforms/apple.md"),
    ".csproj": ("dotnet", ".NET / C#", "platforms/dotnet.md"),
    ".sln": ("dotnet", ".NET / C#", "platforms/dotnet.md"),
    ".slnx": ("dotnet", ".NET / C#", "platforms/dotnet.md"),
    ".wixproj": ("installer", "Windows installer", "platforms/installers.md"),
    ".wxs": ("installer", "Windows installer", "platforms/installers.md"),
    ".iss": ("installer", "Windows installer", "platforms/installers.md"),
    ".nsi": ("installer", "Windows installer", "platforms/installers.md"),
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

        # An Electron package.json is an Electron project, not web+electron:
        # check its dependencies before the generic web marker is considered.
        electron_package = False
        if "package.json" in files:
            try:
                package = json.loads((current_path / "package.json").read_text(encoding="utf-8"))
                dependencies = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
                electron_package = "electron" in dependencies or "electron-builder" in dependencies
            except (OSError, json.JSONDecodeError, AttributeError):
                electron_package = False

        for name in files + directories:
            if electron_package and name == "package.json":
                continue
            consider(name)
        if electron_package:
            consider("electron-builder.json")

        # Maven Android projects have no build.gradle; only flag pom.xml when
        # it actually references the Android tooling (plain Java stays unknown).
        if "pom.xml" in files:
            try:
                pom = (current_path / "pom.xml").read_text(encoding="utf-8", errors="ignore").lower()
                if "com.android" in pom or "android-maven-plugin" in pom:
                    consider("AndroidManifest.xml")
            except OSError:
                pass
    return found


def native_language(root: Path) -> str:
    """Pick the native language from the shallowest marker in the tree.

    A nested Rust example inside a C++ project must not flip the whole
    project to Rust: the marker closest to the project root wins.
    """
    root_path = Path(root).resolve()
    candidates = []
    for current, directories, files in os.walk(root_path):
        directories[:] = [name for name in directories if name not in SKIP and not name.startswith(".")]
        try:
            depth = len(Path(current).resolve().relative_to(root_path).parts)
        except (ValueError, OSError):
            continue
        if "Cargo.toml" in files:
            candidates.append((depth, 0, "rust"))
        if "go.mod" in files:
            candidates.append((depth, 1, "go"))
        if "CMakeLists.txt" in files or "configure.ac" in files:
            candidates.append((depth, 2, "cpp"))
    if not candidates:
        return "cpp"
    return min(candidates)[2]


def describe(platform_key: str) -> str:
    return {
        "web": "Web preparation: cleanup, decoys and transformations to verify.",
        "electron": "Electron preparation; asar packaging still needs configuring.",
        "android": "Android preparation; R8/ProGuard stays in the Gradle build.",
        "ios": "Apple preparation; stripping and signing stay in Xcode.",
        "dotnet": ".NET preparation; ConfuserEx2 stays external.",
        "native": "Native preparation; compilation and stripping stay external.",
        "installer": "An installer must ship an already hardened, signed application.",
    }.get(platform_key, "Unknown platform.")
