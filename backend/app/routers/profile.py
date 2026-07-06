"""Profile and CV upload routes."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import MAX_UPLOAD_BYTES, UPLOADS_DIR
from app.db import get_db
from app.models import Profile
from app.schemas import CVUploadResponse, ProfileResponse, ProfileUpdate
from app.services.crypto import decrypt_value, encrypt_value, mask_api_key
from app.services.pdf_parser import extract_text_from_pdf

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _get_or_create_profile(db: Session) -> Profile:
    profile = db.get(Profile, 1)
    if not profile:
        profile = Profile(id=1)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def _profile_response(profile: Profile) -> ProfileResponse:
    missing: list[str] = []
    if not profile.api_key_encrypted:
        missing.append("api_key")
    if not profile.cv_text:
        missing.append("cv")

    api_key_hint = None
    has_api_key = bool(profile.api_key_encrypted)
    if has_api_key:
        try:
            api_key_hint = mask_api_key(decrypt_value(profile.api_key_encrypted))
        except Exception:
            api_key_hint = "****"

    return ProfileResponse(
        github_url=profile.github_url,
        linkedin_url=profile.linkedin_url,
        has_api_key=has_api_key,
        api_key_hint=api_key_hint,
        full_name=profile.full_name,
        email=profile.email,
        phone=profile.phone,
        location=profile.location,
        personal_notes=profile.personal_notes,
        cv_filename=profile.cv_filename,
        cv_uploaded_at=profile.cv_uploaded_at,
        is_ready=len(missing) == 0,
        missing=missing,
    )


@router.get("", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db)):
    profile = _get_or_create_profile(db)
    return _profile_response(profile)


@router.put("", response_model=ProfileResponse)
def update_profile(payload: ProfileUpdate, db: Session = Depends(get_db)):
    profile = _get_or_create_profile(db)

    if payload.github_url is not None:
        profile.github_url = payload.github_url.strip() or None
    if payload.linkedin_url is not None:
        profile.linkedin_url = payload.linkedin_url.strip() or None
    if payload.api_key is not None:
        key = payload.api_key.strip()
        profile.api_key_encrypted = encrypt_value(key) if key else None
    if payload.full_name is not None:
        profile.full_name = payload.full_name.strip() or None
    if payload.email is not None:
        profile.email = payload.email.strip() or None
    if payload.phone is not None:
        profile.phone = payload.phone.strip() or None
    if payload.location is not None:
        profile.location = payload.location.strip() or None
    if payload.personal_notes is not None:
        profile.personal_notes = payload.personal_notes.strip() or None

    db.commit()
    db.refresh(profile)
    return _profile_response(profile)


@router.post("/cv", response_model=CVUploadResponse)
async def upload_cv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos PDF.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="El archivo supera el límite de 10 MB.")

    profile = _get_or_create_profile(db)

    safe_name = Path(file.filename).name
    dest = UPLOADS_DIR / f"cv_base_{safe_name}"
    dest.write_bytes(content)

    try:
        cv_text = extract_text_from_pdf(dest)
    except ValueError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    profile.cv_filename = safe_name
    profile.cv_text = cv_text
    profile.cv_uploaded_at = datetime.utcnow()
    db.commit()

    return CVUploadResponse(
        cv_filename=safe_name,
        cv_uploaded_at=profile.cv_uploaded_at,
        text_length=len(cv_text),
    )
