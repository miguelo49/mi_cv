"""Profile and CV upload routes."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import MAX_UPLOAD_BYTES, UPLOADS_DIR
from app.db import get_db
from app.models import Generation, Profile
from app.schemas import (
    CVUploadResponse,
    ProfileCreate,
    ProfileRename,
    ProfileResponse,
    ProfileSummary,
    ProfileUpdate,
)
from app.services.crypto import decrypt_value, encrypt_value, mask_api_key
from app.services.pdf_parser import extract_text_from_pdf

router = APIRouter(tags=["profile"])


def _is_ready(profile: Profile) -> tuple[bool, list[str]]:
    missing: list[str] = []
    if not profile.api_key_encrypted:
        missing.append("api_key")
    if not profile.cv_text:
        missing.append("cv")
    return len(missing) == 0, missing


def _ensure_default_profile(db: Session) -> Profile:
    profiles = db.query(Profile).order_by(Profile.id).all()
    if not profiles:
        profile = Profile(display_name="Principal", is_active=True)
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile

    active = next((p for p in profiles if p.is_active), None)
    if not active:
        profiles[0].is_active = True
        db.commit()
        db.refresh(profiles[0])
        return profiles[0]
    return active


def get_active_profile(db: Session) -> Profile:
    return _ensure_default_profile(db)


def _profile_response(profile: Profile) -> ProfileResponse:
    is_ready, missing = _is_ready(profile)

    api_key_hint = None
    has_api_key = bool(profile.api_key_encrypted)
    if has_api_key:
        try:
            api_key_hint = mask_api_key(decrypt_value(profile.api_key_encrypted))
        except Exception:
            api_key_hint = "****"

    return ProfileResponse(
        id=profile.id,
        display_name=profile.display_name or "Principal",
        is_active=bool(profile.is_active),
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
        is_ready=is_ready,
        missing=missing,
    )


def _summary(profile: Profile) -> ProfileSummary:
    is_ready, _ = _is_ready(profile)
    return ProfileSummary(
        id=profile.id,
        display_name=profile.display_name or "Principal",
        is_active=bool(profile.is_active),
        is_ready=is_ready,
    )


@router.get("/api/profiles", response_model=list[ProfileSummary])
def list_profiles(db: Session = Depends(get_db)):
    _ensure_default_profile(db)
    rows = db.query(Profile).order_by(Profile.id).all()
    return [_summary(p) for p in rows]


@router.post("/api/profiles", response_model=ProfileSummary)
def create_profile(payload: ProfileCreate, db: Session = Depends(get_db)):
    _ensure_default_profile(db)
    name = (payload.display_name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="El nombre del perfil es obligatorio.")

    if payload.activate:
        db.query(Profile).update({Profile.is_active: False})

    profile = Profile(
        display_name=name,
        is_active=bool(payload.activate),
    )
    if not payload.activate:
        # Keep existing active; if none, activate this one
        active = db.query(Profile).filter(Profile.is_active.is_(True)).first()
        if not active:
            profile.is_active = True

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _summary(profile)


@router.post("/api/profiles/{profile_id}/activate", response_model=ProfileSummary)
def activate_profile(profile_id: int, db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")

    db.query(Profile).update({Profile.is_active: False})
    profile.is_active = True
    db.commit()
    db.refresh(profile)
    return _summary(profile)


@router.patch("/api/profiles/{profile_id}", response_model=ProfileSummary)
def rename_profile(profile_id: int, payload: ProfileRename, db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")

    name = (payload.display_name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="El nombre del perfil es obligatorio.")

    profile.display_name = name
    db.commit()
    db.refresh(profile)
    return _summary(profile)


@router.delete("/api/profiles/{profile_id}")
def delete_profile(profile_id: int, db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")

    total = db.query(Profile).count()
    if total <= 1:
        raise HTTPException(
            status_code=400,
            detail="No puedes eliminar el único perfil.",
        )

    was_active = bool(profile.is_active)

    # Remove generated PDFs and CV upload for this profile
    generations = db.query(Generation).filter(Generation.profile_id == profile_id).all()
    for gen in generations:
        path = Path(gen.pdf_path)
        if path.exists():
            path.unlink(missing_ok=True)

    if profile.cv_filename:
        for candidate in UPLOADS_DIR.glob(f"cv_base_{profile.id}_*"):
            candidate.unlink(missing_ok=True)
        # Legacy un-namespaced file
        legacy = UPLOADS_DIR / f"cv_base_{profile.cv_filename}"
        if legacy.exists():
            # Only delete if no other profile references the same filename
            others = (
                db.query(Profile)
                .filter(Profile.id != profile_id, Profile.cv_filename == profile.cv_filename)
                .count()
            )
            if others == 0:
                legacy.unlink(missing_ok=True)

    db.delete(profile)
    db.commit()

    if was_active:
        next_profile = db.query(Profile).order_by(Profile.id).first()
        if next_profile:
            next_profile.is_active = True
            db.commit()

    return {"ok": True}


@router.get("/api/profile", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db)):
    profile = get_active_profile(db)
    return _profile_response(profile)


@router.put("/api/profile", response_model=ProfileResponse)
def update_profile(payload: ProfileUpdate, db: Session = Depends(get_db)):
    profile = get_active_profile(db)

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


@router.post("/api/profile/cv", response_model=CVUploadResponse)
async def upload_cv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos PDF.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="El archivo supera el límite de 10 MB.")

    profile = get_active_profile(db)

    safe_name = Path(file.filename).name
    dest = UPLOADS_DIR / f"cv_base_{profile.id}_{safe_name}"
    dest.write_bytes(content)

    try:
        cv_text = extract_text_from_pdf(dest)
    except ValueError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Remove previous CV file for this profile if different
    if profile.cv_filename:
        old = UPLOADS_DIR / f"cv_base_{profile.id}_{profile.cv_filename}"
        if old.exists() and old != dest:
            old.unlink(missing_ok=True)

    profile.cv_filename = safe_name
    profile.cv_text = cv_text
    profile.cv_uploaded_at = datetime.utcnow()
    db.commit()

    return CVUploadResponse(
        cv_filename=safe_name,
        cv_uploaded_at=profile.cv_uploaded_at,
        text_length=len(cv_text),
    )
