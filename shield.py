#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shield - Framework universel anti-reverse engineering
=====================================================

Protège VOS applications contre l'ingénierie inverse.
Compatible : Web (JS/TS/React/Vue/Angular), Android, iOS, .NET, Electron,
Natif (C/C++/Rust/Go), Installateurs (MSI, DMG, deb, rpm).

Principes :
  - Ne touche qu'au code dont VOUS êtes le propriétaire.
  - N'exécute rien sur la machine d'un analyste.
  - N'exfiltre aucune donnée.
  - Ne contourne aucune licence tiers.

Usage :
  python shield.py init
  python shield.py detect ./mon-projet
  python shield.py protect --config shield.config.json
"""

import argparse
import sys
import json
from pathlib import Path

# Permet d'importer les modules core/ et platforms/ depuis n'importe quel dossier
sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.detector import detect_project
from core.protector import protect_project, verify_output
from core.string_encryptor import encrypt_strings_for
from core.decoys import generate_decoys
from core.honeytokens import generate_honeytokens
from core.anti_tamper import generate_anti_tamper
from core.watermark import embed_watermark

DEFAULT_CONFIG = {
    "project_name": "mon-app",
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
        "integrity_check": True
    },
    "decoy_count": 12,
    "honeytoken_count": 5,
    "watermark_id": None
}


def cmd_init(args):
    """Initialise un fichier shield.config.json à la racine du projet."""
    config_path = Path("shield.config.json")
    if config_path.exists() and not args.force:
        print(f"[!] {config_path} existe déjà. Utilisez --force pour écraser.")
        return 1
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    config["project_name"] = Path.cwd().name
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[+] Configuration initialisée : {config_path}")
    print("[+] Éditez shield.config.json, puis lancez : python shield.py protect")
    return 0


def cmd_detect(args):
    """Détecte le type de projet (Web, Android, iOS, .NET, Electron, Natif...)."""
    path = Path(args.path or ".")
    found = detect_project(str(path))
    if not found:
        print("[!] Aucun type de projet reconnu automatiquement.")
        print("    Types supportés : Web/JS/TS, Android, iOS, .NET, Electron, Natif (C/C++/Rust/Go)")
        print("    Vous pouvez forcer une plateforme avec --platform dans shield.config.json")
        return 1
    print(f"[+] Projet détecté dans : {path.resolve()}")
    for platform, label, doc in found:
        print(f"    - {label}  ({platform})")
    return 0


def cmd_protect(args):
    """Lance la pipeline de protection complète."""
    config_path = Path(args.config or "shield.config.json")
    if not config_path.exists():
        print(f"[!] {config_path} introuvable. Lancez d'abord : python shield.py init")
        return 1

    if not args.i_own_this_code:
        print("[!] Confirmez que vous êtes autorisé à modifier ce projet avec --i-own-this-code.")
        return 2
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if args.platform:
        config["platform"] = args.platform
    project_root = Path(args.project or config_path.parent).resolve()

    ok = protect_project(config, project_root)
    return 0 if ok else 1


def cmd_encrypt(args):
    """Chiffre des chaînes sensibles pour un langage cible."""
    lang = args.lang
    strings = list(args.string or [])
    if args.file:
        strings.extend(Path(args.file).read_text(encoding="utf-8").splitlines())
    strings = [s for s in strings if s.strip()]
    if not strings:
        print("[!] Aucune chaîne à chiffrer.")
        return 1
    result = encrypt_strings_for(lang, strings)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_decoys(args):
    """Génère des modules leurres (decoys) pour noyer l'analyseur."""
    generate_decoys(lang=args.lang, count=args.count, out=args.out, seed=args.seed)
    return 0


def cmd_honeytokens(args):
    """Génère des honeytokens (faux identifiants qui alertent à l'utilisation)."""
    generate_honeytokens(shape=args.shape, count=args.count, out=args.out)
    return 0


def cmd_verify(args):
    failures = verify_output(Path(args.path))
    if failures:
        for failure in failures:
            print(f"[!] {failure}")
        return 1
    print("[+] Contrôles structurels OK. La compilation reste à vérifier séparément.")
    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="shield",
        description="shield - Framework universel anti-reverse engineering",
        epilog="Protège uniquement vos propres applications."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- init ---
    p_init = sub.add_parser("init", help="Initialiser la configuration shield.config.json")
    p_init.add_argument("--force", action="store_true", help="Écraser la config existante")
    p_init.set_defaults(func=cmd_init)

    # --- detect ---
    p_detect = sub.add_parser("detect", help="Détecter le type de projet")
    p_detect.add_argument("path", nargs="?", default=".", help="Chemin du projet (défaut: .)")
    p_detect.set_defaults(func=cmd_detect)

    # --- protect ---
    p_protect = sub.add_parser("protect", help="Lancer la protection complète du projet")
    p_protect.add_argument("--config", default="shield.config.json", help="Fichier de configuration")
    p_protect.add_argument("--project", help="Racine du projet (défaut : dossier du fichier de configuration)")
    p_protect.add_argument("--i-own-this-code", action="store_true", help="Confirme votre droit de modifier le projet")
    p_protect.add_argument("--platform",
                           choices=["auto", "web", "android", "ios", "dotnet", "electron", "native", "installer"],
                           help="Forcer une plateforme")
    p_protect.set_defaults(func=cmd_protect)

    # --- verify ---
    p_verify = sub.add_parser("verify", help="Vérifier la structure d'une copie préparée")
    p_verify.add_argument("path", help="Dossier shielded à contrôler")
    p_verify.set_defaults(func=cmd_verify)

    # --- encrypt ---
    p_enc = sub.add_parser("encrypt", help="Chiffrer des chaînes sensibles")
    p_enc.add_argument("--lang", required=True,
                       choices=["js", "ts", "python", "java", "kotlin", "swift", "csharp", "cpp", "go", "rust"],
                       help="Langage cible")
    p_enc.add_argument("--string", action="append", help="Chaîne à chiffrer (répétable)")
    p_enc.add_argument("--file", help="Fichier texte (une chaîne par ligne)")
    p_enc.set_defaults(func=cmd_encrypt)

    # --- decoys ---
    p_dec = sub.add_parser("decoys", help="Générer des leurres (decoy modules)")
    p_dec.add_argument("--lang", required=True,
                       choices=["js", "ts", "python", "java", "kotlin", "csharp", "go", "rust", "swift", "generic"])
    p_dec.add_argument("--count", type=int, default=12, help="Nombre de leurres")
    p_dec.add_argument("--out", required=True, help="Dossier de sortie")
    p_dec.add_argument("--seed", type=int, default=7, help="Graine aléatoire")
    p_dec.set_defaults(func=cmd_decoys)

    # --- honeytokens ---
    p_ht = sub.add_parser("honeytokens", help="Générer des honeytokens")
    p_ht.add_argument("--shape", required=True,
                      choices=["aws", "stripe-like", "jwt-like", "generic", "firebase", "azure", "gcp"])
    p_ht.add_argument("--count", type=int, default=5)
    p_ht.add_argument("--out", default="honeytokens.json")
    p_ht.set_defaults(func=cmd_honeytokens)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())