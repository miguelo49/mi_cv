#!/usr/bin/env bash
# Compila el backend Python a un binario sidecar para Tauri (externalBin).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON="${ROOT}/backend/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo "Error: no existe backend/.venv. Ejecuta primero: ./scripts/setup.sh"
  exit 1
fi

TRIPLE="$(rustc --print host-tuple 2>/dev/null || rustc -vV | awk '/^host:/{print $2}')"
if [[ -z "${TRIPLE}" ]]; then
  echo "Error: no se pudo determinar el target triple de Rust."
  exit 1
fi

EXT=""
if [[ "${OS:-}" == "Windows_NT" || "$(uname -s)" == MINGW* || "$(uname -s)" == CYGWIN* ]]; then
  EXT=".exe"
fi

OUT_DIR="${ROOT}/src-tauri/binaries"
mkdir -p "$OUT_DIR"

echo "==> Instalando PyInstaller..."
if command -v uv >/dev/null 2>&1; then
  uv pip install -q "pyinstaller>=6.0" --python "$PYTHON"
elif "$PYTHON" -m pip --version >/dev/null 2>&1; then
  "$PYTHON" -m pip install -q "pyinstaller>=6.0"
else
  "$PYTHON" -m ensurepip --upgrade
  "$PYTHON" -m pip install -q "pyinstaller>=6.0"
fi

echo "==> Compilando sidecar (PyInstaller onefile)..."
cd "${ROOT}/backend"
rm -rf build dist
"$PYTHON" -m PyInstaller --noconfirm --clean micv-backend.spec

SRC="dist/micv-backend${EXT}"
if [[ ! -f "$SRC" ]]; then
  echo "Error: no se generó ${SRC}"
  exit 1
fi

DEST="${OUT_DIR}/micv-backend-${TRIPLE}${EXT}"
cp "$SRC" "$DEST"
chmod +x "$DEST"

# Copia sin sufijo para pruebas locales junto al binary de release.
cp "$SRC" "${OUT_DIR}/micv-backend${EXT}"
chmod +x "${OUT_DIR}/micv-backend${EXT}"

echo ""
echo "Sidecar listo:"
echo "  ${DEST}"
echo "  (~$(du -h "$DEST" | cut -f1))"
echo ""
echo "Siguiente paso: npm run tauri:build"
