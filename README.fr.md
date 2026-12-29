<p align="center">
  <img src="assets/logo.svg" alt="Shield Universal" width="128" height="128">
</p>

<h1 align="center">Shield Universal</h1>

<p align="center"><strong>Durcissez vos applications. Vos sources restent intactes.</strong></p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licence : MIT" src="https://img.shields.io/badge/license-MIT-2367ff?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-16c9f5?style=flat-square">
  <img alt="Zéro dépendance" src="https://img.shields.io/badge/dependencies-0-0b0e0d?style=flat-square">
  <img alt="Tests : 44 réussis" src="https://img.shields.io/badge/tests-44%20passing-2ea043?style=flat-square">
  <img alt="Plateformes : 7" src="https://img.shields.io/badge/platforms-7-ff5c35?style=flat-square">
</p>

---

**Shield Universal** est une boîte à outils Python open source qui prépare le durcissement anti-reverse engineering d'applications **que vous possédez ou êtes autorisé à modifier** : Web, Electron, Android, iOS/macOS, .NET, natif (C/C++, Rust, Go) et installateurs.

Il construit une **copie de travail** durcie dans `shielded/`, sans toucher à vos sources ni à vos manifestes privés, puis la remet à votre chaîne de build et à vos obfuscateurs externes.

> [!IMPORTANT]
> Shield **augmente le coût de l'analyse**. Il ne rend pas le reverse engineering impossible. Par défaut, il n'exécute aucun obfuscateur tiers ; `protect --execute` peut lancer `javascript-obfuscator` à votre place s'il est installé. Les secrets et la logique de valeur restent côté serveur.

## Pourquoi Shield Universal

- **Vos sources restent intactes.** `protect` ne modifie jamais votre projet sur place : il le copie dans `shielded/` et travaille dans cette copie.
- **Zéro dépendance.** Uniquement la bibliothèque standard de Python 3.9+. Pas de pip install, pas de virtualenv, pas de lockfile.
- **Exécution optionnelle.** Avec `--execute` (ou `steps.execute`), `protect` lance `javascript-obfuscator` sur les fichiers `.js` de la copie quand l'outil est installé. Rien n'est téléchargé ; pour les autres plateformes, le rapport donne la commande exacte.
- **Sept cibles, un seul flux.** La détection de plateforme lit de vrais fichiers du projet — ou forcez-la avec `--platform`.
- **Honnête par conception.** Valeurs par défaut sûres (`string_encryption` désactivé), rapport clair, limites explicites et commande `verify` qui cherche les fuites et les résidus.
- **Garde-fou de propriété.** `protect` refuse de s'exécuter sans `--i-own-this-code`.
- **Le privé reste privé.** `honeytokens.json`, `watermark-builds.json` et `hits.json` sont écrits hors de la sortie et exclus de git.

## Démarrage rapide

```bash
# 1. Récupérez Shield où vous voulez sur votre machine
git clone https://github.com/caribou38/shield-universal.git ~/tools/shield-universal

# 2. Depuis le projet que vous possédez
cd mon-projet
python ~/tools/shield-universal/shield.py init
python ~/tools/shield-universal/shield.py detect .

# 3. Préparez la copie durcie, puis contrôlez-la
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code
python ~/tools/shield-universal/shield.py verify ./shielded

# Optionnel : lancer aussi javascript-obfuscator sur les fichiers .js de la copie
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code --execute
```

Sous Windows, remplacez `~/tools` par un chemin local ; le reste des commandes est identique.
Sans `--i-own-this-code`, `protect` refuse de s'exécuter. La sortie est toujours un sous-dossier de votre projet (`shielded/` par défaut).
`--execute` n'installe et ne télécharge rien : Shield cherche `javascript-obfuscator` uniquement dans le `PATH` ; une copie locale dans `node_modules/.bin` n'est utilisée qu'avec `--allow-local-obfuscator`. Le rapport donne la commande pour les autres plateformes.

## Ce que fait `protect`

| # | Étape | Ce qui se passe |
|---|---|---|
| 1 | **Audit côté serveur** | Rappel : les secrets, décisions de licence et algorithmes de valeur restent derrière une API authentifiée. |
| 2 | **Copie isolée** | Copie le projet dans `shielded/` en excluant `.git`, `node_modules`, `dist`, `build`, `.env`, les fichiers de Shield et les manifestes privés. La sortie est recréée proprement à chaque passage. |
| 3 | **Nettoyage** | Retire de la copie les `*.map`, `*.pdb`, `*.mdb`, `*.ids` et les paquets `*.dSYM`. |
| 4 | **Littéraux sensibles** *(optionnel)* | Désactivé par défaut. Avec `string_encryption`, repère quelques formats de secrets (Stripe, AWS, Firebase) dans les sources JS/TS et les remplace par `shieldDec("…")` ; génère un snippet de déchiffrement. Les URLs publiques ne sont jamais réécrites. |
| 5 | **Leurres** | Génère des modules inertes et interdépendants dans `shielded/shield_decoys/` : TS/JS, Kotlin, Swift, C#, C++, Go, Rust, Python ou générique. Référencez-les depuis un vrai point d'entrée pour qu'ils survivent au build. |
| 6 | **Honeytokens** | Plante des identifiants factices invalides dans la copie, en mélangeant les formes par défaut (AWS, Stripe-like, JWT-like, Firebase, Azure, GCP, générique). Leur manifeste `honeytokens.json` reste à la racine du projet, jamais dans `shielded/`. |
| 7 | **Runtime, identité et rapport** | Écrit les aides facultatives anti-débogage/intégrité (`shield_protection.*`), une constante d'identité de build (`shield_build_identity.*`), copie la configuration de l'obfuscateur externe, journalise le watermark dans `watermark-builds.json` et rédige `shield-report.md` avec les étapes manuelles restantes. |
| 8 | **Exécution externe** *(optionnel)* | Avec `--execute` ou `steps.execute`, lance `javascript-obfuscator` sur les fichiers `.js` de la copie quand il est installé. Pour les autres plateformes, le rapport liste la commande à exécuter. |

## Plateformes prises en charge

| Plateforme | Détectée par | Ce que Shield prépare | Étape externe | Statut |
|---|---|---|---|---|
| **Web** | `package.json`, fichiers JS/TS | Copie nettoyée, leurres TS/JS, remplacement ciblé des secrets, `javascript-obfuscator.json`, aides runtime | `javascript-obfuscator` (ou `--execute`) | Préparation |
| **Electron** | `electron` dans `package.json` | Identique au Web, détecté via les dépendances | `javascript-obfuscator` (ou `--execute`) + signature | Préparation |
| **Android** | `build.gradle`, `AndroidManifest.xml` (projets imbriqués inclus) | Leurres Kotlin, `ShieldEnvironment.kt`, règles R8/ProGuard | R8 / ProGuard dans Gradle | Préparation |
| **iOS / macOS** | `*.xcodeproj`, `Package.swift` | Leurres Swift, `ShieldEnvironment.swift`, nettoyage des dSYM | Stripping Xcode, dSYM privés | Préparation |
| **.NET** | `*.csproj`, `*.sln` | Leurres C#, `ShieldEnvironment.cs`, point de départ `confuserex2.crproj` | ConfuserEx2 sur l'assembly publiée | Préparation |
| **Natif** | `CMakeLists.txt`, `Cargo.toml`, `go.mod` | C/C++ : en-têtes de leurres + extrait de déchiffrement. Rust/Go : leurres, constante d'identité, snippets séparés et runtime de signaux d'environnement | O-LLVM / Tigress ou stripping de la chaîne | C/C++ préparation · **Rust/Go** : aides de signal uniquement — aucune garantie face à un analyste déterminé |
| **Installateurs** | `*.iss`, `*.wixproj` | Copie préparée, leurres, aides et rapport d'intégration | Signature de votre MSI / DMG / deb / rpm | Préparation |

> [!NOTE]
> Par défaut, Shield **ne lance aucun obfuscateur externe** ; `--execute` ne couvre que `javascript-obfuscator` pour Web/Electron. Les configurations fournies dans `configs/` sont des points de départ à adapter à votre build, pas des recettes garanties. Les notes détaillées par plateforme se trouvent dans [`docs/platforms/`](docs/platforms/). Les fichiers générés (aides, identité) sont écrits à la racine de la copie et doivent être placés/câblés dans votre build ; la langue est détectée depuis vos vraies sources (JS vs TS, Java vs Kotlin).

## Référence CLI

| Commande | Rôle |
|---|---|
| `shield.py init [--force]` | Crée `shield.config.json` dans le dossier courant. |
| `shield.py detect [CHEMIN]` | Détecte la ou les plateformes du projet. |
| `shield.py protect --config FICHIER --project CHEMIN --i-own-this-code [--platform …] [--execute] [--allow-local-obfuscator]` | Construit la copie durcie. Plateformes : `auto`, `web`, `android`, `ios`, `dotnet`, `electron`, `native`, `installer`. `--execute` lance aussi `javascript-obfuscator` s'il est installé. |
| `shield.py verify CHEMIN` | Contrôle structurel d'une copie préparée : fuites de manifestes privés, fichiers de l'outil, placeholders `ENCRYPTED(` non résolus, rapport absent. |
| `shield.py audit CHEMIN` | Audite une copie préparée : fichiers privés, artefacts de debug, secrets dans les sources/configs, URLs internes et chemins utilisateur intégrés. |
| `shield.py compare AVANT APRES` | Compare deux dossiers (fichiers, taille, littéraux sensibles, leurres, fichiers de protection). |
| `shield.py encrypt --lang LANG --string S [--file F]` | Affiche les chaînes chiffrées et un snippet de déchiffrement. Langages : `js`, `ts`, `python`, `java`, `kotlin`, `swift`, `csharp`, `cpp`, `go`, `rust`. |
| `shield.py decoys --lang LANG --count N --out DOSSIER [--seed S]` | Génère des modules leurres dans un dossier vide. |
| `shield.py honeytokens --shape FORME --count N [--out FICHIER]` | Génère des honeytokens invalides. Formes : `aws`, `stripe-like`, `jwt-like`, `generic`, `firebase`, `azure`, `gcp`, `mixed`, ou une liste séparée par des virgules. |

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

| Clé | Signification |
|---|---|
| `platform` | `auto` ou l'un des sept identifiants de plateforme. |
| `output` | Sous-dossier du projet où la copie est écrite. |
| `clean` | Recrée le dossier de sortie à chaque passage. |
| `string_encryption` | Désactivé par défaut. La clé est livrée avec le code : de l'obfuscation, pas un coffre-fort. |
| `decoy_count` / `honeytoken_count` | Nombre de modules leurres et de jetons plantés. |
| `honeytoken_shape` | Forme(s) utilisée(s) par `protect` : un nom, une liste séparée par des virgules, ou `mixed` (par défaut, parcourt toutes les formes). |
| `execute` | Sous `steps`. Désactivé par défaut. Lance `javascript-obfuscator` sur les fichiers `.js` de la copie s'il est installé. |
| `audit` | Sous `steps`. Activé par défaut. Scanne la copie : fichiers privés, artefacts de debug, secrets dans sources/configs, URLs internes et chemins utilisateur intégrés. |
| `execute_targets` | Liste optionnelle de globs à la racine (ex. `["dist/**/*.js"]`) pour limiter `--execute` aux bundles finaux. Par défaut, leurres et artefacts Shield sont exclus. |
| `steps.*` | Active ou désactive chaque étape. |

## Vérification et tests

```bash
python ~/tools/shield-universal/shield.py verify ./shielded
python -m unittest discover -s tests
```

`verify` est un contrôle structurel ; il **ne remplace jamais la compilation ni les tests fonctionnels**. La suite couvre les projets Android imbriqués, l'isolation et le nettoyage de la sortie, la préservation des URLs publiques, le remplacement de secrets, la détection Electron et native, les générateurs des sept plateformes, les configs d'obfuscateur copiées, les formes mélangées de honeytokens, l'exécution externe optionnelle avec un faux `javascript-obfuscator`, la détection de fuites, la CLI de bout en bout et le listener de honeytokens.

Le workflow GitHub dans [`.github/workflows/tests.yml`](.github/workflows/tests.yml) exécute la suite sous Linux (Python 3.9, 3.12, 3.14) et Windows (Python 3.12).

## Structure du projet

```text
shield-universal/
├── shield.py                 # Point d'entrée CLI
├── core/
│   ├── detector.py           # Détection de plateforme (récursive, profondeur limitée)
│   ├── protector.py          # Orchestration, rapport, verify_output
│   ├── audit.py              # Scan des artefacts sensibles (fichiers privés, debug, secrets)
│   ├── measure.py            # Statistiques de copie et comparaison avant/après
│   ├── executor.py           # Exécution optionnelle de javascript-obfuscator (--execute)
│   ├── decoys.py             # Générateurs de leurres multi-langages
│   ├── string_encryptor.py   # Snippets XOR (10 langages)
│   ├── honeytokens.py        # Générateur d'identifiants invalides
│   ├── anti_tamper.py        # Aides facultatives environnement/intégrité
│   ├── injector.py           # Aides d'injection de signaux
│   └── watermark.py          # Constante d'identité de build
├── platforms/                # Classes de configuration par plateforme
├── configs/                  # Configs de départ pour obfuscateurs externes
├── listener/                 # Listener honeytokens sans dépendance + dashboard
├── client-sdk/               # Helpers de signalement Python et JavaScript
├── ci/                       # Modèles GitHub Actions et GitLab CI
├── docs/                     # Modèle de menace et notes par plateforme
├── tests/                    # Suite unittest
├── assets/logo.svg           # Logo du projet
├── shield.config.example.json
├── SECURITY.md
├── SKILL.md
└── LICENSE
```

## Au-delà de `protect`

- **Listener honeytokens** — [`listener/`](listener/README.md) : serveur HTTP en bibliothèque standard avec tableau de bord protégé par token admin. `POST /api/hit` accepte jusqu'à 16 Kio, est limité à une requête par seconde et par IP, et ne stocke qu'un hash SHA-256 du jeton signalé plus des métadonnées. Les signalements ne sont pas authentifiés et sont falsifiables : ce sont des signaux, jamais un motif de bannissement automatique.
- **SDK client** — [`client-sdk/`](client-sdk/) : petits helpers Python et JavaScript pour signaler l'usage d'un honeytoken et des signaux d'environnement depuis votre propre code.
- **Modèles CI** — [`ci/`](ci/) : workflows de départ pour préparer une copie durcie en CI et archiver uniquement `shielded/`.
- **Configs de départ** — [`configs/`](configs/) : `javascript-obfuscator.json`, `proguard-rules.pro`, `confuserex2.crproj`, embarquées dans le paquet.

## Limites et modèle de menace

- Une clé livrée au client **reste extractible**, chiffrée ou non. Le chiffrement de chaînes fait gagner du temps ; ce n'est pas un coffre-fort.
- Les leurres peuvent être repérés et éliminés. L'obfuscation ralentit l'analyse ; elle ne l'empêche pas.
- Une personne qui exécute l'application observe ses entrées, sorties et appels réseau. Déplacez secrets, contrôles de licence et algorithmes de valeur derrière une API serveur authentifiée.
- Les aides de détection d'environnement sont des heuristiques et peuvent produire des faux positifs. Ne dégradez jamais le service des utilisateurs légitimes sur leur seule base.
- La seule mesure qui compte est le avant/après sur une vraie build : littéraux sensibles restants, modules à examiner, taille, temps de compilation, performances et résultats des tests. Aucune efficacité contre un analyseur particulier n'est garantie sans mesure publiée.

Lisez le [modèle de menace](docs/threat-model.md) complet avant d'utiliser Shield en production.

## Contribuer

Les issues et pull requests sont bienvenues. Gardez le projet sans dépendance, ajoutez un test pour chaque changement de comportement et ne committez jamais de vrais secrets ni de manifestes privés. Lancez `python -m unittest discover -s tests` avant d'ouvrir une PR.

## Sécurité

Signalez les vulnérabilités en privé comme décrit dans [SECURITY.md](SECURITY.md). Ne publiez jamais de vrais `honeytokens.json`, `watermark-builds.json`, `hits.json` ou journaux d'IP.

## Licence

[MIT](LICENSE) © 2026 Shield Universal.

---

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>
