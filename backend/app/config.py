"""Application configuration."""

from __future__ import annotations

import os
from pathlib import Path


def get_app_data_dir() -> Path:
    raw = os.environ.get("APP_DATA_DIR")
    if raw:
        path = Path(raw)
    else:
        path = Path.home() / ".local" / "share" / "mi-cv"
    path.mkdir(parents=True, exist_ok=True)
    return path


APP_DATA_DIR = get_app_data_dir()
UPLOADS_DIR = APP_DATA_DIR / "uploads"
GENERATED_DIR = APP_DATA_DIR / "generated"
SECRET_FILE = APP_DATA_DIR / ".secret"
DB_PATH = APP_DATA_DIR / "db.sqlite"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

# Orden de preferencia; 2.0-flash ya no tiene cuota free tier (limit: 0).
GEMINI_MODELS = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-1.5-flash",
)
GEMINI_MODEL = GEMINI_MODELS[0]
GEMINI_MAX_RETRIES = 3
