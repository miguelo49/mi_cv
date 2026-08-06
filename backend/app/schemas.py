"""Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

PdfFormat = Literal["navy", "classic", "minimal", "emerald"]
PDF_FORMATS: tuple[str, ...] = ("navy", "classic", "minimal", "emerald")

CvLanguage = Literal["auto", "es", "en"]
CV_LANGUAGES: tuple[str, ...] = ("auto", "es", "en")

CreativityLevel = Literal["low", "medium", "high"]
CREATIVITY_LEVELS: tuple[str, ...] = ("low", "medium", "high")


class ProfileUpdate(BaseModel):
    github_url: str | None = None
    linkedin_url: str | None = None
    api_key: str | None = None
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    personal_notes: str | None = None


class ProfileResponse(BaseModel):
    id: int
    display_name: str
    is_active: bool = True
    github_url: str | None = None
    linkedin_url: str | None = None
    has_api_key: bool = False
    api_key_hint: str | None = None
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    personal_notes: str | None = None
    cv_filename: str | None = None
    cv_uploaded_at: datetime | None = None
    is_ready: bool = False
    missing: list[str] = Field(default_factory=list)


class ProfileSummary(BaseModel):
    id: int
    display_name: str
    is_active: bool
    is_ready: bool


class ProfileCreate(BaseModel):
    display_name: str
    activate: bool = True


class ProfileRename(BaseModel):
    display_name: str


class CVUploadResponse(BaseModel):
    cv_filename: str
    cv_uploaded_at: datetime
    text_length: int


class ExperienceItem(BaseModel):
    empresa: str
    puesto: str
    periodo: str
    logros: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    titulo: str
    institucion: str
    periodo: str


class ProjectItem(BaseModel):
    nombre: str
    descripcion: str
    tecnologias: list[str] = Field(default_factory=list)


class AdaptedCVContent(BaseModel):
    nombre: str
    titulo_profesional: str
    resumen: str
    experiencia: list[ExperienceItem] = Field(default_factory=list)
    habilidades: list[str] = Field(default_factory=list)
    educacion: list[EducationItem] = Field(default_factory=list)
    proyectos_destacados: list[ProjectItem] = Field(default_factory=list)
    idiomas: list[str] = Field(default_factory=list)


class GenerateResponse(BaseModel):
    id: int
    job_title: str
    adapted_content: AdaptedCVContent
    pdf_filename: str
    pdf_path: str
    created_at: datetime


class GenerationSummary(BaseModel):
    id: int
    job_title: str
    pdf_filename: str
    pdf_path: str
    created_at: datetime


class GenerationDetail(BaseModel):
    id: int
    job_title: str
    job_text: str
    adapted_content: dict[str, Any]
    pdf_filename: str
    pdf_path: str
    created_at: datetime
