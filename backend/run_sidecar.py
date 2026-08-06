#!/usr/bin/env python3
"""Entrypoint for the FastAPI sidecar managed by Tauri.

Works both from source (dev) and as a PyInstaller frozen binary (release).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def _prepare_sys_path() -> None:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = Path(sys._MEIPASS)
        if str(meipass) not in sys.path:
            sys.path.insert(0, str(meipass))
        return

    backend_root = Path(__file__).resolve().parent
    if str(backend_root) not in sys.path:
        sys.path.insert(0, str(backend_root))


def main() -> None:
    parser = argparse.ArgumentParser(description="Mi CV FastAPI sidecar")
    parser.add_argument("--port", type=int, required=True, help="Port to bind")
    parser.add_argument("--data-dir", type=str, required=True, help="Application data directory")
    args = parser.parse_args()

    data_dir = Path(args.data_dir).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    # Must be set before importing app (config reads APP_DATA_DIR at import time).
    os.environ["APP_DATA_DIR"] = str(data_dir)
    os.environ["MICV_PORT"] = str(args.port)

    _prepare_sys_path()

    import uvicorn
    from app.main import app

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=args.port,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
