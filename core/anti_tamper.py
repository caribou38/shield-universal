#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère des fonctions de détection d'environnement, sans exécution automatique."""

SNIPPETS = {
    "web": r'''/** Heuristiques facultatives : elles ne constituent pas une preuve d'attaque. */
export function shieldEnvironmentSignals(): string[] {
  const signals: string[] = [];
  if (typeof navigator !== "undefined" && navigator.webdriver) signals.push("automation");
  if (typeof window !== "undefined" && (window as unknown as { frida?: unknown }).frida) signals.push("instrumentation");
  return signals;
}
''',
    "electron": r'''/** Heuristiques facultatives pour le processus de rendu. */
export function shieldEnvironmentSignals(): string[] {
  const signals: string[] = [];
  if (typeof navigator !== "undefined" && navigator.webdriver) signals.push("automation");
  if (typeof process !== "undefined" && process.versions && process.versions.electron === undefined) signals.push("unexpected-runtime");
  return signals;
}
''',
    "android": r'''package internal

import android.os.Debug
import android.os.Build

object ShieldEnvironment {
    fun signals(): List<String> {
        val result = mutableListOf<String>()
        if (Debug.isDebuggerConnected() || Debug.waitingForDebugger()) result += "debugger"
        val fingerprint = Build.FINGERPRINT.orEmpty()
        if (fingerprint.contains("generic") || fingerprint.contains("emulator")) result += "emulator"
        return result
    }
}
''',
    "ios": r'''import Foundation

enum ShieldEnvironment {
    static func signals() -> [String] {
        var signals: [String] = []
        #if DEBUG
        signals.append("debug-build")
        #endif
        let paths = ["/Applications/Cydia.app", "/Library/MobileSubstrate/MobileSubstrate.dylib"]
        if paths.contains(where: { FileManager.default.fileExists(atPath: $0) }) {
            signals.append("modified-system")
        }
        return signals
    }
}
''',
    "dotnet": r'''using System;
using System.Collections.Generic;
using System.Diagnostics;

internal static class ShieldEnvironment
{
    internal static IReadOnlyList<string> Signals()
    {
        var signals = new List<string>();
        if (Debugger.IsAttached) signals.Add("debugger");
        return signals;
    }
}
''',
    "native": r'''#pragma once
#include <vector>
#include <string>
#ifdef _WIN32
#include <windows.h>
#endif
namespace shield {
inline std::vector<std::string> environmentSignals() {
    std::vector<std::string> signals;
#ifdef _WIN32
    if (IsDebuggerPresent()) signals.emplace_back("debugger");
#endif
    return signals;
}
}
''',
    "installer": r'''#pragma once
#include <vector>
#include <string>
namespace shield {
inline std::vector<std::string> environmentSignals() { return {}; }
}
''',
}


def generate_anti_tamper(platform: str) -> str:
    """Retourne du code pour une plateforme reconnue, jamais un secours muet."""
    if platform not in SNIPPETS:
        raise ValueError(f"Plateforme non prise en charge : {platform}")
    return SNIPPETS[platform]
