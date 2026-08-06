#!/usr/bin/env bash
# Dependencias de sistema en tiempo de ejecución (WeasyPrint) para Ubuntu/Debian.
# Necesarias en la máquina donde se ejecuta el instalable (AppImage / .deb).
set -euo pipefail

PACKAGES=(
  libpango-1.0-0
  libpangocairo-1.0-0
  libpangoft2-1.0-0
  libgdk-pixbuf-2.0-0
  libffi8
  shared-mime-info
  fonts-dejavu-core
)

echo "Instalando dependencias de ejecución para Mi CV (PDF)..."
sudo apt-get update
sudo apt-get install -y "${PACKAGES[@]}"
echo ""
echo "Listo. Ya puedes abrir Mi CV."
