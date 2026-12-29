<p align="center">
  <img src="assets/logo.svg" alt="Shield Universal" width="128" height="128">
</p>

<h1 align="center">Shield Universal</h1>

<p align="center"><strong>Harden your applications. Your source stays untouched.</strong></p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2367ff?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-16c9f5?style=flat-square">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-0-0b0e0d?style=flat-square">
  <img alt="Tests: 44 passing" src="https://img.shields.io/badge/tests-44%20passing-2ea043?style=flat-square">
  <img alt="Platforms: 7" src="https://img.shields.io/badge/platforms-7-ff5c35?style=flat-square">
</p>

---

**Shield Universal** is an open-source Python toolkit that prepares anti-reverse-engineering hardening for applications **you own or are authorised to modify**: web, Electron, Android, iOS/macOS, .NET, native (C/C++, Rust, Go) and installers.

It builds a hardened **working copy** in `shielded/`, leaving your source files and private manifests untouched — then hands the copy to your build chain and your external obfuscators.

> [!IMPORTANT]
> Shield **raises the cost of analysis**. It does not make reverse engineering impossible. By default it runs no third-party obfuscator; `protect --execute` can run `javascript-obfuscator` for you when it is installed. Secrets and valuable logic belong on a server.

## Why Shield Universal

- **Your source stays untouched.** `protect` never edits your project in place. It copies it to `shielded/` and works there.
- **Zero dependencies.** Python 3.9+ standard library only. No pip install, no virtualenv, no lockfile.
- **Optional execution.** With `--execute` (or `steps.execute`), `protect` runs `javascript-obfuscator` on the `.js` files of the copy when the tool is installed. Nothing is downloaded; other platforms get the exact manual command in the report.
- **Seven targets, one workflow.** Platform detection reads real project files — or you force it with `--platform`.
- **Honest by design.** Safe defaults (`string_encryption` is off), clear report, explicit limits, and a `verify` command that checks for leaks and leftovers.
- **Ownership gate.** `protect` refuses to run without `--i-own-this-code`.
- **Private stays private.** `honeytokens.json`, `watermark-builds.json` and `hits.json` are written outside the output and excluded from git.

## Quick start

```bash
# 1. Get Shield anywhere on your machine
git clone https://github.com/caribou38/shield-universal.git ~/tools/shield-universal

# 2. From the project you own
cd mon-projet
python ~/tools/shield-universal/shield.py init
python ~/tools/shield-universal/shield.py detect .

# 3. Prepare the hardened copy, then check it
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code
python ~/tools/shield-universal/shield.py verify ./shielded

# Optional: also run javascript-obfuscator on the .js files of the copy
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code --execute
```

On Windows, replace `~/tools` with a local path; the commands are otherwise identical.
Without `--i-own-this-code`, `protect` refuses to run. The output is always a subfolder of your project (`shielded/` by default).
`--execute` never installs or downloads anything: Shield looks for `javascript-obfuscator` on `PATH` only; a local `node_modules/.bin` copy is trusted only with `--allow-local-obfuscator`. The report lists the command for the other platforms.

## What `protect` does

| # | Step | What happens |
|---|---|---|
| 1 | **Server-side audit** | Reminder: secrets, licence decisions and valuable algorithms belong behind an authenticated API. |
| 2 | **Isolated copy** | Copies the project into `shielded/`, excluding `.git`, `node_modules`, `dist`, `build`, `.env`, Shield's own files and private manifests. The output folder is recreated cleanly on every run. |
| 3 | **Debug cleanup** | Removes `*.map`, `*.pdb`, `*.mdb`, `*.ids` and `*.dSYM` bundles from the copy. |
| 4 | **Sensitive literals** *(optional)* | Off by default. With `string_encryption` enabled, finds Stripe/AWS/Firebase-style secrets in JS/TS sources and rewrites them to `shieldDec("…")`; generates a decryption snippet. Public URLs are never rewritten. |
| 5 | **Decoys** | Generates inert, interdependent modules in `shielded/shield_decoys/` — TS/JS, Kotlin, Swift, C#, C++, Go, Rust, Python or generic. You reference them from a real entry point so they survive the build. |
| 6 | **Honeytokens** | Plants invalid decoy credentials in the copy, mixing shapes by default (AWS, Stripe-like, JWT-like, Firebase, Azure, GCP, generic). Their manifest `honeytokens.json` stays at your project root, never inside `shielded/`. |
| 7 | **Runtime, identity & report** | Writes optional anti-debug/integrity helpers (`shield_protection.*`), a build-identity constant (`shield_build_identity.*`), stages the external obfuscator config, logs the watermark in `watermark-builds.json` and writes `shield-report.md` with the remaining manual steps. |
| 8 | **External execution** *(optional)* | With `--execute` or `steps.execute`, runs `javascript-obfuscator` on the `.js` files of the copy when it is installed. On other platforms the report lists the command to run. |

## Supported platforms

| Platform | Detected from | What Shield prepares | External step | Status |
|---|---|---|---|---|
| **Web** | `package.json`, JS/TS files | Clean copy, TS/JS decoys, targeted secret replacement, `javascript-obfuscator.json`, runtime helpers | `javascript-obfuscator` (or `--execute`) | Preparation |
| **Electron** | `electron` in `package.json` | Same as Web, detected through dependencies | `javascript-obfuscator` (or `--execute`) + code signing | Preparation |
| **Android** | `build.gradle`, `AndroidManifest.xml` (nested projects included) | Kotlin decoys, `ShieldEnvironment.kt`, R8/ProGuard rules | R8 / ProGuard in Gradle | Preparation |
| **iOS / macOS** | `*.xcodeproj`, `Package.swift` | Swift decoys, `ShieldEnvironment.swift`, dSYM cleanup | Xcode stripping, private dSYM files | Preparation |
| **.NET** | `*.csproj`, `*.sln` | C# decoys, `ShieldEnvironment.cs`, `confuserex2.crproj` starter | ConfuserEx2 on the published assembly | Preparation |
| **Native** | `CMakeLists.txt`, `Cargo.toml`, `go.mod` | C/C++: decoy headers + decryption snippet. Rust/Go: decoys, identity constant, separate snippets and environment-signal runtime | O-LLVM / Tigress or toolchain stripping | C/C++ preparation · **Rust/Go**: signal helpers only — still no guarantee against a determined analyst |
| **Installers** | `*.iss`, `*.wixproj` | Prepared copy, decoys, helpers and integration report | Signing your MSI / DMG / deb / rpm | Preparation |

> [!NOTE]
> By default Shield **does not launch** any external obfuscator; `--execute` only covers `javascript-obfuscator` for Web/Electron. The bundled configs in `configs/` are starting points to adapt to your build, not guaranteed recipes. Per-platform notes live in [`docs/platforms/`](docs/platforms/) (currently in French). Generated helpers and identity files are written at the copy root and must be placed/wired into your build; the language is detected from your real sources (JS vs TS, Java vs Kotlin).

## CLI reference

| Command | Purpose |
|---|---|
| `shield.py init [--force]` | Create `shield.config.json` in the current folder. |
| `shield.py detect [PATH]` | Detect the project platform(s). |
| `shield.py protect --config FILE --project PATH --i-own-this-code [--platform …] [--execute] [--allow-local-obfuscator]` | Build the hardened copy. Platforms: `auto`, `web`, `android`, `ios`, `dotnet`, `electron`, `native`, `installer`. `--execute` also runs `javascript-obfuscator` when it is installed. |
| `shield.py verify PATH` | Structural check of a prepared copy: private-manifest leaks, stray tool files, unresolved `ENCRYPTED(` placeholders, missing report. |
| `shield.py audit PATH` | Audit a prepared copy: private files, debug artefacts, secrets in source/config files, internal URLs and embedded user paths. |
| `shield.py compare BEFORE AFTER` | Compare two directories (files, size, sensitive literals, decoys, protection files). |
| `shield.py encrypt --lang LANG --string S [--file F]` | Print encrypted strings and a decryption snippet. Languages: `js`, `ts`, `python`, `java`, `kotlin`, `swift`, `csharp`, `cpp`, `go`, `rust`. |
| `shield.py decoys --lang LANG --count N --out DIR [--seed S]` | Generate decoy modules in an empty folder. |
| `shield.py honeytokens --shape SHAPE --count N [--out FILE]` | Generate invalid honeytokens. Shapes: `aws`, `stripe-like`, `jwt-like`, `generic`, `firebase`, `azure`, `gcp`, `mixed`, or a comma-separated list. |

## Configuration

```json
{
  "project_name": "mon-app",
  "platform": "auto",
  "output": "./shielded",
  "keep_original": true,
  "clean": true,
  "seed": 7,
  "decoy_count": 12,
  "honeytoken_count": 5,
  "honeytoken_shape": "mixed",
  "watermark_id": null,
  "steps": {
    "server_side_audit": true,
    "strip_free_wins": true,
    "obfuscate": true,
    "string_encryption": false,
    "decoys": true,
    "honeytokens": true,
    "anti_tamper": true,
    "anti_debug": true,
    "watermark": true,
    "integrity_check": true,
    "audit": true,
    "execute": false
  }
}
```

| Key | Meaning |
|---|---|
| `platform` | `auto` or one of the seven platform identifiers. |
| `output` | Subfolder of the project where the copy is written. |
| `clean` | Recreate the output folder on each run. |
| `string_encryption` | Off by default. The key ships with the code: obfuscation, not a vault. |
| `decoy_count` / `honeytoken_count` | Number of decoy modules and planted tokens. |
| `honeytoken_shape` | Shape(s) used by `protect`: one name, a comma-separated list, or `mixed` (default, cycles through every shape). |
| `execute` | Under `steps`. Off by default. Runs `javascript-obfuscator` on the copy's `.js` files when installed. |
| `audit` | Under `steps`. On by default. Scans the copy for private files, debug artefacts, secret literals in source/config files, internal URLs and embedded user paths. |
| `execute_targets` | Optional top-level glob list (e.g. `["dist/**/*.js"]`) limiting `--execute` to final bundles. By default decoys and Shield artefacts are excluded. |
| `steps.*` | Enable or disable individual steps. |

## Verification and tests

```bash
python ~/tools/shield-universal/shield.py verify ./shielded
python -m unittest discover -s tests
```

`verify` is a structural check; it **never replaces compilation or functional tests**. The unit suite covers nested Android projects, output isolation and cleanup, public-URL preservation, secret replacement, Electron and native detection, all seven platform generators, staged obfuscator configs, mixed honeytoken shapes, optional external execution with a stub `javascript-obfuscator`, leak detection, the end-to-end CLI and the honeytoken listener.

The GitHub workflow in [`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs the suite on Linux (Python 3.9, 3.12, 3.14) and Windows (Python 3.12).

## Project layout

```text
shield-universal/
├── shield.py                 # CLI entry point
├── core/
│   ├── detector.py           # Platform detection (recursive, depth-limited)
│   ├── protector.py          # Orchestration, report, verify_output
│   ├── audit.py              # Sensitive artefact scan (private files, debug, secrets)
│   ├── measure.py            # Copy statistics and before/after compare
│   ├── executor.py           # Optional run of javascript-obfuscator (--execute)
│   ├── decoys.py             # Multi-language decoy generators
│   ├── string_encryptor.py   # XOR string snippets (10 languages)
│   ├── honeytokens.py        # Invalid credential generator
│   ├── anti_tamper.py        # Optional environment/integrity helpers
│   ├── injector.py           # Signal injection helpers
│   └── watermark.py          # Build identity constant
├── platforms/                # Per-platform configuration classes
├── configs/                  # Starter configs for external obfuscators
├── listener/                 # Dependency-free honeytoken listener + dashboard
├── client-sdk/               # Python and JavaScript reporting helpers
├── ci/                       # GitHub Actions and GitLab CI templates
├── docs/                     # Threat model and per-platform notes (FR)
├── tests/                    # unittest suite
├── assets/logo.svg           # Project logo
├── shield.config.example.json
├── SECURITY.md
├── SKILL.md
└── LICENSE
```

## Beyond `protect`

- **Honeytoken listener** — [`listener/`](listener/README.md): a standard-library HTTP server with an admin-protected dashboard. `POST /api/hit` accepts up to 16 KiB, is rate-limited to one request per second per IP, and stores only a SHA-256 hash of the reported token plus metadata. Reports are unauthenticated and forgeable: treat them as signals, never as grounds for automatic bans.
- **Client SDK** — [`client-sdk/`](client-sdk/): small Python and JavaScript helpers to report honeytoken usage and environment signals from your own code.
- **CI templates** — [`ci/`](ci/): starting workflows to prepare a hardened copy in CI and archive only `shielded/`.
- **Starter configs** — [`configs/`](configs/): `javascript-obfuscator.json`, `proguard-rules.pro`, `confuserex2.crproj`, shipped inside the package.

## Limits and threat model

- A key shipped to the client **remains extractable**, encrypted or not. String encryption buys time; it is not secret storage.
- Decoys can be identified and removed. Obfuscation slows analysis; it does not prevent it.
- People who run the app can observe its inputs, outputs and network calls. Move secrets, licence checks and valuable algorithms behind an authenticated server API.
- Runtime detection helpers are heuristics and can cause false positives. Never degrade service for legitimate users based on them alone.
- The only measure that matters is before/after on a real build: remaining sensitive literals, modules to inspect, size, compile time, runtime performance and test results. No effectiveness against a particular analyst is guaranteed without published measurements.

Read the full [threat model](docs/threat-model.md) (French) before using Shield in production.

## Contributing

Issues and pull requests are welcome. Please keep the project dependency-free, add a test for every behaviour change, and never commit real secrets or private manifests. Run `python -m unittest discover -s tests` before opening a PR.

## Security

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md). Never publish real `honeytokens.json`, `watermark-builds.json`, `hits.json` or IP logs.

## License

[MIT](LICENSE) © 2026 Shield Universal.

---

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>
