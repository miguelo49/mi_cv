#!/usr/bin/env bash
# Build completo: sidecar Python + instalador Tauri.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> 1/2 Sidecar Python"
bash "${ROOT}/scripts/build-sidecar.sh"

echo ""
echo "==> 2/2 App Tauri"
npx tauri build

echo ""
echo "Listo. Instaladores en:"
echo "  src-tauri/target/release/bundle/"
find src-tauri/target/release/bundle -maxdepth 2 \( -name '*.deb' -o -name '*.rpm' -o -name '*.AppImage' -o -name '*.msi' -o -name '*.dmg' \) 2>/dev/null | sed 's/^/  /' || true
