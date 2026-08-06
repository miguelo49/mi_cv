"""Generation history routes."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import GENERATED_DIR
from app.db import get_db
from app.models import Generation
from app.routers.profile import get_active_profile
from app.schemas import GenerationDetail, GenerationSummary

router = APIRouter(prefix="/api/history", tags=["history"])


def _get_owned_generation(db: Session, generation_id: int) -> Generation:
    profile = get_active_profile(db)
    row = db.get(Generation, generation_id)
    if not row or row.profile_id != profile.id:
        raise HTTPException(status_code=404, detail="Generación no encontrada.")
    return row


@router.get("", response_model=list[GenerationSummary])
def list_history(db: Session = Depends(get_db)):
    profile = get_active_profile(db)
    rows = (
        db.query(Generation)
        .filter(Generation.profile_id == profile.id)
        .order_by(Generation.created_at.desc())
        .all()
    )
    return [
        GenerationSummary(
            id=row.id,
            job_title=row.job_title,
            pdf_filename=row.pdf_filename,
            pdf_path=row.pdf_path,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.get("/{generation_id}", response_model=GenerationDetail)
def get_generation(generation_id: int, db: Session = Depends(get_db)):
    row = _get_owned_generation(db, generation_id)
    return GenerationDetail(
        id=row.id,
        job_title=row.job_title,
        job_text=row.job_text,
        adapted_content=json.loads(row.adapted_content_json),
        pdf_filename=row.pdf_filename,
        pdf_path=row.pdf_path,
        created_at=row.created_at,
    )


@router.get("/{generation_id}/pdf")
def download_pdf(generation_id: int, db: Session = Depends(get_db)):
    row = _get_owned_generation(db, generation_id)

    path = Path(row.pdf_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Archivo PDF no encontrado.")

    return FileResponse(
        path=path,
        media_type="application/pdf",
        filename=row.pdf_filename,
    )


@router.delete("/{generation_id}")
def delete_generation(generation_id: int, db: Session = Depends(get_db)):
    row = _get_owned_generation(db, generation_id)

    path = Path(row.pdf_path)
    if path.exists():
        path.unlink()

    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/data/generated-dir")
def get_generated_dir():
    return {"path": str(GENERATED_DIR)}
