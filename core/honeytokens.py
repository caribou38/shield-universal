#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/honeytokens.py
Honeytoken generation (fake, invalid credentials).

They open no access. Their only purpose is to alert YOUR listener if someone
extracts and tries to use them.
"""

import argparse
import base64
import json
import os
import secrets
import string
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict

ALNUM = string.ascii_letters + string.digits
UPPER_NUM = string.ascii_uppercase + string.digits


def _rand(alphabet: str, n: int) -> str:
    return "".join(secrets.choice(alphabet) for _ in range(n))


def _b64url(n: int) -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(n)).decode().rstrip("=")


def make_aws() -> Dict:
    return {
        "access_key_id": "AKIA" + _rand(UPPER_NUM, 16),
        "secret_access_key": base64.b64encode(secrets.token_bytes(30)).decode()[:40],
    }


def make_stripe_like() -> str:
    return "sk_live_" + _rand(ALNUM, 24)


def make_jwt_like() -> str:
    header = _b64url(12)
    payload = _b64url(24)
    signature = _b64url(32)
    return f"{header}.{payload}.{signature}"


def make_generic() -> str:
    return secrets.token_hex(24)


def make_firebase() -> str:
    return "AIza" + _rand(ALNUM, 36)


def make_azure() -> str:
    return "Endpoint=sb://fake.servicebus.windows.net/;SharedAccessKeyName=RootManageSharedAccessKey;SharedAccessKey=" + _b64url(32)


def make_gcp() -> str:
    return "ya29." + _b64url(24) + "." + _b64url(32)


SHAPES = {
    "aws": make_aws,
    "stripe-like": make_stripe_like,
    "jwt-like": make_jwt_like,
    "generic": make_generic,
    "firebase": make_firebase,
    "azure": make_azure,
    "gcp": make_gcp,
}

# "mixed" cycles through every shape so planted tokens do not all look alike.
MIXED_ORDER = ["aws", "stripe-like", "jwt-like", "firebase", "azure", "gcp", "generic"]

PLACEMENT_HINTS = [
    "fake config module (e.g. legacy_credentials.ts left as bait)",
    "commented line 'TODO: remove the old key'",
    "unreferenced dummy default environment variable",
    "unused secrets/ file not read by the real code",
    "constant inside a decoy module (combine with gen_decoys)",
    "comment inside a minified production file",
    "key in an uncommitted .env.example file",
]


def resolve_shapes(shape: str) -> List[str]:
    """Turn a shape name, 'mixed', or a comma-separated list into a list of shapes."""
    if shape == "mixed":
        return list(MIXED_ORDER)
    parts = [part.strip() for part in shape.split(",") if part.strip()]
    unknown = [part for part in parts if part not in SHAPES]
    if not parts or unknown:
        known = ", ".join(sorted(SHAPES) + ["mixed"])
        raise ValueError(f"Unknown honeytoken shape(s): {', '.join(unknown) or shape}. Known shapes: {known}.")
    return parts


def generate_honeytokens(shape: str, count: int, out: str, quiet: bool = False) -> List[Dict]:
    if count < 1 or count > 100:
        print("[!] --count must be between 1 and 100.")
        sys.exit(2)

    try:
        shapes = resolve_shapes(shape)
    except ValueError as exc:
        print(f"[!] {exc}")
        sys.exit(2)

    records: List[Dict] = []
    if os.path.exists(out):
        try:
            records = json.loads(Path(out).read_text(encoding="utf-8"))
            if not isinstance(records, list):
                raise ValueError("manifest is not a list")
        except (ValueError, OSError):
            print(f"[!] Could not reuse the manifest {out}.")
            sys.exit(3)

    start = len(records)
    now = datetime.now(timezone.utc).isoformat()

    for i in range(count):
        chosen = shapes[i % len(shapes)]
        raw = SHAPES[chosen]()
        if chosen == "aws":
            token = raw["access_key_id"]
            extra = {"secret_access_key": raw["secret_access_key"]}
        else:
            token = raw
            extra = {}
        rec = {
            "id": f"ht-{start + i + 1:04d}",
            "shape": chosen,
            "token": token,
            "created_at": now,
            "placement": PLACEMENT_HINTS[(start + i) % len(PLACEMENT_HINTS)],
            "note": "INERT. Opens no access. Only alerts your own listener.",
        }
        rec.update(extra)
        records.append(rec)

    Path(out).write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if quiet:
        return records
    print(f"[+] {count} honeytoken(s) added; manifest now holds {len(records)} entries -> {out}")
    print("[!] These values are INVALID. They open no access.")
    for rec in records[start:]:
        print(f"    {rec['id']} [{rec['shape']}] {rec['token']}")
        print(f"        plant in: {rec['placement']}")
    print()
    print("Next steps:")
    print("  1. Plant each token at the suggested location in YOUR build.")
    print("  2. Host the reference listener (listener/) on your own infrastructure.")
    print("  3. Keep this manifest PRIVATE; it links each token to its location.")
    print("  4. Never plant a token where your own code reads it as real config.")
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Generate honeytokens (tripwires).")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen", help="Generate honeytokens into a manifest")
    g.add_argument("--shape", required=True, help="aws, stripe-like, jwt-like, firebase, azure, gcp, generic, mixed, or a comma-separated list")
    g.add_argument("--count", type=int, default=5)
    g.add_argument("--out", default="honeytokens.json", help="Path of the private manifest")
    args = p.parse_args()
    if args.cmd == "gen":
        generate_honeytokens(args.shape, args.count, args.out)
