#!/usr/bin/env bash
# Installation locale sans dépendance Python externe.
set -euo pipefail
command -v python3 >/dev/null || { echo "Python 3.12+ requis"; exit 1; }
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$SCRIPT_DIR/shield.py" --help >/dev/null
chmod +x "$SCRIPT_DIR/scripts/protect.sh"
echo "Shield est prêt. Depuis votre projet : python3 $SCRIPT_DIR/shield.py init"
