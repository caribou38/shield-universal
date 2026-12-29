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
    "web-js": r'''/** Optional heuristics: not proof of an attack. */
export function shieldEnvironmentSignals() {
  const signals = [];
  if (typeof navigator !== "undefined" && navigator.webdriver) signals.push("automation");
  if (typeof window !== "undefined" && window.frida) signals.push("instrumentation");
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
        if (Debug.isDebuggerConnected()) result += "debugger"
        if (Build.VERSION.SDK_INT >= 30 && Debug.waitingForDebugger()) result += "debugger-waiting"
        val fingerprint = Build.FINGERPRINT.orEmpty()
        if (fingerprint.contains("generic") || fingerprint.contains("emulator")) result += "emulator"
        return result
    }
}
''',
    "android-java": r'''import android.os.Build;
import android.os.Debug;
import java.util.ArrayList;
import java.util.List;

final class ShieldEnvironment {
    static List<String> signals() {
        List<String> result = new ArrayList<>();
        if (Debug.isDebuggerConnected()) result.add("debugger");
        if (Build.VERSION.SDK_INT >= 30 && Debug.waitingForDebugger()) result.add("debugger-waiting");
        String fingerprint = Build.FINGERPRINT == null ? "" : Build.FINGERPRINT;
        if (fingerprint.contains("generic") || fingerprint.contains("emulator")) result.add("emulator");
        return result;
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
#include <fstream>
#include <sstream>
#ifdef _WIN32
#include <windows.h>
#endif
namespace shield {
inline std::vector<std::string> environmentSignals() {
    std::vector<std::string> signals;
#ifdef _WIN32
    if (IsDebuggerPresent()) signals.emplace_back("debugger");
#elif defined(__linux__)
    std::ifstream status("/proc/self/status");
    std::string line;
    while (std::getline(status, line)) {
        if (line.rfind("TracerPid:", 0) == 0 && line.find("0") == std::string::npos) {
            signals.emplace_back("debugger");
            break;
        }
    }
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
    "rust": r'''// Optional environment signals only: not proof of an attack, no auto-action.
#[allow(dead_code, unused_mut)]
pub fn shield_environment_signals() -> Vec<&'static str> {
    let mut signals: Vec<&'static str> = Vec::new();
    #[cfg(target_os = "linux")]
    {
        if let Ok(status) = std::fs::read_to_string("/proc/self/status") {
            for line in status.lines() {
                if let Some(value) = line.strip_prefix("TracerPid:") {
                    if value.trim() != "0" {
                        signals.push("debugger");
                    }
                    break;
                }
            }
        }
    }
    signals
}
''',
    "go": r'''package shieldartifacts

import (
	"os"
	"strings"
)

// EnvironmentSignals returns optional heuristics only: not proof of an attack.
func EnvironmentSignals() []string {
	var signals []string
	if data, err := os.ReadFile("/proc/self/status"); err == nil {
		for _, line := range strings.Split(string(data), "\n") {
			if strings.HasPrefix(line, "TracerPid:") {
				if strings.TrimSpace(strings.TrimPrefix(line, "TracerPid:")) != "0" {
					signals = append(signals, "debugger")
				}
				break
			}
		}
	}
	return signals
}
''',
}


def generate_anti_tamper(platform: str, language: str = None) -> str:
    """Return the environment-signal snippet for a platform/language pair.

    Android Java projects get Java code (ShieldEnvironment.java); every
    other combination keeps the per-platform snippet. These are signals
    only — no integrity hash is verified anywhere.
    """
    key = "android-java" if platform == "android" and language == "java" else platform
    if platform == "native" and language in ("rust", "go"):
        key = language
    if language == "js" and platform in ("web", "electron"):
        key = f"{platform}-js"
        if key not in SNIPPETS:
            key = "web-js" if platform == "electron" else key
    if key not in SNIPPETS:
        raise ValueError(f"Plateforme non prise en charge : {platform}")
    return SNIPPETS[key]
