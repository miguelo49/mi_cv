"""Parse job proposal from text or uploaded files."""

from __future__ import annotations

import tempfile
from io import BytesIO
from pathlib import Path

from docx import Document
from fastapi import UploadFile

from app.services.pdf_parser import extract_text_from_pdf


async def parse_job_proposal(
    job_text: str | None,
    job_file: UploadFile | None,
) -> str:
    if job_file and job_file.filename:
        content = await job_file.read()
        filename = job_file.filename.lower()
        if filename.endswith(".pdf"):
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(content)
                tmp_path = Path(tmp.name)
            try:
                return extract_text_from_pdf(tmp_path)
            finally:
                tmp_path.unlink(missing_ok=True)
        if filename.endswith(".docx"):
            doc = Document(BytesIO(content))
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            if not text.strip():
                raise ValueError("El archivo DOCX no contiene texto legible.")
            return text.strip()
        if filename.endswith(".txt") or filename.endswith(".md"):
            text = content.decode("utf-8", errors="replace").strip()
            if not text:
                raise ValueError("El archivo de texto está vacío.")
            return text
        raise ValueError("Formato de oferta no soportado. Usa PDF, DOCX o TXT.")

    if job_text and job_text.strip():
        return job_text.strip()

    raise ValueError("Debes pegar la descripción de la oferta o subir un archivo.")
