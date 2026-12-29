<p align="center">
  <img src="assets/logo.svg" alt="Shield Universal" width="128" height="128">
</p>

<h1 align="center">Shield Universal</h1>

<p align="center"><strong>Refuerza tus aplicaciones. Tu código fuente queda intacto.</strong></p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licencia: MIT" src="https://img.shields.io/badge/license-MIT-2367ff?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-16c9f5?style=flat-square">
  <img alt="Cero dependencias" src="https://img.shields.io/badge/dependencies-0-0b0e0d?style=flat-square">
  <img alt="Pruebas: 44 superadas" src="https://img.shields.io/badge/tests-44%20passing-2ea043?style=flat-square">
  <img alt="Plataformas: 7" src="https://img.shields.io/badge/platforms-7-ff5c35?style=flat-square">
</p>

---

**Shield Universal** es un conjunto de herramientas Python de código abierto que prepara el endurecimiento anti ingeniería inversa de aplicaciones **que posees o estás autorizado a modificar**: web, Electron, Android, iOS/macOS, .NET, nativas (C/C++, Rust, Go) e instaladores.

Crea una **copia de trabajo** endurecida en `shielded/`, sin tocar tus fuentes ni tus manifiestos privados, y después la entrega a tu cadena de compilación y a tus ofuscadores externos.

> [!IMPORTANT]
> Shield **aumenta el coste del análisis**. No hace imposible la ingeniería inversa. Por defecto no ejecuta ningún ofuscador de terceros; `protect --execute` puede ejecutar `javascript-obfuscator` por ti si está instalado. Los secretos y la lógica de valor pertenecen al servidor.

## Por qué Shield Universal

- **Tu código fuente queda intacto.** `protect` nunca edita tu proyecto sobre la marcha: lo copia en `shielded/` y trabaja ahí.
- **Cero dependencias.** Solo la biblioteca estándar de Python 3.9+. Sin pip install, sin virtualenv, sin lockfile.
- **Ejecución opcional.** Con `--execute` (o `steps.execute`), `protect` ejecuta `javascript-obfuscator` sobre los archivos `.js` de la copia cuando la herramienta está instalada. No se descarga nada; para las demás plataformas, el informe indica el comando exacto.
- **Siete objetivos, un solo flujo.** La detección de plataforma lee archivos reales del proyecto, o la fuerzas con `--platform`.
- **Honesto por diseño.** Valores por defecto seguros (`string_encryption` desactivado), informe claro, límites explícitos y un comando `verify` que busca fugas y restos.
- **Barrera de propiedad.** `protect` se niega a ejecutarse sin `--i-own-this-code`.
- **Lo privado sigue siendo privado.** `honeytokens.json`, `watermark-builds.json` y `hits.json` se escriben fuera de la salida y se excluyen de git.

## Inicio rápido

```bash
# 1. Consigue Shield donde quieras en tu máquina
git clone https://github.com/caribou38/shield-universal.git ~/tools/shield-universal

# 2. Desde el proyecto que posees
cd mon-projet
python ~/tools/shield-universal/shield.py init
python ~/tools/shield-universal/shield.py detect .

# 3. Prepara la copia endurecida y compruébala
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code
python ~/tools/shield-universal/shield.py verify ./shielded

# Opcional: ejecutar también javascript-obfuscator sobre los archivos .js de la copia
python ~/tools/shield-universal/shield.py protect --project . --i-own-this-code --execute
```

En Windows, sustituye `~/tools` por una ruta local; el resto de los comandos no cambia.
Sin `--i-own-this-code`, `protect` se niega a ejecutarse. La salida es siempre una subcarpeta del proyecto (`shielded/` por defecto).
`--execute` no instala ni descarga nada: Shield busca `javascript-obfuscator` solo en el `PATH`; una copia local en `node_modules/.bin` solo se usa con `--allow-local-obfuscator`. El informe indica el comando para las demás plataformas.

## Qué hace `protect`

| # | Paso | Qué ocurre |
|---|---|---|
| 1 | **Auditoría del lado servidor** | Recordatorio: los secretos, las decisiones de licencia y los algoritmos valiosos permanecen detrás de una API autenticada. |
| 2 | **Copia aislada** | Copia el proyecto en `shielded/` excluyendo `.git`, `node_modules`, `dist`, `build`, `.env`, los archivos de Shield y los manifiestos privados. La carpeta de salida se recrea limpia en cada ejecución. |
| 3 | **Limpieza** | Elimina de la copia `*.map`, `*.pdb`, `*.mdb`, `*.ids` y los paquetes `*.dSYM`. |
| 4 | **Literales sensibles** *(opcional)* | Desactivado por defecto. Con `string_encryption`, detecta algunos formatos de secreto (Stripe, AWS, Firebase) en fuentes JS/TS y los sustituye por `shieldDec("…")`; genera un snippet de descifrado. Las URLs públicas nunca se reescriben. |
| 5 | **Señuelos** | Genera módulos inertes e interdependientes en `shielded/shield_decoys/`: TS/JS, Kotlin, Swift, C#, C++, Go, Rust, Python o genéricos. Referéncialos desde un punto de entrada real para que sobrevivan a la build. |
| 6 | **Honeytokens** | Planta credenciales falsas inválidas en la copia, mezclando formas por defecto (AWS, Stripe-like, JWT-like, Firebase, Azure, GCP, genérica). Su manifiesto `honeytokens.json` queda en la raíz del proyecto, nunca dentro de `shielded/`. |
| 7 | **Runtime, identidad e informe** | Escribe ayudas opcionales anti-depuración/integridad (`shield_protection.*`), una constante de identidad de build (`shield_build_identity.*`), copia la configuración del ofuscador externo, registra el watermark en `watermark-builds.json` y redacta `shield-report.md` con los pasos manuales pendientes. |
| 8 | **Ejecución externa** *(opcional)* | Con `--execute` o `steps.execute`, ejecuta `javascript-obfuscator` sobre los archivos `.js` de la copia cuando está instalado. Para las demás plataformas, el informe indica el comando que hay que ejecutar. |

## Plataformas compatibles

| Plataforma | Detectada por | Qué prepara Shield | Paso externo | Estado |
|---|---|---|---|---|
| **Web** | `package.json`, archivos JS/TS | Copia limpia, señuelos TS/JS, sustitución selectiva de secretos, `javascript-obfuscator.json`, ayudas de runtime | `javascript-obfuscator` (o `--execute`) | Preparación |
| **Electron** | `electron` en `package.json` | Igual que Web, detectado por las dependencias | `javascript-obfuscator` (o `--execute`) + firma | Preparación |
| **Android** | `build.gradle`, `AndroidManifest.xml` (proyectos anidados incluidos) | Señuelos Kotlin, `ShieldEnvironment.kt`, reglas R8/ProGuard | R8 / ProGuard en Gradle | Preparación |
| **iOS / macOS** | `*.xcodeproj`, `Package.swift` | Señuelos Swift, `ShieldEnvironment.swift`, limpieza de dSYM | Stripping de Xcode, dSYM privados | Preparación |
| **.NET** | `*.csproj`, `*.sln` | Señuelos C#, `ShieldEnvironment.cs`, punto de partida `confuserex2.crproj` | ConfuserEx2 sobre el ensamblado publicado | Preparación |
| **Nativo** | `CMakeLists.txt`, `Cargo.toml`, `go.mod` | C/C++: cabeceras señuelo + extracto de descifrado. Rust/Go: señuelos, constante de identidad, snippets separados y runtime de señales de entorno | O-LLVM / Tigress o stripping de la cadena | C/C++ preparación · **Rust/Go**: solo ayudas de señal — ninguna garantía frente a un analista determinado |
| **Instaladores** | `*.iss`, `*.wixproj` | Copia preparada, señuelos, ayudas e informe de integración | Firma de tu MSI / DMG / deb / rpm | Preparación |

> [!NOTE]
> Por defecto Shield **no lanza ningún ofuscador externo**; `--execute` solo cubre `javascript-obfuscator` para Web/Electron. Las configuraciones de `configs/` son puntos de partida que debes adaptar a tu build, no recetas garantizadas. Las notas por plataforma están en [`docs/platforms/`](docs/platforms/) (en francés). Los archivos generados (ayudas, identidad) se escriben en la raíz de la copia y deben ubicarse/conectarse en tu build; el lenguaje se detecta desde tus fuentes reales (JS vs TS, Java vs Kotlin).

## Referencia de la CLI

| Comando | Propósito |
|---|---|
| `shield.py init [--force]` | Crea `shield.config.json` en la carpeta actual. |
| `shield.py detect [RUTA]` | Detecta la plataforma o plataformas del proyecto. |
| `shield.py protect --config ARCHIVO --project RUTA --i-own-this-code [--platform …] [--execute] [--allow-local-obfuscator]` | Construye la copia endurecida. Plataformas: `auto`, `web`, `android`, `ios`, `dotnet`, `electron`, `native`, `installer`. `--execute` ejecuta también `javascript-obfuscator` si está instalado. |
| `shield.py verify RUTA` | Comprobación estructural de una copia preparada: fugas de manifiestos privados, archivos de la herramienta, placeholders `ENCRYPTED(` sin resolver, informe ausente. |
| `shield.py audit RUTA` | Audita una copia preparada: archivos privados, artefactos de depuración, secretos en fuentes/configuración, URL internas y rutas de usuario incrustadas. |
| `shield.py compare ANTES DESPUES` | Compara dos carpetas (archivos, tamaño, literales sensibles, señuelos, archivos de protección). |
| `shield.py encrypt --lang LANG --string S [--file F]` | Imprime cadenas cifradas y un snippet de descifrado. Lenguajes: `js`, `ts`, `python`, `java`, `kotlin`, `swift`, `csharp`, `cpp`, `go`, `rust`. |
| `shield.py decoys --lang LANG --count N --out DIR [--seed S]` | Genera módulos señuelo en una carpeta vacía. |
| `shield.py honeytokens --shape FORMA --count N [--out ARCHIVO]` | Genera honeytokens inválidos. Formas: `aws`, `stripe-like`, `jwt-like`, `generic`, `firebase`, `azure`, `gcp`, `mixed`, o una lista separada por comas. |

## Configuración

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

| Clave | Significado |
|---|---|
| `platform` | `auto` o uno de los siete identificadores de plataforma. |
| `output` | Subcarpeta del proyecto donde se escribe la copia. |
| `clean` | Recrea la carpeta de salida en cada ejecución. |
| `string_encryption` | Desactivado por defecto. La clave viaja con el código: ofuscación, no una caja fuerte. |
| `decoy_count` / `honeytoken_count` | Número de módulos señuelo y de tokens plantados. |
| `honeytoken_shape` | Forma(s) que usa `protect`: un nombre, una lista separada por comas o `mixed` (por defecto, recorre todas las formas). |
| `execute` | Bajo `steps`. Desactivado por defecto. Ejecuta `javascript-obfuscator` sobre los archivos `.js` de la copia si está instalado. |
| `audit` | Bajo `steps`. Activado por defecto. Escanea la copia: archivos privados, artefactos de depuración, secretos en fuentes/configuración, URL internas y rutas de usuario incrustadas. |
| `execute_targets` | Lista opcional de globs en la raíz (p. ej. `["dist/**/*.js"]`) para limitar `--execute` a los bundles finales. Por defecto se excluyen señuelos y artefactos de Shield. |
| `steps.*` | Activa o desactiva pasos concretos. |

## Verificación y pruebas

```bash
python ~/tools/shield-universal/shield.py verify ./shielded
python -m unittest discover -s tests
```

`verify` es una comprobación estructural; **nunca sustituye a la compilación ni a las pruebas funcionales**. La suite cubre proyectos Android anidados, aislamiento y limpieza de la salida, preservación de URLs públicas, sustitución de secretos, detección de Electron y nativo, los generadores de las siete plataformas, las configs de ofuscador copiadas, las formas mixtas de honeytokens, la ejecución externa opcional con un `javascript-obfuscator` de prueba, detección de fugas, la CLI de extremo a extremo y el listener de honeytokens.

El workflow de GitHub en [`.github/workflows/tests.yml`](.github/workflows/tests.yml) ejecuta la suite en Linux (Python 3.9, 3.12, 3.14) y Windows (Python 3.12).

## Estructura del proyecto

```text
shield-universal/
├── shield.py                 # Punto de entrada CLI
├── core/
│   ├── detector.py           # Detección de plataforma (recursiva, profundidad limitada)
│   ├── protector.py          # Orquestación, informe, verify_output
│   ├── audit.py              # Escaneo de artefactos sensibles (archivos privados, depuración, secretos)
│   ├── measure.py            # Estadísticas de copia y comparación antes/después
│   ├── executor.py           # Ejecución opcional de javascript-obfuscator (--execute)
│   ├── decoys.py             # Generadores de señuelos multi-lenguaje
│   ├── string_encryptor.py   # Snippets XOR (10 lenguajes)
│   ├── honeytokens.py        # Generador de credenciales inválidas
│   ├── anti_tamper.py        # Ayudas opcionales de entorno/integridad
│   ├── injector.py           # Ayudas de inyección de señales
│   └── watermark.py          # Constante de identidad de build
├── platforms/                # Clases de configuración por plataforma
├── configs/                  # Configs de partida para ofuscadores externos
├── listener/                 # Listener honeytoken sin dependencias + panel
├── client-sdk/               # Helpers de notificación Python y JavaScript
├── ci/                       # Plantillas GitHub Actions y GitLab CI
├── docs/                     # Modelo de amenaza y notas por plataforma (FR)
├── tests/                    # Suite unittest
├── assets/logo.svg           # Logo del proyecto
├── shield.config.example.json
├── SECURITY.md
├── SKILL.md
└── LICENSE
```

## Más allá de `protect`

- **Listener de honeytokens** — [`listener/`](listener/README.md): servidor HTTP con biblioteca estándar y panel protegido por token de administración. `POST /api/hit` acepta hasta 16 KiB, está limitado a una petición por segundo por IP y solo guarda un hash SHA-256 del token notificado más metadatos. Las notificaciones no están autenticadas y son falsificables: son señales, nunca motivos de baneo automático.
- **SDK cliente** — [`client-sdk/`](client-sdk/): pequeños helpers Python y JavaScript para notificar el uso de honeytokens y señales de entorno desde tu propio código.
- **Plantillas CI** — [`ci/`](ci/): workflows de partida para preparar una copia endurecida en CI y archivar solo `shielded/`.
- **Configs de partida** — [`configs/`](configs/): `javascript-obfuscator.json`, `proguard-rules.pro`, `confuserex2.crproj`, incluidas en el paquete.

## Límites y modelo de amenaza

- Una clave entregada al cliente **sigue siendo extraíble**, cifrada o no. El cifrado de cadenas hace perder tiempo; no es una caja fuerte.
- Los señuelos pueden reconocerse y eliminarse. La ofuscación ralentiza el análisis; no lo impide.
- Quien ejecuta la app observa sus entradas, salidas y llamadas de red. Mueve secretos, comprobaciones de licencia y algoritmos valiosos detrás de una API de servidor autenticada.
- Las ayudas de detección de entorno son heurísticas y pueden dar falsos positivos. Nunca degradar el servicio a usuarios legítimos solo por ellas.
- La única medida que importa es el antes/después en una build real: literales sensibles restantes, módulos que revisar, tamaño, tiempo de compilación, rendimiento y resultados de las pruebas. No se garantiza eficacia contra un analista concreto sin mediciones publicadas.

Lee el [modelo de amenaza](docs/threat-model.md) completo (en francés) antes de usar Shield en producción.

## Contribuir

Las issues y pull requests son bienvenidas. Mantén el proyecto sin dependencias, añade una prueba por cada cambio de comportamiento y no hagas commit nunca de secretos reales ni manifiestos privados. Ejecuta `python -m unittest discover -s tests` antes de abrir una PR.

## Seguridad

Notifica vulnerabilidades en privado como se describe en [SECURITY.md](SECURITY.md). Nunca publiques `honeytokens.json`, `watermark-builds.json`, `hits.json` ni registros de IP reales.

## Licencia

[MIT](LICENSE) © 2026 Shield Universal.

---

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a>
</p>
