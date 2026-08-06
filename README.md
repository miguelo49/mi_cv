# Mi CV

Aplicación de escritorio para generar CVs en PDF adaptados a propuestas de trabajo.

Subes tu CV base (PDF), configuras GitHub, LinkedIn y tu API key de Gemini, y la app reescribe tu CV orientándolo a cada oferta.

## Características

- Ventana nativa de escritorio (Tauri 2)
- Backend Python embebido (no hace falta tener Python instalado para usar el instalable)
- Subida de CV base en PDF
- Oferta de trabajo por texto o archivo (PDF, DOCX, TXT)
- Enriquecimiento con datos públicos de GitHub
- Adaptación con Google Gemini
- Generación de PDF profesional (WeasyPrint)
- Historial local de CVs generados

## Usar el instalable (usuarios finales)

1. Descarga el `.AppImage` o el `.deb` desde Releases (o genéralo tú, ver abajo).
2. En Ubuntu/Debian, instala las libs de PDF una sola vez:

```bash
./scripts/install-runtime-deps.sh
# o:
sudo apt install libpango-1.0-0 libpangocairo-1.0-0 libpangoft2-1.0-0 \
  libgdk-pixbuf-2.0-0 libffi8 shared-mime-info fonts-dejavu-core
```

3. Abre la app (doble clic en el AppImage, o instala el `.deb`).

## Requisitos para desarrollar / compilar

- Python 3.11+
- Node.js 18+
- Rust toolchain: [rustup.rs](https://rustup.rs)
- Dependencias de sistema:

```bash
./scripts/install-system-deps.sh
```

## Instalación (desarrollo)

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

## Desarrollo

```bash
npm run tauri:dev
# o
./scripts/dev.sh
```

En modo desarrollo usa el Python del venv (`backend/.venv`), sin empaquetar.

## Generar el aplicativo instalable

Un solo comando (compila el backend a binario + empaqueta Tauri):

```bash
npm run tauri:build
```

Equivalente:

```bash
./scripts/build.sh
```

Al terminar, los instaladores quedan en:

```
src-tauri/target/release/bundle/deb/
src-tauri/target/release/bundle/appimage/
src-tauri/target/release/bundle/rpm/
```

La primera compilación del sidecar (PyInstaller) puede tardar varios minutos y el binario pesa ~100 MB.

## Uso

1. Abre la app
2. Ve a **Enlaces** → configura GitHub, LinkedIn y API key de Gemini
3. En **Datos personales** → sube tu CV base y completa contacto
4. En **Generar** → pega o sube la oferta de trabajo
5. Pulsa **Generar nuevo CV para propuesta de trabajo**
6. Descarga el PDF o revísalo en **Historial**

## Datos locales

- Linux: `~/.local/share/com.micv.app/`
- Fallback dev del backend: `~/.local/share/mi-cv/`

La API key se guarda cifrada en disco; la UI no muestra el valor.

## Limitaciones

- LinkedIn solo se incluye como enlace en el PDF (sin scraping)
- CVs escaneados como imagen no tienen OCR en v1
- GitHub API sin token: ~60 requests/hora
- En Linux, WeasyPrint necesita las libs de sistema listadas arriba (una vez)

## Estructura

- `src/` — Frontend React
- `src-tauri/` — Shell Tauri (Rust) + sidecar embebido
- `backend/` — API FastAPI + servicios
- `scripts/build-sidecar.sh` — Empaqueta el backend con PyInstaller
