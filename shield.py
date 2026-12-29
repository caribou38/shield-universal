#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shield - universal anti-reverse-engineering framework
=====================================================

Hardens YOUR applications against reverse engineering.
Supported targets: Web (JS/TS/React/Vue/Angular), Android, iOS, .NET, Electron,
Native (C/C++/Rust/Go), Installers (MSI, DMG, deb, rpm).

Principles:
  - Only touches code YOU own.
  - Runs nothing on an analyst's machine.
  - Exfiltrates no data.
  - Bypasses no third-party licence.

Usage:
  python shield.py init
  python shield.py detect ./my-project
  python shield.py protect --config shield.config.json --i-own-this-code
"""

import argparse
import sys
import json
from pathlib import Path

# Import core/ and platforms/ from any working directory
sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.detector import detect_project
from core.protector import protect_project, verify_output
from core.string_encryptor import encrypt_strings_for
from core.decoys import generate_decoys
from core.honeytokens import generate_honeytokens
from core.anti_tamper import generate_anti_tamper
from core.watermark import embed_watermark
from core.audit import audit_copy
from core.measure import measure_dir, compare

DEFAULT_CONFIG = {
    "project_name": "my-app",
    "platform": "auto",
    "output": "./shielded",
    "keep_original": True,
    "clean": True,
    "seed": 7,
    "steps": {
        "server_side_audit": True,
        "strip_free_wins": True,
        "obfuscate": True,
        "string_encryption": False,
        "decoys": True,
        "honeytokens": True,
        "anti_tamper": True,
        "anti_debug": True,
        "watermark": True,
        "integrity_check": True,
        "audit": True,
        "execute": False
    },
    "decoy_count": 12,
    "honeytoken_count": 5,
    "honeytoken_shape": "mixed",
    "watermark_id": None
}


def cmd_init(args):
    """Create shield.config.json in the current folder."""
    config_path = Path("shield.config.json")
    if config_path.exists() and not args.force:
        print(f"[!] {config_path} already exists. Use --force to overwrite.")
        return 1
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    config["project_name"] = Path.cwd().name
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[+] Configuration written: {config_path}")
    print("[+] Edit shield.config.json, then run: python shield.py protect --i-own-this-code")
    return 0


def cmd_detect(args):
    """Detect the project platform(s)."""
    path = Path(args.path or ".")
    found = detect_project(str(path))
    if not found:
        print("[!] No known project type detected automatically.")
        print("    Supported types: Web/JS/TS, Android, iOS, .NET, Electron, Native (C/C++/Rust/Go), Installers")
        print("    You can force a platform with --platform in shield.config.json")
        return 1
    print(f"[+] Project detected in: {path.resolve()}")
    for platform, label, doc in found:
        print(f"    - {label}  ({platform})")
    return 0


def cmd_protect(args):
    """Run the full protection pipeline."""
    config_path = Path(args.config or "shield.config.json")
    if not config_path.exists():
        print(f"[!] {config_path} not found. Run first: python shield.py init")
        return 1

    if not args.i_own_this_code:
        print("[!] Confirm you are allowed to modify this project with --i-own-this-code.")
        return 2
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if args.platform:
        config["platform"] = args.platform
    if args.execute:
        config.setdefault("steps", {})["execute"] = True
    if args.allow_local_obfuscator:
        config["execute_allow_local_bin"] = True
    project_root = Path(args.project or config_path.parent).resolve()

    ok = protect_project(config, project_root)
    return 0 if ok else 1


def cmd_encrypt(args):
    """Encrypt sensitive strings for a target language."""
    lang = args.lang
    strings = list(args.string or [])
    if args.file:
        strings.extend(Path(args.file).read_text(encoding="utf-8").splitlines())
    strings = [s for s in strings if s.strip()]
    if not strings:
        print("[!] No string to encrypt.")
        return 1
    result = encrypt_strings_for(lang, strings)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_decoys(args):
    """Generate decoy modules."""
    generate_decoys(lang=args.lang, count=args.count, out=args.out, seed=args.seed)
    return 0


def cmd_honeytokens(args):
    """Generate honeytokens (fake credentials that alert on use)."""
    generate_honeytokens(shape=args.shape, count=args.count, out=args.out)
    return 0


def cmd_verify(args):
    failures = verify_output(Path(args.path))
    if failures:
        for failure in failures:
            print(f"[!] {failure}")
        return 1
    print("[+] Structural checks OK. Compilation and tests still need to be verified separately.")
    return 0


def cmd_audit(args):
    """Audit a prepared copy for artefacts that should not ship."""
    findings = audit_copy(Path(args.path))
    if not findings:
        print("[+] No sensitive artefact detected in the copy.")
        return 0
    high = sum(1 for f in findings if f["severity"] == "high")
    medium = sum(1 for f in findings if f["severity"] == "medium")
    low = sum(1 for f in findings if f["severity"] == "low")
    print(f"[!] {len(findings)} finding(s): {high} high, {medium} medium, {low} low.")
    for f in findings[:30]:
        print(f"  [{f['severity']}] {f['file']}:{f['line'] or '-'} — {f['message']} ({f['rule']})")
    if len(findings) > 30:
        print(f"  … and {len(findings) - 30} more.")
    return 1 if high or medium else 0


def cmd_compare(args):
    """Compare two directories before/after protection."""
    print(compare(Path(args.before), Path(args.after)))
    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="shield",
        description="shield - universal anti-reverse-engineering hardening toolkit",
        epilog="Only protects applications you own."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- init ---
    p_init = sub.add_parser("init", help="Create shield.config.json")
    p_init.add_argument("--force", action="store_true", help="Overwrite the existing config")
    p_init.set_defaults(func=cmd_init)

    # --- detect ---
    p_detect = sub.add_parser("detect", help="Detect the project platform(s)")
    p_detect.add_argument("path", nargs="?", default=".", help="Project path (default: .)")
    p_detect.set_defaults(func=cmd_detect)

    # --- protect ---
    p_protect = sub.add_parser("protect", help="Run the protection pipeline")
    p_protect.add_argument("--config", default="shield.config.json", help="Configuration file")
    p_protect.add_argument("--project", help="Project root (default: folder of the config file)")
    p_protect.add_argument("--i-own-this-code", action="store_true", help="Confirm you are allowed to modify the project")
    p_protect.add_argument("--platform",
                           choices=["auto", "web", "android", "ios", "dotnet", "electron", "native", "installer"],
                           help="Force a platform")
    p_protect.add_argument("--execute", action="store_true",
                           help="Run the external obfuscator when it is available (javascript-obfuscator for web/electron)")
    p_protect.add_argument("--allow-local-obfuscator", action="store_true",
                           help="Also allow javascript-obfuscator from the project's node_modules/.bin (trusted code only)")
    p_protect.set_defaults(func=cmd_protect)

    # --- verify ---
    p_verify = sub.add_parser("verify", help="Structurally check a prepared copy")
    p_verify.add_argument("path", help="Folder to check (usually ./shielded)")
    p_verify.set_defaults(func=cmd_verify)

    # --- audit ---
    p_audit = sub.add_parser("audit", help="Audit a prepared copy for sensitive artefacts")
    p_audit.add_argument("path", help="Folder to audit (usually ./shielded)")
    p_audit.set_defaults(func=cmd_audit)

    # --- compare ---
    p_cmp = sub.add_parser("compare", help="Compare two directories before/after protection")
    p_cmp.add_argument("before", help="Reference directory (before protection)")
    p_cmp.add_argument("after", help="Prepared directory (after protection)")
    p_cmp.set_defaults(func=cmd_compare)

    # --- encrypt ---
    p_enc = sub.add_parser("encrypt", help="Encrypt sensitive strings")
    p_enc.add_argument("--lang", required=True,
                       choices=["js", "ts", "python", "java", "kotlin", "swift", "csharp", "cpp", "go", "rust"],
                       help="Target language")
    p_enc.add_argument("--string", action="append", help="String to encrypt (repeatable)")
    p_enc.add_argument("--file", help="Text file (one string per line)")
    p_enc.set_defaults(func=cmd_encrypt)

    # --- decoys ---
    p_dec = sub.add_parser("decoys", help="Generate decoy modules")
    p_dec.add_argument("--lang", required=True,
                       choices=["js", "ts", "python", "java", "kotlin", "csharp", "cpp", "go", "rust", "swift", "generic"])
    p_dec.add_argument("--count", type=int, default=12, help="Number of decoys")
    p_dec.add_argument("--out", required=True, help="Output folder")
    p_dec.add_argument("--seed", type=int, default=7, help="Random seed")
    p_dec.set_defaults(func=cmd_decoys)

    # --- honeytokens ---
    p_ht = sub.add_parser("honeytokens", help="Generate honeytokens")
    p_ht.add_argument("--shape", required=True,
                      help="aws, stripe-like, jwt-like, firebase, azure, gcp, generic, mixed, or a comma-separated list")
    p_ht.add_argument("--count", type=int, default=5)
    p_ht.add_argument("--out", default="honeytokens.json")
    p_ht.set_defaults(func=cmd_honeytokens)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
