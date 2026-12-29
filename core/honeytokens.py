#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/honeytokens.py
Génération de honeytokens (faux identifiants invalides).
Ils n'ouvrent aucun accès. Leur seul but : alerter VOTRE listener si quelqu'un
les extrait et tente de les utiliser.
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

PLACEMENT_HINTS = [
    "faux module de config (ex: legacy_credentials.ts laissé en appât)",
    "ligne commentée 'TODO: retirer l'ancienne clé'",
    "variable d'environnement par défaut factice, non référencée",
    "fichier secrets/ non utilisé par le vrai code",
    "constante dans un module leurre (à coupler avec gen_decoys)",
    "commentaire dans un fichier minifié de production",
    "clé dans un fichier .env.example non committed",
]


def generate_honeytokens(shape: str, count: int, out: str, quiet: bool = False) -> List[Dict]:
    if count < 1 or count > 100:
        print("[!] --count doit être compris entre 1 et 100.")
        sys.exit(2)

    records: List[Dict] = []
    if os.path.exists(out):
        try:
            records = json.loads(Path(out).read_text(encoding="utf-8"))
            if not isinstance(records, list):
                raise ValueError("manifest is not a list")
        except (ValueError, OSError):
            print(f"[!] Impossible de réutiliser le manifeste {out}.")
            sys.exit(3)

    start = len(records)
    now = datetime.now(timezone.utc).isoformat()

    for i in range(count):
        raw = SHAPES[shape]()
        if shape == "aws":
            token = raw["access_key_id"]
            extra = {"secret_access_key": raw["secret_access_key"]}
        else:
            token = raw
            extra = {}
        rec = {
            "id": f"ht-{start + i + 1:04d}",
            "shape": shape,
            "token": token,
            "created_at": now,
            "placement": PLACEMENT_HINTS[(start + i) % len(PLACEMENT_HINTS)],
            "note": "INERT. N'ouvre aucun accès. Alerte uniquement votre propre listener.",
        }
        rec.update(extra)
        records.append(rec)

    Path(out).write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if quiet:
        return records
    print(f"[+] {count} honeytoken(s) ajouté(s) ; manifeste contient maintenant {len(records)} entrées -> {out}")
    print("[!] Ces valeurs sont INVALIDES. Elles n'ouvrent aucun accès.")
    for rec in records[start:]:
        print(f"    {rec['id']} [{rec['shape']}] {rec['token']}")
        print(f"        à planter dans : {rec['placement']}")
    print()
    print("Étapes suivantes :")
    print("  1. Plantez chaque token à l'emplacement suggéré dans VOTRE build.")
    print("  2. Hébergez le listener de référence (docs/honeytokens.md) sur votre infrastructure.")
    print("  3. Gardez ce manifeste PRIVÉ ; il fait le lien token -> emplacement.")
    print("  4. Ne plantez jamais un token là où votre propre code le lit comme config réelle.")
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Générer des honeytokens (tripwires).")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen", help="Générer des honeytokens dans un manifeste")
    g.add_argument("--shape", required=True, choices=sorted(SHAPES))
    g.add_argument("--count", type=int, default=5)
    g.add_argument("--out", default="honeytokens.json", help="Chemin du manifeste (privé)")
    args = p.parse_args()
    if args.cmd == "gen":
        generate_honeytokens(args.shape, args.count, args.out)