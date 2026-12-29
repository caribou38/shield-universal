#!/usr/bin/env bash
# Lancer depuis la racine de VOTRE projet : scripts/protect.sh
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(pwd)"
if [ ! -f "$PROJECT_ROOT/shield.config.json" ]; then
  python3 "$SCRIPT_DIR/shield.py" init --force
fi
python3 "$SCRIPT_DIR/shield.py" detect "$PROJECT_ROOT"
python3 "$SCRIPT_DIR/shield.py" protect --config "$PROJECT_ROOT/shield.config.json" --project "$PROJECT_ROOT" --i-own-this-code --platform auto
