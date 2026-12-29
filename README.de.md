<p align="center">
  <img src="assets/logo.svg" alt="Shield Universal" width="128" height="128">
</p>

<h1 align="center">Shield Universal</h1>

<p align="center"><strong>Härte deine Anwendungen. Dein Quellcode bleibt unangetastet.</strong></p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Lizenz: MIT" src="https://img.shields.io/badge/license-MIT-2367ff?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-16c9f5?style=flat-square">
  <img alt="Keine Abhängigkeiten" src="https://img.shields.io/badge/dependencies-0-0b0e0d?style=flat-square">
  <img alt="Tests: 44 bestanden" src="https://img.shields.io/badge/tests-44%20passing-2ea043?style=flat-square">
  <img alt="Plattformen: 7" src="https://img.shields.io/badge/platforms-7-ff5c35?style=flat-square">
</p>

---

**Shield Universal** ist ein Open-Source-Python-Toolkit, das die Anti-Reverse-Engineering-Härtung von Anwendungen vorbereitet, **die dir gehören oder die du ändern darfst**: Web, Electron, Android, iOS/macOS, .NET, Native (C/C++, Rust, Go) und Installer.

Es erstellt eine gehärtete **Arbeitskopie** in `shielded/`, lässt Quellcode und private Manifeste unangetastet und übergibt die Kopie dann an deine Build-Chain und deine externen Obfuskatoren.

> [!IMPORTANT]
> Shield **erhöht den Analyseaufwand**. Es macht Reverse Engineering nicht unmöglich. Standardmäßig führt es keinen Drittanbieter-Obfuskator aus; `protect --execute` kann `javascript-obfuscator` für dich starten, wenn er installiert ist. Secrets und wertvolle Logik gehören auf einen Server.

## Warum Shield Universal

- **Dein Quellcode bleibt unangetastet.** `protect` bearbeitet dein Projekt nie direkt, sondern kopiert es nach `shielded/` und arbeitet dort.
- **Keine Abhängigkeiten.** Nur die Python-3.9+-Standardbibliothek. Kein pip install, kein virtualenv, keine Lockdatei.
- **Optionale Ausführung.** Mit `--execute` (oder `steps.execute`) startet `protect` `javascript-obfuscator` auf den `.js`-Dateien der Kopie, wenn das Werkzeug installiert ist. Nichts wird heruntergeladen; für die anderen Plattformen nennt der Report den genauen Befehl.
- **Sieben Ziele, ein Workflow.** Die Plattformerkennung liest echte Projektdateien – oder du erzwingst sie mit `--platform`.
- **Ehrlich von Grund auf.** Sichere Standardwerte (`string_encryption` ist aus), klarer Report, offene Grenzen und ein `verify`-Befehl, der nach Lecks und Resten sucht.
- **Eigentums-Schranke.** `protect` läuft nicht ohne `--i-own-this-code`.
- **Privat bleibt privat.** `honeytokens.json`, `watermark-builds.json` und `hits.json` werden außerhalb der Ausgabe geschrieben und von git ausgeschlossen.

## Schnellstart

```bash
# 1. Shield irgendwo auf deinem Rechner holen
git clone https://github.com/caribou38/shield-universal.git ~/tools/shield-universal

# 2. Aus dem Projekt, das dir gehört
cd mon-projet
python ~/tools/shield-universal/shield.py init
python ~/tools/shield-universal/shield.py detect .

# 3. Gehärtete Kopie vorbereiten und prüfen
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code
python ~/tools/shield-universal/shield.py verify ./shielded

# Optional: javascript-obfuscator auch auf den .js-Dateien der Kopie ausführen
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code --execute
```

Ersetze unter Windows `~/tools` durch einen lokalen Pfad; der Rest der Befehle bleibt gleich.
Ohne `--i-own-this-code` verweigert `protect` den Lauf. Die Ausgabe ist immer ein Unterordner deines Projekts (`shielded/` standardmäßig).
`--execute` installiert und lädt nichts herunter: Shield sucht `javascript-obfuscator` nur im `PATH`; eine lokale Kopie in `node_modules/.bin` wird nur mit `--allow-local-obfuscator` verwendet. Der Report nennt den Befehl für die anderen Plattformen.

## Was `protect` macht

| # | Schritt | Was passiert |
|---|---|---|
| 1 | **Server-seitiges Audit** | Erinnerung: Secrets, Lizenzentscheidungen und wertvolle Algorithmen gehören hinter eine authentifizierte API. |
| 2 | **Isolierte Kopie** | Kopiert das Projekt nach `shielded/` – ohne `.git`, `node_modules`, `dist`, `build`, `.env`, Shields eigene Dateien und private Manifeste. Der Ausgabeordner wird bei jedem Lauf sauber neu angelegt. |
| 3 | **Bereinigung** | Entfernt `*.map`, `*.pdb`, `*.mdb`, `*.ids` und `*.dSYM`-Pakete aus der Kopie. |
| 4 | **Sensible Literale** *(optional)* | Standardmäßig aus. Mit `string_encryption` findet Shield einige Secret-Formate (Stripe, AWS, Firebase) in JS/TS-Quellen und ersetzt sie durch `shieldDec("…")`; ein Entschlüsselungs-Snippet wird erzeugt. Öffentliche URLs werden nie umgeschrieben. |
| 5 | **Decoys** | Erzeugt inerte, voneinander abhängige Module in `shielded/shield_decoys/`: TS/JS, Kotlin, Swift, C#, C++, Go, Rust, Python oder generisch. Referenziere sie aus einem echten Entry Point, damit sie den Build überleben. |
| 6 | **Honeytokens** | Pflanzt ungültige Köder-Zugangsdaten in die Kopie, standardmäßig mit gemischten Formen (AWS, Stripe-like, JWT-like, Firebase, Azure, GCP, generisch). Ihr Manifest `honeytokens.json` bleibt im Projektstamm, nie in `shielded/`. |
| 7 | **Runtime, Identität & Report** | Schreibt optionale Anti-Debug-/Integritätshelfer (`shield_protection.*`), eine Build-Identität als Konstante (`shield_build_identity.*`), kopiert die Konfiguration des externen Obfuskators, protokolliert das Watermark in `watermark-builds.json` und erstellt `shield-report.md` mit den verbleibenden manuellen Schritten. |
| 8 | **Externe Ausführung** *(optional)* | Mit `--execute` oder `steps.execute` startet Shield `javascript-obfuscator` auf den `.js`-Dateien der Kopie, wenn er installiert ist. Für die anderen Plattformen nennt der Report den auszuführenden Befehl. |

## Unterstützte Plattformen

| Plattform | Erkannt an | Was Shield vorbereitet | Externer Schritt | Status |
|---|---|---|---|---|
| **Web** | `package.json`, JS/TS-Dateien | Bereinigte Kopie, TS/JS-Decoys, gezielter Secret-Ersatz, `javascript-obfuscator.json`, Runtime-Helfer | `javascript-obfuscator` (oder `--execute`) | Vorbereitung |
| **Electron** | `electron` in `package.json` | Wie Web, erkannt über Abhängigkeiten | `javascript-obfuscator` (oder `--execute`) + Signierung | Vorbereitung |
| **Android** | `build.gradle`, `AndroidManifest.xml` (auch verschachtelte Projekte) | Kotlin-Decoys, `ShieldEnvironment.kt`, R8/ProGuard-Regeln | R8 / ProGuard in Gradle | Vorbereitung |
| **iOS / macOS** | `*.xcodeproj`, `Package.swift` | Swift-Decoys, `ShieldEnvironment.swift`, dSYM-Bereinigung | Xcode-Stripping, private dSYM-Dateien | Vorbereitung |
| **.NET** | `*.csproj`, `*.sln` | C#-Decoys, `ShieldEnvironment.cs`, Startpunkt `confuserex2.crproj` | ConfuserEx2 auf der veröffentlichten Assembly | Vorbereitung |
| **Nativ** | `CMakeLists.txt`, `Cargo.toml`, `go.mod` | C/C++: Decoy-Header + Entschlüsselungs-Snippet. Rust/Go: Decoys, Identitätskonstante, separate Snippets und Umgebungssignal-Runtime | O-LLVM / Tigress oder Stripping der Toolchain | C/C++ Vorbereitung · **Rust/Go**: nur Signalhelfer — keine Garantie gegen einen entschlossenen Analysten |
| **Installer** | `*.iss`, `*.wixproj` | Vorbereitete Kopie, Decoys, Helfer und Integrationsbericht | Signierung deiner MSI / DMG / deb / rpm | Vorbereitung |

> [!NOTE]
> Standardmäßig **startet Shield keinen externen Obfuskator**; `--execute` deckt nur `javascript-obfuscator` für Web/Electron ab. Die Konfigurationen in `configs/` sind Startpunkte, die du an deinen Build anpasst – keine garantierten Rezepte. Plattformspezifische Hinweise stehen in [`docs/platforms/`](docs/platforms/) (auf Französisch). Generierte Helfer- und Identitätsdateien werden in der Wurzel der Kopie abgelegt und müssen in deinen Build eingeordnet/verbunden werden; die Sprache wird aus deinen echten Quellen erkannt (JS vs TS, Java vs Kotlin).

## CLI-Referenz

| Befehl | Zweck |
|---|---|
| `shield.py init [--force]` | Legt `shield.config.json` im aktuellen Ordner an. |
| `shield.py detect [PFAD]` | Erkennt die Projektplattform(en). |
| `shield.py protect --config DATEI --project PFAD --i-own-this-code [--platform …] [--execute] [--allow-local-obfuscator]` | Erstellt die gehärtete Kopie. Plattformen: `auto`, `web`, `android`, `ios`, `dotnet`, `electron`, `native`, `installer`. `--execute` startet zusätzlich `javascript-obfuscator`, wenn installiert. |
| `shield.py verify PFAD` | Strukturprüfung einer vorbereiteten Kopie: Lecks privater Manifeste, Tool-Dateien, ungelöste `ENCRYPTED(`-Platzhalter, fehlender Report. |
| `shield.py audit PFAD` | Prüfe eine vorbereitete Kopie: private Dateien, Debug-Artefakte, Secrets in Quellen/Konfigs, interne URLs und eingebettete Nutzerpfade. |
| `shield.py compare VORHER NACHHER` | Vergleiche zwei Ordner (Dateien, Größe, sensible Literale, Decoys, Schutzdateien). |
| `shield.py encrypt --lang LANG --string S [--file F]` | Gibt verschlüsselte Strings und ein Entschlüsselungs-Snippet aus. Sprachen: `js`, `ts`, `python`, `java`, `kotlin`, `swift`, `csharp`, `cpp`, `go`, `rust`. |
| `shield.py decoys --lang LANG --count N --out ORDNER [--seed S]` | Erzeugt Decoy-Module in einem leeren Ordner. |
| `shield.py honeytokens --shape FORM --count N [--out DATEI]` | Erzeugt ungültige Honeytokens. Formen: `aws`, `stripe-like`, `jwt-like`, `generic`, `firebase`, `azure`, `gcp`, `mixed` oder eine kommagetrennte Liste. |

## Konfiguration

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

| Schlüssel | Bedeutung |
|---|---|
| `platform` | `auto` oder eine der sieben Plattformkennungen. |
| `output` | Unterordner des Projekts, in den die Kopie geschrieben wird. |
| `clean` | Legt den Ausgabeordner bei jedem Lauf neu an. |
| `string_encryption` | Standardmäßig aus. Der Schlüssel wird mit dem Code ausgeliefert: Obfuskierung, kein Tresor. |
| `decoy_count` / `honeytoken_count` | Anzahl der Decoy-Module und gepflanzten Token. |
| `honeytoken_shape` | Von `protect` verwendete Form(en): ein Name, eine kommagetrennte Liste oder `mixed` (Standard, durchläuft alle Formen). |
| `execute` | Unter `steps`. Standardmäßig aus. Startet `javascript-obfuscator` auf den `.js`-Dateien der Kopie, wenn installiert. |
| `audit` | Unter `steps`. Standardmäßig an. Scannt die Kopie auf private Dateien, Debug-Artefakte, Secrets in Quellen/Konfigs, interne URLs und eingebettete Nutzerpfade. |
| `execute_targets` | Optionale Glob-Liste auf oberster Ebene (z. B. `["dist/**/*.js"]`) begrenzt `--execute` auf die finalen Bundles. Standardmäßig sind Decoys und Shield-Artefakte ausgeschlossen. |
| `steps.*` | Einzelne Schritte ein- oder ausschalten. |

## Prüfung und Tests

```bash
python ~/tools/shield-universal/shield.py verify ./shielded
python -m unittest discover -s tests
```

`verify` ist eine Strukturprüfung; sie **ersetzt nie Kompilierung oder Funktionstests**. Die Testsuite deckt verschachtelte Android-Projekte, Isolation und Bereinigung der Ausgabe, Erhalt öffentlicher URLs, Secret-Ersetzung, Electron- und Native-Erkennung, die Generatoren aller sieben Plattformen, kopierte Obfuskator-Konfigs, gemischte Honeytoken-Formen, die optionale externe Ausführung mit einem Fake-`javascript-obfuscator`, Leckerkennung, die CLI von Ende zu Ende und den Honeytoken-Listener ab.

Der GitHub-Workflow in [`.github/workflows/tests.yml`](.github/workflows/tests.yml) führt die Suite unter Linux (Python 3.9, 3.12, 3.14) und Windows (Python 3.12) aus.

## Projektstruktur

```text
shield-universal/
├── shield.py                 # CLI-Einstiegspunkt
├── core/
│   ├── detector.py           # Plattformerkennung (rekursiv, tiefenbegrenzt)
│   ├── protector.py          # Orchestrierung, Report, verify_output
│   ├── audit.py              # Scan auf sensible Artefakte (private Dateien, Debug, Secrets)
│   ├── measure.py            # Kopiestatistik und Vorher/Nachher-Vergleich
│   ├── executor.py           # Optionale Ausführung von javascript-obfuscator (--execute)
│   ├── decoys.py             # Decoy-Generatoren für mehrere Sprachen
│   ├── string_encryptor.py   # XOR-Snippets (10 Sprachen)
│   ├── honeytokens.py        # Generator ungültiger Zugangsdaten
│   ├── anti_tamper.py        # Optionale Umgebungs-/Integritätshelfer
│   ├── injector.py           # Helfer zur Signal-Injektion
│   └── watermark.py          # Build-Identitätskonstante
├── platforms/                # Konfigurationsklassen pro Plattform
├── configs/                  # Startkonfigurationen für externe Obfuskatoren
├── listener/                 # Abhängigkeitsfreier Honeytoken-Listener + Dashboard
├── client-sdk/               # Melde-Helfer für Python und JavaScript
├── ci/                       # GitHub-Actions- und GitLab-CI-Vorlagen
├── docs/                     # Threat Model und Plattformhinweise (FR)
├── tests/                    # unittest-Suite
├── assets/logo.svg           # Projektlogo
├── shield.config.example.json
├── SECURITY.md
├── SKILL.md
└── LICENSE
```

## Über `protect` hinaus

- **Honeytoken-Listener** — [`listener/`](listener/README.md): HTTP-Server nur mit Standardbibliothek und Admin-geschütztem Dashboard. `POST /api/hit` nimmt bis 16 KiB an, ist auf eine Anfrage pro Sekunde und IP begrenzt und speichert nur einen SHA-256-Hash des gemeldeten Tokens plus Metadaten. Meldungen sind nicht authentifiziert und fälschbar: Sie sind Signale, nie Grund für automatische Sperren.
- **Client-SDK** — [`client-sdk/`](client-sdk/): kleine Python- und JavaScript-Helfer, um Honeytoken-Nutzung und Umgebungssignale aus deinem eigenen Code zu melden.
- **CI-Vorlagen** — [`ci/`](ci/): Start-Workflows, um eine gehärtete Kopie in der CI vorzubereiten und nur `shielded/` zu archivieren.
- **Startkonfigurationen** — [`configs/`](configs/): `javascript-obfuscator.json`, `proguard-rules.pro`, `confuserex2.crproj`, im Paket enthalten.

## Grenzen und Threat Model

- Ein Schlüssel, der beim Client landet, **bleibt extrahierbar** – verschlüsselt oder nicht. String-Verschlüsselung kostet Zeit; sie ist kein Tresor.
- Decoys lassen sich erkennen und entfernen. Obfuskierung verlangsamt die Analyse; sie verhindert sie nicht.
- Wer die App ausführt, sieht Eingaben, Ausgaben und Netzwerkaufrufe. Verschiebe Secrets, Lizenzprüfungen und wertvolle Algorithmen hinter eine authentifizierte Server-API.
- Umgebungserkennung sind Heuristiken und können Fehlalarme auslösen. Verschlechtere den Dienst für legitime Nutzer nie allein deshalb.
- Die einzige relevante Messung ist Vorher/Nachher an einem echten Build: verbleibende sensible Literale, zu prüfende Module, Größe, Kompilierzeit, Laufzeitverhalten und Testergebnisse. Ohne veröffentlichte Messungen ist keine Wirksamkeit gegen einen bestimmten Analysten garantiert.

Lies vor dem Produktiveinsatz das vollständige [Threat Model](docs/threat-model.md) (auf Französisch).

## Mitwirken

Issues und Pull Requests sind willkommen. Halte das Projekt abhängigkeitsfrei, ergänze für jede Verhaltensänderung einen Test und committe nie echte Secrets oder private Manifeste. Führe `python -m unittest discover -s tests` aus, bevor du einen PR öffnest.

## Sicherheit

Melde Schwachstellen privat wie in [SECURITY.md](SECURITY.md) beschrieben. Veröffentliche nie echte `honeytokens.json`, `watermark-builds.json`, `hits.json` oder IP-Logs.

## Lizenz

[MIT](LICENSE) © 2026 Shield Universal.

---

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>
