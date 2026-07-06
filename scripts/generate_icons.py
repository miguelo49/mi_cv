#!/usr/bin/env python3
"""Generate minimal placeholder icons for Tauri (RGBA PNG required)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "src-tauri" / "icons"
ICONS.mkdir(parents=True, exist_ok=True)

COLOR = (37, 99, 235, 255)  # blue-600
SIZES = {
    "32x32.png": 32,
    "128x128.png": 128,
    "128x128@2x.png": 256,
}


def main() -> None:
    try:
        from PIL import Image
    except ImportError:
        raise SystemExit(
            "Pillow no instalado. Ejecuta ./scripts/setup.sh o: pip install pillow"
        ) from None

    for name, size in SIZES.items():
        img = Image.new("RGBA", (size, size), (255, 255, 255, 255))
        margin = size // 8
        for y in range(margin, size - margin):
            for x in range(margin, size - margin):
                img.putpixel((x, y), COLOR)
        img.save(ICONS / name)

    print(f"Iconos RGBA generados en {ICONS}")


if __name__ == "__main__":
    main()
