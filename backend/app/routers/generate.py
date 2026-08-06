"""CV generation route."""

from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import GENERATED_DIR
from app.db import get_db
from app.models import Generation
from app.routers.profile import get_active_profile
from app.schemas import PDF_FORMATS, CV_LANGUAGES, CREATIVITY_LEVELS, GenerateResponse
from app.services.crypto import decrypt_value
from app.services.gemini import adapt_cv_with_gemini
from app.services.github import fetch_github_context
from app.services.job_parser import parse_job_proposal
from app.services.pdf_generator import generate_cv_pdf

router = APIRouter(prefix="/api", tags=["generate"])


def _profile_personal_info(profile) -> dict[str, str | None]:
    return {
        "full_name": profile.full_name,
        "email": profile.email,
        "phone": profile.phone,
        "location": profile.location,
        "personal_notes": profile.personal_notes,
    }


@router.post("/generate", response_model=GenerateResponse)
async def generate_cv(
    job_title: str | None = Form(None),
    job_text: str | None = Form(None),
    job_file: UploadFile | None = File(None),
    feedback: str | None = Form(None),
    previous_generation_id: int | None = Form(None),
    pdf_format: str | None = Form("navy"),
    language: str | None = Form("auto"),
    creativity: str | None = Form("medium"),
    db: Session = Depends(get_db),
):
    profile = get_active_profile(db)

    if not profile.cv_text:
        raise HTTPException(status_code=400, detail="Sube tu CV base primero.")
    if not profile.api_key_encrypted:
        raise HTTPException(status_code=400, detail="Configura tu API key de Gemini.")

    fmt = (pdf_format or "navy").strip().lower()
    if fmt not in PDF_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato PDF inválido. Usa uno de: {', '.join(PDF_FORMATS)}",
        )

    lang = (language or "auto").strip().lower()
    if lang not in CV_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Idioma inválido. Usa uno de: {', '.join(CV_LANGUAGES)}",
        )

    creat = (creativity or "medium").strip().lower()
    if creat not in CREATIVITY_LEVELS:
        raise HTTPException(
            status_code=400,
            detail=f"Creatividad inválida. Usa uno de: {', '.join(CREATIVITY_LEVELS)}",
        )

    previous_content: dict | None = None
    parsed_job: str | None = None
    title = (job_title or "").strip() or "Propuesta de trabajo"

    if previous_generation_id:
        previous = db.get(Generation, previous_generation_id)
        if not previous:
            raise HTTPException(status_code=404, detail="Generación anterior no encontrada.")
        if previous.profile_id != profile.id:
            raise HTTPException(status_code=404, detail="Generación anterior no encontrada.")
        if not (feedback or "").strip():
            raise HTTPException(
                status_code=400,
                detail="Indica qué quieres mejorar antes de regenerar.",
            )
        previous_content = json.loads(previous.adapted_content_json)
        parsed_job = previous.job_text
        title = previous.job_title
    else:
        try:
            parsed_job = await parse_job_proposal(job_text, job_file)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        github_context = await fetch_github_context(profile.github_url)
        api_key = decrypt_value(profile.api_key_encrypted)
        adapted = adapt_cv_with_gemini(
            api_key=api_key,
            cv_text=profile.cv_text,
            job_text=parsed_job,
            github_context=github_context,
            linkedin_url=profile.linkedin_url,
            personal_info=_profile_personal_info(profile),
            previous_content=previous_content,
            feedback=(feedback or "").strip() or None,
            language=lang,
            creativity=creat,
        )
        pdf_path, pdf_filename = generate_cv_pdf(
            content=adapted,
            output_dir=GENERATED_DIR,
            job_title=title,
            github_url=profile.github_url,
            linkedin_url=profile.linkedin_url,
            email=profile.email,
            phone=profile.phone,
            location=profile.location,
            pdf_format=fmt,
            language=lang,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al generar el CV: {exc}") from exc

    generation = Generation(
        profile_id=profile.id,
        job_title=title,
        job_text=parsed_job,
        adapted_content_json=adapted.model_dump_json(),
        pdf_path=str(pdf_path),
        pdf_filename=pdf_filename,
        created_at=datetime.utcnow(),
    )
    db.add(generation)
    db.commit()
    db.refresh(generation)

    return GenerateResponse(
        id=generation.id,
        job_title=generation.job_title,
        adapted_content=adapted,
        pdf_filename=generation.pdf_filename,
        pdf_path=generation.pdf_path,
        created_at=generation.created_at,
    )
