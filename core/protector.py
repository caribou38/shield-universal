#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare a hardened copy without ever modifying the project sources."""
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from core.anti_tamper import generate_anti_tamper
from core.audit import audit_copy, is_private_file_name, render_audit
from core.decoys import generate_decoys
from core.detector import detect_project, native_language
from core.executor import TEMP_SUFFIX, execute_obfuscator, execution_report_lines
from core.honeytokens import generate_honeytokens
from core.measure import measure_dir
from core.string_encryptor import encrypt_strings_for
from core.watermark import generate_watermark

LANGUAGES = {"web": "ts", "electron": "ts", "android": "kotlin", "ios": "swift", "dotnet": "csharp", "installer": "cpp"}
CONFIGS = {"web": "javascript-obfuscator.json", "electron": "javascript-obfuscator.json", "android": "proguard-rules.pro", "dotnet": "confuserex2.crproj"}
IGNORE_DIRS = {".git", ".idea", ".vscode", "__pycache__", "node_modules", "build", "dist", "shielded", "shield-universal", "listener", "client-sdk", ".venv", "venv"}
IGNORE_FILES = {"honeytokens.json", "hits.json", "watermark-builds.json", "shield.config.json", ".env", ".env.local", ".env.production"}
SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".kt", ".java", ".swift", ".cs", ".cpp", ".cc", ".go", ".rs"}
# Never rewrite public URLs: they are not necessarily secrets.
SECRET_PATTERN = re.compile(r"(?:sk_(?:live|test)_[A-Za-z0-9]+|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{20,})")
EXTENSIONS = {"ts": "ts", "js": "js", "kotlin": "kt", "swift": "swift", "csharp": "cs", "cpp": "hpp", "rust": "rs", "go": "go"}


def protect_project(config: dict, project_root: Path) -> bool:
    project_root = Path(project_root).resolve()
    output = Path(config.get("output", "./shielded"))
    if not output.is_absolute():
        output = project_root / output
    output = output.resolve()
    if output == project_root or project_root not in output.parents:
        print("[!] The output must be a subfolder of the project.")
        return False

    platform = config.get("platform", "auto")
    if platform == "auto":
        found = detect_project(str(project_root))
        if len(found) != 1:
            print(f"[!] Ambiguous or missing platform ({[item[0] for item in found]}). Use --platform.")
            return False
        platform = found[0][0]
    config["platform"] = platform
    language = native_language(project_root) if platform == "native" else LANGUAGES.get(platform, "cpp")
    config["language"] = language
    steps = config.get("steps", {})
    print(f"[shield] Project: {project_root}\n[shield] Platform: {platform} / {language}\n[shield] Output: {output}")

    if output.exists():
        if not config.get("clean", True):
            print("[!] The output already exists; enable clean or pick another output folder.")
            return False
        shutil.rmtree(output)
    output.mkdir(parents=True)
    _copy_project(project_root, output)

    if steps.get("server_side_audit", True):
        print("[1/7] Move secrets and valuable logic behind an authenticated API.")
    if steps.get("strip_free_wins", True):
        print(f"[2/7] {_strip_free_wins(output)} debug artefact(s) removed.")

    replaced = 0
    if steps.get("string_encryption", False):
        replaced = _encrypt_project_strings(output, language)
    print(f"[3/7] {replaced} file(s) with sensitive literals transformed.")

    decoy_files = []
    if steps.get("decoys", True):
        decoy_files = generate_decoys(language, config.get("decoy_count", 12), str(output / "shield_decoys"), config.get("seed", 7))
    print(f"[4/7] {len(decoy_files)} decoy module(s) generated (manual wiring required).")

    planted = []
    if steps.get("honeytokens", True):
        planted = _plant_honeytokens(
            project_root, output, language,
            config.get("honeytoken_count", 5), config.get("honeytoken_shape", "mixed"),
        )
    print(f"[5/7] {len(planted)} honeytoken(s) planted; private manifest outside the output.")

    runtime_name = None
    if language in ("rust", "go"):
        print("[6/7] No automatic runtime snippet for this native language; see the report.")
    elif any(steps.get(name, True) for name in ("anti_tamper", "anti_debug", "integrity_check")):
        runtime_name = f"shield_protection.{EXTENSIONS[language]}"
        (output / runtime_name).write_text(generate_anti_tamper(platform), encoding="utf-8")
        print(f"[6/7] Optional protections written: {runtime_name}")

    watermark_id = _apply_watermark(project_root, output, language, config.get("watermark_id")) if steps.get("watermark", True) else None
    if watermark_id:
        print(f"[7/7] Build identity: {watermark_id}")
    if steps.get("obfuscate", True):
        _stage_obfuscation_config(output, platform)

    execution = None
    if steps.get("execute", False):
        targets = config.get("obfuscate_targets") or config.get("execute_targets")
        execution = execute_obfuscator(platform, output, project_root, targets=targets)
        for line in execution_report_lines(execution):
            print(f"[exec] {line}")

    stats = measure_dir(output)
    audit_findings = audit_copy(output) if steps.get("audit", True) else []
    if audit_findings:
        high = sum(1 for f in audit_findings if f["severity"] == "high")
        medium = sum(1 for f in audit_findings if f["severity"] == "medium")
        print(f"[audit] {len(audit_findings)} finding(s) ({high} high, {medium} medium). See shield-report.md.")

    _write_report(output, config, language, runtime_name, watermark_id, planted, execution, stats, audit_findings)
    print(f"[+] Copy prepared: {output}\n[!] Review compilation and wiring before any distribution.")
    return True


def _is_ignored_name(name: str) -> bool:
    return name in IGNORE_DIRS or name in IGNORE_FILES or is_private_file_name(name)


def _copy_project(source: Path, destination: Path) -> None:
    destination_resolved = destination.resolve()

    def _ignore(directory, names):
        ignored = []
        for name in names:
            candidate = Path(directory) / name
            try:
                resolved = candidate.resolve()
            except OSError:
                resolved = None
            if resolved == destination_resolved or _is_ignored_name(name) or candidate.is_symlink():
                ignored.append(name)
        return ignored

    for item in source.iterdir():
        if _is_ignored_name(item.name) or item.name == destination.name or item.is_symlink():
            continue
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(item, target, ignore=_ignore)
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
    # Automatic rewriting is only safe for simple JS/TS modules.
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
            # Wire shieldDec automatically so the copy still resolves; without
            # this the rewritten call sites would reference an undefined name.
            try:
                is_snippet = path.resolve() == snippet_path.resolve()
            except OSError:
                is_snippet = False
            text = "\n".join(lines)
            already_wired = bool(re.search(r"import[^\n]*\bshieldDec\b", text) or re.search(r"function\s+shieldDec\b", text))
            if not is_snippet and not already_wired:
                rel = os.path.relpath(snippet_path.with_suffix(""), path.parent).replace(os.sep, "/")
                if not rel.startswith("."):
                    rel = "./" + rel
                insert_at = 1 if lines and lines[0].startswith("#!") else 0
                lines.insert(insert_at, f'import {{ shieldDec }} from "{rel}";')
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            replaced += 1
    return replaced


def _plant_honeytokens(project_root: Path, output: Path, language: str, count: int, shape: str = "mixed") -> list:
    manifest = project_root / "honeytokens.json"
    records = generate_honeytokens(shape, count, str(manifest), quiet=True)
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
    lines = ["// Invalid credentials: no privileges, not referenced by the application."]
    for record in latest:
        token_id = record["id"].replace("-", "_").upper() if language == "rust" else record["id"].replace("-", "_")
        lines.append(declaration.format(id=token_id, token=record["token"]))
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


def _write_report(output: Path, config: dict, language: str, runtime_name, watermark_id, planted: list, execution=None, stats=None, audit_findings=None) -> None:
    exec_lines = execution_report_lines(execution)
    stats = stats or {}
    audit_findings = audit_findings or []
    lines = [
        "# Shield report", "", f"Platform: **{config['platform']}**; language: **{language}**.", "",
        "This output is a preparation, not a fully obfuscated build.", "",
        f"- Decoys: {config.get('decoy_count', 12)} file(s) requested; manual wiring required.",
        f"- Honeytokens: {len(planted)} planted; private manifest outside the output.",
        f"- Runtime protection: {runtime_name or 'not generated for this language'}.",
        f"- Build identity: {watermark_id or 'disabled'}.",
        "- " + exec_lines[0],
    ]
    lines += ["  " + line.strip() for line in exec_lines[1:]]
    lines += [
        "",
        "## Copy statistics",
        f"- Files (excluding this report): {stats.get('files', '-')}",
        f"- Total size (excluding this report): {stats.get('size_bytes', '-')} bytes",
        f"- Source files: {stats.get('source_files', '-')}",
        f"- Sensitive literals remaining: {stats.get('sensitive_literals', '-')}",
        f"- Decoy files: {stats.get('decoy_files', '-')}",
        f"- Protection / identity files: {stats.get('protection_files', '-')}",
        f"- Obfuscator config staged: {'yes' if stats.get('obfuscator_config_staged') else 'no'}",
    ]
    lines += render_audit(audit_findings)
    lines += [
        "",
        "## Before distributing",
        "1. Wire the decoys and the chosen protections from real entry points.",
        "2. Review any literal replacement; JS/TS files are wired to `shieldDec` automatically, other languages need manual wiring of the generated snippet.",
        "3. Run the external obfuscator with the staged config if it did not run automatically.",
        "4. Compile, run your tests and check that the artefacts are really included.",
        "5. Keep symbols, source maps and private manifests out of public artefacts.", "",
        "## Limits",
        "Decoys and obfuscation slow analysis down; they do not prevent it. A key shipped to the client remains extractable.",
    ]
    (output / "shield-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_output(output: Path) -> list:
    """Structural checks only; they never replace a compilation."""
    output = Path(output).resolve()
    failures = []
    if not output.is_dir():
        return ["output folder missing"]
    for forbidden in ("honeytokens.json", "watermark-builds.json", "hits.json", "shield-universal"):
        if (output / forbidden).exists():
            failures.append(f"private artefact or tool present: {forbidden}")
    for path in output.rglob("*"):
        if not path.is_file():
            continue
        if is_private_file_name(path.name):
            failures.append(f"private file present: {path.relative_to(output).as_posix()}")
        elif path.name.endswith(TEMP_SUFFIX):
            failures.append(f"leftover temporary file: {path.name}")
        elif path.suffix in SOURCE_SUFFIXES:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "ENCRYPTED(" in text:
                failures.append(f"unresolved placeholder: {path.name}")
    if not (output / "shield-report.md").is_file():
        failures.append("shield report missing")
    return failures
