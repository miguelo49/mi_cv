#!/usr/bin/env bash
# Dependencias de sistema para compilar Mi CV (Tauri + WeasyPrint) en Ubuntu/Debian.
set -euo pipefail

PACKAGES=(
  libdbus-1-dev
  pkg-config
  libwebkit2gtk-4.1-dev
  libgtk-3-dev
  libayatana-appindicator3-dev
  librsvg2-dev
  patchelf
  libpango-1.0-0
  libpangoft2-1.0-0
  libgdk-pixbuf2.0-0
  libffi-dev
  shared-mime-info
)

echo "Instalando dependencias de sistema para Mi CV..."
sudo apt-get update
sudo apt-get install -y "${PACKAGES[@]}"
echo ""
echo "Listo. Ahora ejecuta: npm run tauri:dev"
echo ""
echo "Para generar el instalable: npm run tauri:build"
echo "En la máquina destino (PDFs), una vez: ./scripts/install-runtime-deps.sh"
