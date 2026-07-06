"""Extract text from PDF files."""

from __future__ import annotations

from pathlib import Path

import pdfplumber


def extract_text_from_pdf(path: Path) -> str:
    parts: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                parts.append(text.strip())
    result = "\n\n".join(parts).strip()
    if not result:
        raise ValueError("No se pudo extraer texto del PDF. ¿Es un escaneo de imagen?")
    return result
