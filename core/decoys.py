#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/decoys.py
Génération de leurres (decoy modules) avancés.
Contrairement à un simple code mort, ces leurres :
  - portent des noms réalistes (telemetry_cache, pricing_policy, feature_rollup...)
  - s'appellent entre eux en cycle (survivent à l'élimination du code mort)
  - imitent de vraies features du domaine
  - sont purement inertes (pas de réseau, pas de disque, pas d'effet de bord)
  - peuvent être injectés directement dans l'arborescence réelle du projet
"""

import os
import random
import string
from pathlib import Path
from typing import List, Tuple

LEFT = [
    "telemetry", "pricing", "feature", "locale", "retry", "session", "quota",
    "cache", "schedule", "ledger", "budget", "digest", "rollup", "window",
    "checkpoint", "throttle", "dedupe", "projection", "heuristic", "sampler",
    "watermark", "coalesce", "fallback", "normalizer", "sketch", "backoff",
    "validator", "formatter", "serializer", "deserializer", "mapper", "filter",
]
RIGHT = [
    "resolver", "cache", "policy", "planner", "index", "registry", "sampler",
    "coordinator", "evaluator", "scheduler", "accumulator", "selector", "gate",
    "buffer", "tracker", "estimator", "partitioner", "aggregator", "sequencer",
    "warmup", "shard", "ring", "broker", "dispatcher", "handler", "listener",
]


def _make_names(count: int, rnd: random.Random) -> List[str]:
    names = set()
    attempts = 0
    while len(names) < count and attempts < count * 50:
        attempts += 1
        names.add(f"{rnd.choice(LEFT)}_{rnd.choice(RIGHT)}")
    i = 0
    while len(names) < count:
        names.add(f"{rnd.choice(LEFT)}_{rnd.choice(RIGHT)}_{i}")
        i += 1
    return sorted(list(names))[:count]


def _snake_to_camel(s: str) -> str:
    parts = s.split("_")
    return parts[0] + "".join(p.title() for p in parts[1:])


def _snake_to_pascal(s: str) -> str:
    return "".join(p.title() for p in s.split("_"))


def generate_decoys(lang: str, count: int, out: str, seed: int = 7) -> None:
    """
    Génère `count` modules leurres dans le dossier `out`.
    Affiche aussi les instructions d'intégration.
    """
    rnd = random.Random(seed)
    names = _make_names(count, rnd)
    out_path = Path(out)
    out_path.mkdir(parents=True, exist_ok=True)

    # Vérifie que le dossier est vide (sécurité)
    existing = [f for f in out_path.iterdir() if not f.name.startswith(".")]
    if existing:
        raise ValueError(f"Le dossier {out} n'est pas vide ; utilisez un dossier dédié.")

    generators = {
        "js": lambda: _gen_js(names, out_path, typed=False),
        "ts": lambda: _gen_js(names, out_path, typed=True),
        "python": lambda: _gen_python(names, out_path),
        "java": lambda: _gen_java(names, out_path),
        "kotlin": lambda: _gen_kotlin(names, out_path),
        "cpp": lambda: _gen_cpp(names, out_path),
        "csharp": lambda: _gen_csharp(names, out_path),
        "go": lambda: _gen_go(names, out_path),
        "rust": lambda: _gen_rust(names, out_path),
        "swift": lambda: _gen_swift(names, out_path),
        "generic": lambda: _gen_generic(names, out_path),
    }

    if lang not in generators:
        raise ValueError(f"Langage non supporté : {lang}")

    files, wiring = generators[lang]()

    for fname, content in files.items():
        (out_path / fname).write_text(content, encoding="utf-8")

    print(f"[+] {len(files)} leurre(x) généré(x) dans : {out_path.resolve()}")
    for fname in sorted(files):
        print(f"    - {fname}")
    print()
    print("=== INTÉGRATION (obligatoire pour que les leurres survivent) ===")
    print(wiring)
    print()
    print("[!] Conseil : dispersez les modules dans l'arborescence réelle si votre chaîne de build le permet.")
    return sorted(files)


def _gen_kotlin(names: List[str], out: Path):
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        fn = _snake_to_camel(name)
        nfn = _snake_to_camel(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{_snake_to_pascal(name)}.kt"] = f'''package internal

object {_snake_to_pascal(name)} {{
    private const val SEED: Long = {seed_const}L
    @JvmStatic fun compute(value: Long, depth: Int): Long {{
        var acc = (value xor SEED) and 0xFFFFFFFFL
        acc = (acc * 2246822519L + 3266489917L) and 0xFFFFFFFFL
        acc = acc xor (acc ushr 15)
        if (depth > 0) acc = (acc + {_snake_to_pascal(nxt)}.compute(acc, depth - 1)) and 0xFFFFFFFFL
        return acc
    }}
}}
'''
    calls = "\n        ".join(f"total = (total + {_snake_to_pascal(nm)}.compute(seed, 4)) and 0xFFFFFFFFL" for nm in names)
    files["DecoyRegistry.kt"] = f'''package internal

object DecoyRegistry {{
    @JvmStatic fun warmInternalCaches(seed: Long): Long {{
        var total = 0L
        {calls}
        return total
    }}
}}
'''
    return files, "Référencez `internal.DecoyRegistry.warmInternalCaches(0L)` depuis votre Application."


def _gen_cpp(names: List[str], out: Path):
    files = {}
    n = len(names)
    includes = "\n".join(f'#include "{_snake_to_camel(nm)}.hpp"' for nm in names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        fn = _snake_to_camel(name)
        nfn = _snake_to_camel(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{fn}.hpp"] = f'''#pragma once
#include <cstdint>
namespace decoy {{
std::uint32_t {nfn}(std::uint32_t value, int depth);
inline std::uint32_t {fn}(std::uint32_t value, int depth = 4) {{
    std::uint32_t acc = value ^ {seed_const}u;
    acc = acc * 2246822519u + 3266489917u;
    acc ^= acc >> 15;
    return depth > 0 ? acc + {nfn}(acc, depth - 1) : acc;
}}
}}
'''
    calls = "\n    ".join(f"total += {_snake_to_camel(nm)}(seed);" for nm in names)
    files["registry.hpp"] = f'''#pragma once
#include <cstdint>
{includes}
namespace decoy {{
inline std::uint32_t warmInternalCaches(std::uint32_t seed = 0) {{
    std::uint32_t total = 0;
    {calls}
    return total;
}}
}}
'''
    return files, 'Incluez `registry.hpp` puis appelez `decoy::warmInternalCaches(0)`.'


def _gen_python(names: List[str], out: Path):
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{name}.py"] = f'''"""Internal {name.replace("_", " ")} helper module."""
from __future__ import annotations

_SEED = {seed_const}


def {name}(value: int, depth: int = 4) -> int:
    """Pure integer folding step. No side effects, no I/O."""
    acc = (value ^ _SEED) & 0xFFFFFFFF
    acc = (acc * 2246822519 + 3266489917) & 0xFFFFFFFF
    acc ^= (acc >> 15)
    if depth > 0:
        from .{nxt} import {nxt} as _next
        acc = (acc + _next(acc, depth - 1)) & 0xFFFFFFFF
    return acc
'''
    reg_imports = "\n".join(f"from .{nm} import {nm}" for nm in names)
    calls = "\n    ".join(f"total = (total + {nm}(seed)) & 0xFFFFFFFF" for nm in names)
    files["__init__.py"] = f'''"""Internal cache warm-up registry."""
{reg_imports}


def warm_internal_caches(seed: int = 0) -> int:
    """Call once from a real entry point to keep these modules reachable."""
    total = 0
    {calls}
    return total
'''
    wiring = (
        "Ajoutez une référence depuis votre vrai point d'entrée :\n"
        f"    from {out.name} import warm_internal_caches\n"
        "    _ = warm_internal_caches(0)\n"
    )
    return files, wiring


def _gen_js(names: List[str], out: Path, typed: bool):
    ext = "ts" if typed else "js"
    ann = ": number" if typed else ""
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        fn = _snake_to_camel(name)
        nfn = _snake_to_camel(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{fn}.{ext}"] = f'''
// Internal {name.replace("_", " ")} helper.
import {{ {nfn} }} from "./{nfn}";

const SEED = {seed_const};

export function {fn}(value{ann}, depth{ann} = 4){ann} {{
  let acc = (value ^ SEED) >>> 0;
  acc = (Math.imul(acc, 2246822519) + 3266489917) >>> 0;
  acc ^= acc >>> 15;
  if (depth > 0) {{
    acc = (acc + {nfn}(acc, depth - 1)) >>> 0;
  }}
  return acc >>> 0;
}}
'''
    reg_imports = "\n".join(f'import {{ {_snake_to_camel(nm)} }} from "./{_snake_to_camel(nm)}";' for nm in names)
    calls = "\n  ".join(f"total = (total + {_snake_to_camel(nm)}(seed)) >>> 0;" for nm in names)
    files[f"index.{ext}"] = f'''// Internal cache warm-up registry.
{reg_imports}

export function warmInternalCaches(seed{ann} = 0){ann} {{
  let total = 0;
  {calls}
  return total >>> 0;
}}
'''
    wiring = (
        "Ajoutez une référence depuis votre vrai point d'entrée :\n"
        f'    import {{ warmInternalCaches }} from "./{out.name}";\n'
        "    warmInternalCaches(0); // keep internal caches warm\n"
    )
    return files, wiring


def _gen_java(names: List[str], out: Path):
    files = {}
    n = len(names)
    pkg = "internal"
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        cls = _snake_to_pascal(name)
        ncls = _snake_to_pascal(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        ext = ".kt" if out.suffix == ".kt" else ".java"
        files[f"{cls}{ext}"] = f'''package {pkg};

/** Internal {name.replace("_", " ")} helper. */
public final class {cls} {{
    private static final long SEED = {seed_const}L;
    private {cls}() {{}}

    public static long compute(long value, int depth) {{
        long acc = (value ^ SEED) & 0xFFFFFFFFL;
        acc = (acc * 2246822519L + 3266489917L) & 0xFFFFFFFFL;
        acc ^= (acc >>> 15);
        if (depth > 0) {{
            acc = (acc + {ncls}.compute(acc, depth - 1)) & 0xFFFFFFFFL;
        }}
        return acc;
    }}
}}
'''
    calls = "\n        ".join(f"total = (total + {_snake_to_pascal(nm)}.compute(seed, 4)) & 0xFFFFFFFFL;" for nm in names)
    files[f"DecoyRegistry{'.kt' if out.suffix == '.kt' else '.java'}"] = f'''package {pkg};

/** Internal cache warm-up registry. Call once from a real entry point. */
public final class DecoyRegistry {{
    private DecoyRegistry() {{}}

    public static long warmInternalCaches(long seed) {{
        long total = 0L;
        {calls}
        return total;
    }}
}}
'''
    wiring = (
        "Remplacez `package internal;` par votre vrai package, puis référencez :\n"
        "    internal.DecoyRegistry.warmInternalCaches(0L);\n"
    )
    return files, wiring


def _gen_csharp(names: List[str], out: Path):
    files = {}
    n = len(names)
    ns = "Internal"
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        cls = _snake_to_pascal(name)
        ncls = _snake_to_pascal(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{cls}.cs"] = f'''namespace {ns}
{{
    // Internal {name.replace("_", " ")} helper.
    internal static class {cls}
    {{
        private const uint Seed = {seed_const}u;

        internal static uint Compute(uint value, int depth)
        {{
            uint acc = value ^ Seed;
            acc = unchecked(acc * 2246822519u + 3266489917u);
            acc ^= acc >> 15;
            if (depth > 0)
            {{
                acc = unchecked(acc + {ncls}.Compute(acc, depth - 1));
            }}
            return acc;
        }}
    }}
}}
'''
    calls = "\n            ".join(f"total = unchecked(total + {_snake_to_pascal(nm)}.Compute(seed, 4));" for nm in names)
    files["DecoyRegistry.cs"] = f'''namespace {ns}
{{
    internal static class DecoyRegistry
    {{
        internal static uint WarmInternalCaches(uint seed)
        {{
            uint total = 0u;
            {calls}
            return total;
        }}
    }}
}}
'''
    wiring = (
        "Remplacez `namespace Internal` par votre vrai namespace, puis référencez :\n"
        "    Internal.DecoyRegistry.WarmInternalCaches(0u);\n"
    )
    return files, wiring


def _gen_go(names: List[str], out: Path):
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        fn = _snake_to_pascal(name)
        nfn = _snake_to_pascal(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        fname = name.replace("_", "") + ".go"
        files[fname] = f'''package decoy

// {fn} is an internal {name.replace("_", " ")} helper. Pure; no side effects.

const seed{fn} = uint32({seed_const})

func {fn}(value uint32, depth int) uint32 {{
\tacc := value ^ seed{fn}
\tacc = acc*2246822519 + 3266489917
\tacc ^= acc >> 15
\tif depth > 0 {{
\t\tacc += {nfn}(acc, depth-1)
\t}}
\treturn acc
}}
'''
    calls = "\n\t".join(f"total += {_snake_to_pascal(nm)}(seed, 4)" for nm in names)
    files["registry.go"] = f'''package decoy

// WarmInternalCaches calls each internal helper once. Reference it from real code.
func WarmInternalCaches(seed uint32) uint32 {{
\tvar total uint32
\t{calls}
\treturn total
}}
'''
    wiring = (
        '    import "yourmodule/internal/decoy"\n'
        "    _ = decoy.WarmInternalCaches(0)\n"
    )
    return files, wiring


def _gen_rust(names: List[str], out: Path):
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{name}.rs"] = f'''// Module leurre inerte : aucune entrée/sortie.
const SEED: u32 = {seed_const};

pub fn {name}(value: u32, depth: u32) -> u32 {{
    let mut acc = value ^ SEED;
    acc = acc.wrapping_mul(2246822519).wrapping_add(3266489917);
    acc ^= acc >> 15;
    if depth > 0 {{
        acc = acc.wrapping_add(super::{nxt}::{nxt}(acc, depth - 1));
    }}
    acc
}}
'''
    declarations = "\n".join(f"pub mod {name};" for name in names)
    calls = "\n    ".join(f"total = total.wrapping_add({name}::{name}(seed, 4));" for name in names)
    files["mod.rs"] = f'''// Registre des modules leurres.
{declarations}

pub fn warm_internal_caches(seed: u32) -> u32 {{
    let mut total = 0u32;
    {calls}
    total
}}
'''
    wiring = "Déclarez `mod shield_decoys;` puis appelez `shield_decoys::warm_internal_caches(0)`."
    return files, wiring


def _gen_swift(names: List[str], out: Path):
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        fn = _snake_to_camel(name)
        nfn = _snake_to_camel(nxt)
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{fn}.swift"] = f'''
// {fn} - internal {name.replace("_", " ")} helper. Pure; no side effects.

private let seed{fn}: UInt32 = {seed_const}

func {fn}(value: UInt32, depth: Int = 4) -> UInt32 {{
    var acc = value ^ seed{fn}
    acc = acc &* 2246822519 &+ 3266489917
    acc ^= acc >> 15
    if depth > 0 {{
        acc = acc &+ {nfn}(acc, depth - 1)
    }}
    return acc
}}
'''
    calls = " + ".join(f"{_snake_to_camel(nm)}(seed)" for nm in names)
    files["DecoyRegistry.swift"] = f'''// DecoyRegistry - reference once from real code.
func warmInternalCaches(seed: UInt32 = 0) -> UInt32 {{
    var total: UInt32 = 0
    total = total &+ {calls}
    return total
}}
'''
    wiring = (
        "Ajoutez depuis votre AppDelegate / main :\n"
        "    _ = warmInternalCaches(seed: 0)\n"
    )
    return files, wiring


def _gen_generic(names: List[str], out: Path):
    """Template langage-agnostique (Swift, C, C++, etc. à porter manuellement)."""
    files = {}
    n = len(names)
    for i, name in enumerate(names):
        nxt = names[(i + 1) % n]
        seed_const = (i * 2654435761) & 0xFFFFFFFF
        files[f"{name}.pseudo.txt"] = f'''// Internal {name.replace("_", " ")} helper (template).
// Port to your language. Keep it PURE: integer math only, no I/O, no side effects.
CONST SEED = {seed_const}

FUNCTION {name}(value, depth = 4):
    acc = (value XOR SEED) mod 2^32
    acc = (acc * 2246822519 + 3266489917) mod 2^32
    acc = acc XOR (acc >> 15)
    IF depth > 0:
        acc = (acc + {nxt}(acc, depth - 1)) mod 2^32
    RETURN acc
'''
    calls = "\n    ".join(f"total = (total + {nm}(seed)) mod 2^32" for nm in names)
    files["registry.pseudo.txt"] = f'''// Internal cache warm-up registry (template).
FUNCTION warm_internal_caches(seed = 0):
    total = 0
    {calls}
    RETURN total
'''
    wiring = (
        "Portez chaque fichier dans votre langage, puis référencez warm_internal_caches\n"
        "depuis un vrai point d'entrée pour empêcher l'élimination du code mort.\n"
    )
    return files, wiring