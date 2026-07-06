# Mi CV

Aplicación de escritorio personal para generar CVs en PDF adaptados a propuestas de trabajo.

Subes tu CV base (PDF), configuras GitHub, LinkedIn y tu API key de Gemini, y la app reescribe tu CV orientándolo a cada oferta.

## Características

- Ventana nativa de escritorio (Tauri 2)
- Backend Python (FastAPI) como sidecar local
- Subida de CV base en PDF
- Oferta de trabajo por texto o archivo (PDF, DOCX, TXT)
- Enriquecimiento con datos públicos de GitHub
- Adaptación con Google Gemini
- Generación de PDF profesional (WeasyPrint)
- Historial local de CVs generados

## Requisitos

- Python 3.11+
- Node.js 18+
- Rust toolchain (para Tauri): [rustup.rs](https://rustup.rs)
- Dependencias WeasyPrint en Linux:

```bash
sudo apt install libpango-1.0-0 libpangoft2-1.0-0 libgdk-pixbuf2.0-0 libffi-dev shared-mime-info
```

- Dependencias Tauri en Linux (Ubuntu/Debian):

```bash
sudo apt install libwebkit2gtk-4.1-dev libgtk-3-dev libayatana-appindicator3-dev librsvg2-dev patchelf libdbus-1-dev pkg-config
```

## Instalación

```bash
chmod +x scripts/setup.sh scripts/dev.sh
./scripts/setup.sh
```

## Desarrollo

```bash
npm run tauri:dev
# o
./scripts/dev.sh
```

## Build

```bash
npm run tauri:build
```

## Uso

1. Abre la app
2. Ve a **Perfil** → configura GitHub, LinkedIn y API key de Gemini
3. Pulsa **Subir mi CV** con tu PDF base
4. En **Generar**, pega o sube la oferta de trabajo
5. Pulsa **Generar nuevo CV para propuesta de trabajo**
6. Descarga el PDF o revísalo en **Historial**

## Datos locales

Los datos se guardan en:

- Linux: `~/.local/share/com.micv.app/` (Tauri app data)
- Fallback dev del backend: `~/.local/share/mi-cv/`

## Limitaciones

- LinkedIn solo se incluye como enlace en el PDF (sin scraping)
- CVs escaneados como imagen no tienen OCR en v1
- GitHub API sin token: ~60 requests/hora
- Build v1 requiere Python instalado en el sistema

## Estructura

- `src/` — Frontend React
- `src-tauri/` — Shell Tauri (Rust)
- `backend/` — API FastAPI + servicios
