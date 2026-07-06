"""CV generation route."""

from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import GENERATED_DIR
from app.db import get_db
from app.models import Generation, Profile
from app.schemas import GenerateResponse
from app.services.crypto import decrypt_value
from app.services.gemini import adapt_cv_with_gemini
from app.services.github import fetch_github_context
from app.services.job_parser import parse_job_proposal
from app.services.pdf_generator import generate_cv_pdf

router = APIRouter(prefix="/api", tags=["generate"])


def _get_profile(db: Session) -> Profile:
    profile = db.get(Profile, 1)
    if not profile:
        raise HTTPException(status_code=400, detail="Configura tu perfil primero.")
    return profile


def _profile_personal_info(profile: Profile) -> dict[str, str | None]:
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
    db: Session = Depends(get_db),
):
    profile = _get_profile(db)

    if not profile.cv_text:
        raise HTTPException(status_code=400, detail="Sube tu CV base primero.")
    if not profile.api_key_encrypted:
        raise HTTPException(status_code=400, detail="Configura tu API key de Gemini.")

    previous_content: dict | None = None
    parsed_job: str | None = None
    title = (job_title or "").strip() or "Propuesta de trabajo"

    if previous_generation_id:
        previous = db.get(Generation, previous_generation_id)
        if not previous:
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
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al generar el CV: {exc}") from exc

    generation = Generation(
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
        created_at=generation.created_at,
    )
