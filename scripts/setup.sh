#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> Creando entorno Python..."
if command -v uv >/dev/null 2>&1; then
  uv venv backend/.venv
  uv pip install -r backend/requirements.txt --python backend/.venv/bin/python
elif python3 -m venv backend/.venv 2>/dev/null; then
  source backend/.venv/bin/activate
  pip install --upgrade pip
  pip install -r backend/requirements.txt
else
  echo "Error: instala python3-venv (apt install python3.12-venv) o uv (https://docs.astral.sh/uv/)"
  exit 1
fi

echo "==> Instalando dependencias Node..."
npm install

echo "==> Generando iconos..."
backend/.venv/bin/python scripts/generate_icons.py

echo ""
echo "Setup completado."
echo ""
echo "Dependencias de sistema (ejecuta una vez con sudo):"
echo "  ./scripts/install-system-deps.sh"
echo ""
echo "Luego arranca la app:"
echo "  npm run tauri:dev"
