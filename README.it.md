<p align="center">
  <img src="assets/logo.svg" alt="Shield Universal" width="128" height="128">
</p>

<h1 align="center">Shield Universal</h1>

<p align="center"><strong>Rafforza le tue applicazioni. I sorgenti restano intatti.</strong></p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licenza: MIT" src="https://img.shields.io/badge/license-MIT-2367ff?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-16c9f5?style=flat-square">
  <img alt="Zero dipendenze" src="https://img.shields.io/badge/dependencies-0-0b0e0d?style=flat-square">
  <img alt="Test: 44 superati" src="https://img.shields.io/badge/tests-44%20passing-2ea043?style=flat-square">
  <img alt="Piattaforme: 7" src="https://img.shields.io/badge/platforms-7-ff5c35?style=flat-square">
</p>

---

**Shield Universal** è un toolkit Python open source che prepara il rafforzamento anti reverse engineering di applicazioni **che possiedi o sei autorizzato a modificare**: web, Electron, Android, iOS/macOS, .NET, native (C/C++, Rust, Go) e installer.

Crea una **copia di lavoro** rafforzata in `shielded/`, senza toccare i sorgenti né i manifest privati, poi la consegna alla tua toolchain e agli offuscatori esterni.

> [!IMPORTANT]
> Shield **aumenta il costo dell'analisi**. Non rende impossibile il reverse engineering. Di default non esegue alcun offuscatore di terze parti; `protect --execute` può lanciare `javascript-obfuscator` al posto tuo se è installato. Segreti e logica di valore restano sul server.

## Perché Shield Universal

- **I sorgenti restano intatti.** `protect` non modifica mai il progetto sul posto: lo copia in `shielded/` e lavora lì.
- **Zero dipendenze.** Solo la libreria standard di Python 3.9+. Niente pip install, niente virtualenv, niente lockfile.
- **Esecuzione opzionale.** Con `--execute` (o `steps.execute`), `protect` lancia `javascript-obfuscator` sui file `.js` della copia quando lo strumento è installato. Niente viene scaricato; per le altre piattaforme il report indica il comando esatto.
- **Sette target, un solo flusso.** Il rilevamento della piattaforma legge file reali del progetto — oppure la forzi con `--platform`.
- **Onesto per design.** Default sicuri (`string_encryption` disattivato), report chiaro, limiti espliciti e comando `verify` che cerca perdite e residui.
- **Gate di proprietà.** `protect` rifiuta di partire senza `--i-own-this-code`.
- **Il privato resta privato.** `honeytokens.json`, `watermark-builds.json` e `hits.json` vengono scritti fuori dall'output ed esclusi da git.

## Avvio rapido

```bash
# 1. Scarica Shield dove preferisci
git clone https://github.com/caribou38/shield-universal.git ~/tools/shield-universal

# 2. Dal progetto che possiedi
cd mon-projet
python ~/tools/shield-universal/shield.py init
python ~/tools/shield-universal/shield.py detect .

# 3. Prepara la copia rafforzata, poi controllala
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code
python ~/tools/shield-universal/shield.py verify ./shielded

# Opzionale: lanciare javascript-obfuscator anche sui file .js della copia
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code --execute
```

Su Windows sostituisci `~/tools` con un percorso locale; il resto dei comandi è identico.
Senza `--i-own-this-code`, `protect` rifiuta di partire. L'output è sempre una sottocartella del progetto (`shielded/` di default).
`--execute` non installa e non scarica nulla: Shield cerca `javascript-obfuscator` solo nel `PATH`; una copia locale in `node_modules/.bin` viene usata solo con `--allow-local-obfuscator`. Il report indica il comando per le altre piattaforme.

## Cosa fa `protect`

| # | Passo | Cosa succede |
|---|---|---|
| 1 | **Audit lato server** | Promemoria: segreti, decisioni di licenza e algoritmi di valore restano dietro un'API autenticata. |
| 2 | **Copia isolata** | Copia il progetto in `shielded/` escludendo `.git`, `node_modules`, `dist`, `build`, `.env`, i file di Shield e i manifest privati. La cartella di output viene ricreata pulita a ogni esecuzione. |
| 3 | **Pulizia** | Rimuove dalla copia `*.map`, `*.pdb`, `*.mdb`, `*.ids` e i bundle `*.dSYM`. |
| 4 | **Letterali sensibili** *(opzionale)* | Disattivato di default. Con `string_encryption`, individua alcuni formati di segreto (Stripe, AWS, Firebase) nei sorgenti JS/TS e li sostituisce con `shieldDec("…")`; genera uno snippet di decifratura. Gli URL pubblici non vengono mai riscritti. |
| 5 | **Esche** | Genera moduli inerti e interdipendenti in `shielded/shield_decoys/`: TS/JS, Kotlin, Swift, C#, C++, Go, Rust, Python o generici. Referenziali da un vero entry point per farli sopravvivere alla build. |
| 6 | **Honeytoken** | Inserisce credenziali fittizie non valide nella copia, mescolando le forme per default (AWS, Stripe-like, JWT-like, Firebase, Azure, GCP, generica). Il loro manifest `honeytokens.json` resta nella radice del progetto, mai in `shielded/`. |
| 7 | **Runtime, identità e report** | Scrive helper opzionali anti-debug/integrità (`shield_protection.*`), una costante di identità di build (`shield_build_identity.*`), copia la configurazione dell'offuscatore esterno, registra il watermark in `watermark-builds.json` e scrive `shield-report.md` con i passi manuali rimanenti. |
| 8 | **Esecuzione esterna** *(opzionale)* | Con `--execute` o `steps.execute`, lancia `javascript-obfuscator` sui file `.js` della copia quando è installato. Per le altre piattaforme il report elenca il comando da eseguire. |

## Piattaforme supportate

| Piattaforma | Rilevata da | Cosa prepara Shield | Passo esterno | Stato |
|---|---|---|---|---|
| **Web** | `package.json`, file JS/TS | Copia pulita, esche TS/JS, sostituzione mirata dei segreti, `javascript-obfuscator.json`, helper runtime | `javascript-obfuscator` (o `--execute`) | Preparazione |
| **Electron** | `electron` in `package.json` | Come Web, rilevato dalle dipendenze | `javascript-obfuscator` (o `--execute`) + firma | Preparazione |
| **Android** | `build.gradle`, `AndroidManifest.xml` (progetti annidati inclusi) | Esche Kotlin, `ShieldEnvironment.kt`, regole R8/ProGuard | R8 / ProGuard in Gradle | Preparazione |
| **iOS / macOS** | `*.xcodeproj`, `Package.swift` | Esche Swift, `ShieldEnvironment.swift`, pulizia dSYM | Stripping Xcode, dSYM privati | Preparazione |
| **.NET** | `*.csproj`, `*.sln` | Esche C#, `ShieldEnvironment.cs`, punto di partenza `confuserex2.crproj` | ConfuserEx2 sull'assembly pubblicata | Preparazione |
| **Nativo** | `CMakeLists.txt`, `Cargo.toml`, `go.mod` | C/C++: header esca + estratto di decifratura. Rust/Go: esche, costante di identità, snippet separati e runtime di segnali ambientali | O-LLVM / Tigress o stripping della toolchain | C/C++ preparazione · **Rust/Go**: solo helper di segnale — nessuna garanzia contro un analista determinato |
| **Installer** | `*.iss`, `*.wixproj` | Copia preparata, esche, helper e report di integrazione | Firma del tuo MSI / DMG / deb / rpm | Preparazione |

> [!NOTE]
> Di default Shield **non avvia alcun offuscatore esterno**; `--execute` copre solo `javascript-obfuscator` per Web/Electron. Le configurazioni in `configs/` sono punti di partenza da adattare alla tua build, non ricette garantite. Le note per piattaforma sono in [`docs/platforms/`](docs/platforms/) (in francese). Gli helper e i file di identità generati vengono scritti nella radice della copia e vanno posizionati/collegati nella tua build; il linguaggio viene rilevato dai tuoi sorgenti reali (JS vs TS, Java vs Kotlin).

## Riferimento CLI

| Comando | Scopo |
|---|---|
| `shield.py init [--force]` | Crea `shield.config.json` nella cartella corrente. |
| `shield.py detect [PERCORSO]` | Rileva la o le piattaforme del progetto. |
| `shield.py protect --config FILE --project PERCORSO --i-own-this-code [--platform …] [--execute] [--allow-local-obfuscator]` | Costruisce la copia rafforzata. Piattaforme: `auto`, `web`, `android`, `ios`, `dotnet`, `electron`, `native`, `installer`. `--execute` lancia anche `javascript-obfuscator` se installato. |
| `shield.py verify PERCORSO` | Controllo strutturale di una copia preparata: perdite di manifest privati, file dello strumento, placeholder `ENCRYPTED(` non risolti, report mancante. |
| `shield.py audit PERCORSO` | Controlla una copia preparata: file privati, artefatti di debug, segreti in sorgenti/config, URL interni e percorsi utente incorporati. |
| `shield.py compare PRIMA DOPO` | Confronta due cartelle (file, dimensione, letterali sensibili, esche, file di protezione). |
| `shield.py encrypt --lang LANG --string S [--file F]` | Stampa stringhe cifrate e uno snippet di decifratura. Linguaggi: `js`, `ts`, `python`, `java`, `kotlin`, `swift`, `csharp`, `cpp`, `go`, `rust`. |
| `shield.py decoys --lang LANG --count N --out DIR [--seed S]` | Genera moduli esca in una cartella vuota. |
| `shield.py honeytokens --shape FORMA --count N [--out FILE]` | Genera honeytoken non validi. Forme: `aws`, `stripe-like`, `jwt-like`, `generic`, `firebase`, `azure`, `gcp`, `mixed`, o un elenco separato da virgole. |

## Configurazione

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

| Chiave | Significato |
|---|---|
| `platform` | `auto` o uno dei sette identificatori di piattaforma. |
| `output` | Sottocartella del progetto in cui viene scritta la copia. |
| `clean` | Ricrea la cartella di output a ogni esecuzione. |
| `string_encryption` | Disattivato di default. La chiave viaggia con il codice: offuscamento, non una cassaforte. |
| `decoy_count` / `honeytoken_count` | Numero di moduli esca e di token inseriti. |
| `honeytoken_shape` | Forma/e usata/e da `protect`: un nome, un elenco separato da virgole, o `mixed` (default, cicla su tutte le forme). |
| `execute` | Sotto `steps`. Disattivato di default. Lancia `javascript-obfuscator` sui file `.js` della copia se installato. |
| `audit` | Sotto `steps`. Attivato di default. Scansiona la copia: file privati, artefatti di debug, segreti in sorgenti/config, URL interni e percorsi utente incorporati. |
| `execute_targets` | Elenco glob opzionale a livello radice (es. `["dist/**/*.js"]`) per limitare `--execute` ai bundle finali. Di default esche e artefatti Shield sono esclusi. |
| `steps.*` | Attiva o disattiva singoli passi. |

## Verifica e test

```bash
python ~/tools/shield-universal/shield.py verify ./shielded
python -m unittest discover -s tests
```

`verify` è un controllo strutturale; **non sostituisce mai compilazione o test funzionali**. La suite copre progetti Android annidati, isolamento e pulizia dell'output, preservazione degli URL pubblici, sostituzione dei segreti, rilevamento Electron e nativo, i generatori delle sette piattaforme, le config degli offuscatori copiate, le forme miste di honeytoken, l'esecuzione esterna opzionale con un finto `javascript-obfuscator`, il rilevamento di perdite, la CLI end-to-end e il listener degli honeytoken.

Il workflow GitHub in [`.github/workflows/tests.yml`](.github/workflows/tests.yml) esegue la suite su Linux (Python 3.9, 3.12, 3.14) e Windows (Python 3.12).

## Struttura del progetto

```text
shield-universal/
├── shield.py                 # Entry point CLI
├── core/
│   ├── detector.py           # Rilevamento piattaforma (ricorsivo, profondità limitata)
│   ├── protector.py          # Orchestrazione, report, verify_output
│   ├── audit.py              # Scansione artefatti sensibili (file privati, debug, segreti)
│   ├── measure.py            # Statistiche copia e confronto prima/dopo
│   ├── executor.py           # Esecuzione opzionale di javascript-obfuscator (--execute)
│   ├── decoys.py             # Generatori di esche multi-linguaggio
│   ├── string_encryptor.py   # Snippet XOR (10 linguaggi)
│   ├── honeytokens.py        # Generatore di credenziali non valide
│   ├── anti_tamper.py        # Helper opzionali ambiente/integrità
│   ├── injector.py           # Helper di iniezione segnali
│   └── watermark.py          # Costante di identità di build
├── platforms/                # Classi di configurazione per piattaforma
├── configs/                  # Config di partenza per offuscatori esterni
├── listener/                 # Listener honeytoken senza dipendenze + dashboard
├── client-sdk/               # Helper di segnalazione Python e JavaScript
├── ci/                       # Modelli GitHub Actions e GitLab CI
├── docs/                     # Modello di minaccia e note per piattaforma (FR)
├── tests/                    # Suite unittest
├── assets/logo.svg           # Logo del progetto
├── shield.config.example.json
├── SECURITY.md
├── SKILL.md
└── LICENSE
```

## Oltre `protect`

- **Listener honeytoken** — [`listener/`](listener/README.md): server HTTP in libreria standard con dashboard protetta da token admin. `POST /api/hit` accetta fino a 16 KiB, è limitato a una richiesta al secondo per IP e salva solo un hash SHA-256 del token segnalato più metadati. Le segnalazioni non sono autenticate e sono falsificabili: sono segnali, mai motivi di ban automatico.
- **SDK client** — [`client-sdk/`](client-sdk/): piccoli helper Python e JavaScript per segnalare l'uso di honeytoken e segnali d'ambiente dal tuo codice.
- **Modelli CI** — [`ci/`](ci/): workflow di partenza per preparare una copia rafforzata in CI e archiviare solo `shielded/`.
- **Config di partenza** — [`configs/`](configs/): `javascript-obfuscator.json`, `proguard-rules.pro`, `confuserex2.crproj`, incluse nel pacchetto.

## Limiti e modello di minaccia

- Una chiave consegnata al client **resta estraibile**, cifrata o no. La cifratura delle stringhe fa perdere tempo; non è una cassaforte.
- Le esche possono essere riconosciute ed eliminate. L'offuscamento rallenta l'analisi; non la impedisce.
- Chi esegue l'app osserva input, output e chiamate di rete. Sposta segreti, controlli di licenza e algoritmi di valore dietro un'API server autenticata.
- Gli helper di rilevamento ambiente sono euristiche e possono dare falsi positivi. Non degradare mai il servizio per utenti legittimi sulla loro sola base.
- L'unica misura che conta è il prima/dopo su una build reale: letterali sensibili rimasti, moduli da esaminare, dimensione, tempo di compilazione, prestazioni e risultati dei test. Nessuna efficacia contro un particolare analista è garantita senza misurazioni pubblicate.

Leggi il [modello di minaccia](docs/threat-model.md) completo (in francese) prima di usare Shield in produzione.

## Contribuire

Issue e pull request sono benvenute. Mantieni il progetto senza dipendenze, aggiungi un test per ogni cambio di comportamento e non committare mai segreti reali o manifest privati. Esegui `python -m unittest discover -s tests` prima di aprire una PR.

## Sicurezza

Segnala le vulnerabilità in privato come descritto in [SECURITY.md](SECURITY.md). Non pubblicare mai `honeytokens.json`, `watermark-builds.json`, `hits.json` o log IP reali.

## Licenza

[MIT](LICENSE) © 2026 Shield Universal.

---

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>
