#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prépare une copie durcie sans modifier les sources du projet."""
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from core.anti_tamper import generate_anti_tamper
from core.decoys import generate_decoys
from core.detector import detect_project, native_language
from core.honeytokens import generate_honeytokens
from core.string_encryptor import encrypt_strings_for
from core.watermark import generate_watermark

LANGUAGES = {"web": "ts", "electron": "ts", "android": "kotlin", "ios": "swift", "dotnet": "csharp", "installer": "cpp"}
CONFIGS = {"web": "javascript-obfuscator.json", "electron": "javascript-obfuscator.json", "android": "proguard-rules.pro", "dotnet": "confuserex2.crproj"}
IGNORE_DIRS = {".git", ".idea", ".vscode", "__pycache__", "node_modules", "build", "dist", "shielded", "shield-universal", "listener", "client-sdk", ".venv", "venv"}
IGNORE_FILES = {"honeytokens.json", "hits.json", "watermark-builds.json", "shield.config.json", ".env", ".env.local", ".env.production"}
SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".kt", ".java", ".swift", ".cs", ".cpp", ".cc", ".go", ".rs"}
# Ne pas transformer les URLs publiques : elles ne sont pas nécessairement des secrets.
SECRET_PATTERN = re.compile(r"(?:sk_(?:live|test)_[A-Za-z0-9]+|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{20,})")
EXTENSIONS = {"ts": "ts", "js": "js", "kotlin": "kt", "swift": "swift", "csharp": "cs", "cpp": "hpp", "rust": "rs", "go": "go"}


def protect_project(config: dict, project_root: Path) -> bool:
    project_root = Path(project_root).resolve()
    output = Path(config.get("output", "./shielded"))
    if not output.is_absolute():
        output = project_root / output
    output = output.resolve()
    if output == project_root or project_root not in output.parents:
        print("[!] La sortie doit être un sous-dossier du projet.")
        return False

    platform = config.get("platform", "auto")
    if platform == "auto":
        found = detect_project(str(project_root))
        if len(found) != 1:
            print(f"[!] Plateforme ambiguë ou absente ({[item[0] for item in found]}). Utilisez --platform.")
            return False
        platform = found[0][0]
    config["platform"] = platform
    language = native_language(project_root) if platform == "native" else LANGUAGES.get(platform, "cpp")
    config["language"] = language
    steps = config.get("steps", {})
    print(f"[shield] Projet : {project_root}\n[shield] Plateforme : {platform} / {language}\n[shield] Sortie : {output}")

    if output.exists():
        if not config.get("clean", True):
            print("[!] La sortie existe déjà ; activez clean ou choisissez une autre sortie.")
            return False
        shutil.rmtree(output)
    output.mkdir(parents=True)
    _copy_project(project_root, output)

    if steps.get("server_side_audit", True):
        print("[1/7] Déplacez les secrets et la logique de valeur derrière une API authentifiée.")
    if steps.get("strip_free_wins", True):
        print(f"[2/7] {_strip_free_wins(output)} artefact(s) de débogage supprimé(s).")

    replaced = 0
    if steps.get("string_encryption", False):
        replaced = _encrypt_project_strings(output, language)
    print(f"[3/7] {replaced} fichier(s) avec littéraux sensibles transformés.")

    decoy_files = []
    if steps.get("decoys", True):
        decoy_files = generate_decoys(language, config.get("decoy_count", 12), str(output / "shield_decoys"), config.get("seed", 7))
    print(f"[4/7] {len(decoy_files)} modules leurres générés (intégration manuelle requise).")

    planted = _plant_honeytokens(project_root, output, language, config.get("honeytoken_count", 5)) if steps.get("honeytokens", True) else []
    print(f"[5/7] {len(planted)} honeytokens plantés ; manifeste privé hors de la sortie.")

    runtime_name = None
    if language in ("rust", "go"):
        print("[6/7] Pas de snippet runtime automatique pour ce langage natif ; voir le rapport.")
    elif any(steps.get(name, True) for name in ("anti_tamper", "anti_debug", "integrity_check")):
        runtime_name = f"shield_protection.{EXTENSIONS[language]}"
        (output / runtime_name).write_text(generate_anti_tamper(platform), encoding="utf-8")
        print(f"[6/7] Protections facultatives écrites : {runtime_name}")

    watermark_id = _apply_watermark(project_root, output, language, config.get("watermark_id")) if steps.get("watermark", True) else None
    if watermark_id:
        print(f"[7/7] Identité de build : {watermark_id}")
    if steps.get("obfuscate", True):
        _stage_obfuscation_config(output, platform)
    _write_report(output, config, language, runtime_name, watermark_id, planted)
    print(f"[+] Copie préparée : {output}\n[!] Vérifiez la compilation et l'intégration avant toute distribution.")
    return True


def _copy_project(source: Path, destination: Path) -> None:
    for item in source.iterdir():
        if item.name in IGNORE_DIRS or item.name in IGNORE_FILES or item.name == destination.name:
            continue
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(item, target, ignore=shutil.ignore_patterns(*IGNORE_DIRS, *IGNORE_FILES))
        elif item.is_file():
            shutil.copy2(item, target)


def _strip_free_wins(output: Path) -> int:
    removed = 0
    for pattern in ("*.map", "*.pdb", "*.mdb", "*.ids"):
        for path in output.rglob(pattern):
            if path.is_file():
                path.unlink()
                removed += 1
    for path in list(output.rglob("*.dSYM")):
        if path.is_dir():
            shutil.rmtree(path)
            removed += 1
    return removed


def _source_files(output: Path):
    for path in output.rglob("*"):
        if path.is_file() and path.suffix in SOURCE_SUFFIXES and "shield_decoys" not in path.parts:
            yield path


def _encrypt_project_strings(output: Path, language: str) -> int:
    candidates = set()
    for path in _source_files(output):
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.lstrip().startswith(("//", "#", "*", "/*")):
                continue
            candidates.update(SECRET_PATTERN.findall(line))
    if not candidates:
        return 0
    result = encrypt_strings_for(language, sorted(candidates))
    snippet_path = output / ("Shield.java" if language == "java" else "shield_strings/shield_strings.go" if language == "go" else f"shield_strings.{EXTENSIONS[language]}")
    snippet_path.parent.mkdir(parents=True, exist_ok=True)
    snippet_path.write_text(result["snippet"], encoding="utf-8")
    # Une réécriture automatique n'est sûre que pour les modules JS/TS simples.
    if language not in ("ts", "js"):
        return 0
    function_name = "shieldDec"
    replaced = 0
    for path in _source_files(output):
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        changed = False
        for index, line in enumerate(lines):
            if line.lstrip().startswith(("//", "#", "*", "/*")):
                continue
            for value, encrypted in result["encrypted"].items():
                new_line = line.replace(value, f'{function_name}("{encrypted}")')
                if new_line != line:
                    lines[index] = new_line
                    line = new_line
                    changed = True
        if changed:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            replaced += 1
    return replaced


def _plant_honeytokens(project_root: Path, output: Path, language: str, count: int) -> list:
    manifest = project_root / "honeytokens.json"
    records = generate_honeytokens("generic", count, str(manifest), quiet=True)
    latest = records[-count:]
    declaration = {
        "ts": 'export const shieldUnused{id} = "{token}";',
        "kotlin": 'internal const val shieldUnused{id} = "{token}"',
        "swift": 'let shieldUnused{id} = "{token}"',
        "csharp": 'internal const string shieldUnused{id} = "{token}";',
        "cpp": '[[maybe_unused]] static const char* shield_unused_{id} = "{token}";',
        "rust": '#[allow(dead_code)] pub const SHIELD_UNUSED_{id}: &str = "{token}";',
        "go": 'const shieldUnused{id} = "{token}"',
    }[language]
    lines = ["// Identifiants invalides, sans privilège, non référencés par l'application."]
    for record in latest:
        lines.append(declaration.format(id=record["id"].replace("-", "_").upper() if language == "rust" else record["id"].replace("-", "_"), token=record["token"]))
    content = "\n".join(lines) + "\n"
    artifact_path = output / f"legacy_credentials.{EXTENSIONS[language]}"
    if language == "csharp":
        content = "internal static class ShieldGenerated {\n" + "\n".join(lines[1:]) + "\n}\n"
    elif language == "go":
        artifact_path = output / "shield_artifacts" / "legacy_credentials.go"
        content = "package shieldartifacts\n\n" + content
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_text(content, encoding="utf-8")
    return latest


def _apply_watermark(project_root: Path, output: Path, language: str, supplied_id) -> str:
    watermark_id = generate_watermark(supplied_id)
    declaration = {
        "ts": f'export const shieldBuildIdentity = "{watermark_id}";',
        "kotlin": f'internal const val shieldBuildIdentity = "{watermark_id}"',
        "swift": f'let shieldBuildIdentity = "{watermark_id}"',
        "csharp": f'internal static class ShieldBuildIdentity {{ internal const string Value = "{watermark_id}"; }}',
        "cpp": f'[[maybe_unused]] static const char* shield_build_identity = "{watermark_id}";',
        "rust": f'#[allow(dead_code)] pub const SHIELD_BUILD_IDENTITY: &str = "{watermark_id}";',
        "go": f'const shieldBuildIdentity = "{watermark_id}"',
    }[language]
    identity_path = output / f"shield_build_identity.{EXTENSIONS[language]}"
    if language == "go":
        identity_path = output / "shield_artifacts" / "shield_build_identity.go"
        declaration = "package shieldartifacts\n\n" + declaration
    identity_path.parent.mkdir(parents=True, exist_ok=True)
    identity_path.write_text(declaration + "\n", encoding="utf-8")
    ledger = project_root / "watermark-builds.json"
    try:
        entries = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    except (OSError, json.JSONDecodeError):
        entries = []
    entries.append({"id": watermark_id, "created_at": datetime.now(timezone.utc).isoformat(), "language": language})
    ledger.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    return watermark_id


def _stage_obfuscation_config(output: Path, platform: str) -> None:
    name = CONFIGS.get(platform)
    if name:
        source = Path(__file__).resolve().parent.parent / "configs" / name
        if source.exists():
            shutil.copy2(source, output / name)


def _write_report(output: Path, config: dict, language: str, runtime_name, watermark_id, planted: list) -> None:
    lines = [
        "# Rapport shield", "", f"Plateforme : **{config['platform']}** ; langage : **{language}**.", "",
        "Cette sortie est une préparation, pas une build obfusquée.", "",
        f"- Leurres : {config.get('decoy_count', 12)} fichiers demandés ; intégration manuelle requise.",
        f"- Honeytokens : {len(planted)} plantés ; manifeste privé hors de la sortie.",
        f"- Protection runtime : {runtime_name or 'non générée pour ce langage'}.",
        f"- Identité de build : {watermark_id or 'désactivée'}.", "",
        "## À faire avant distribution",
        "1. Référencer les leurres et les protections choisies depuis les vrais points d'entrée.",
        "2. Examiner tout remplacement de littéral et importer le module de déchiffrement si nécessaire.",
        "3. Exécuter l'obfuscateur externe avec la configuration copiée, le cas échéant.",
        "4. Compiler, exécuter les tests et vérifier que les artefacts sont réellement inclus.",
        "5. Garder les symboles, cartes et manifestes privés hors des artefacts publics.", "",
        "## Limites", "Les leurres et l'obfuscation ralentissent l'analyse mais ne l'empêchent pas. Une clé livrée au client reste extractible.",
    ]
    (output / "shield-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_output(output: Path) -> list:
    """Contrôles structurels ; ne remplace jamais une compilation."""
    output = Path(output).resolve()
    failures = []
    if not output.is_dir():
        return ["sortie absente"]
    for forbidden in ("honeytokens.json", "watermark-builds.json", "hits.json", ".env", "shield-universal"):
        if (output / forbidden).exists():
            failures.append(f"artefact privé ou outil présent : {forbidden}")
    for path in output.rglob("*"):
        if path.is_file() and path.suffix in SOURCE_SUFFIXES:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "ENCRYPTED(" in text:
                failures.append(f"placeholder non résolu : {path.name}")
    if not (output / "shield-report.md").is_file():
        failures.append("rapport shield absent")
    return failures
