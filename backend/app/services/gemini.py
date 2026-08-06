"""Adapt CV content using Google Gemini."""

from __future__ import annotations

import json
import re
import time
from typing import Any, Literal

import google.generativeai as genai

from app.config import GEMINI_MAX_RETRIES, GEMINI_MODELS
from app.schemas import AdaptedCVContent

CvLanguage = Literal["auto", "es", "en"]
CreativityLevel = Literal["low", "medium", "high"]

CREATIVITY_TEMPERATURE: dict[str, float] = {
    "low": 0.3,
    "medium": 0.55,
    "high": 0.85,
}

CREATIVITY_INSTRUCTIONS: dict[str, str] = {
    "low": """NIVEL DE CREATIVIDAD: BAJO (conservador)
- Mantén la estructura y el tono cercanos al CV original.
- Reordena ligeramente y destaca lo ya relevante para la oferta.
- Reformula solo lo necesario; no reescribas de forma agresiva.""",
    "medium": """NIVEL DE CREATIVIDAD: MEDIO (adaptación orientada)
- Reescribe título profesional, resumen y logros para alinearlos con la oferta.
- Prioriza y reordena experiencia/habilidades según relevancia para el puesto.
- Usa vocabulario y keywords de la oferta cuando coincidan con experiencia real.
- El resultado debe sentirse escrito para ESTA postulación, no una copia del CV base.""",
    "high": """NIVEL DE CREATIVIDAD: ALTO (adaptación máxima)
- Reencuadra con fuerza el perfil hacia el puesto: título, resumen y bullets deben resonar con la oferta.
- Reordena agresivamente: lo más relevante primero; omite o acorta lo poco útil para este rol.
- Reformula logros con el lenguaje de la oferta (sin inventar hechos).
- Selecciona y prioriza habilidades que coincidan con requisitos; deja el resto al final o fuera.
- El CV debe parecer escrito específicamente para esta vacante, no una variante genérica del original.""",
}


def _language_instruction(language: str) -> str:
    if language == "en":
        return (
            "IDIOMA DEL DOCUMENTO: inglés. "
            "Todo el contenido textual del CV (título, resumen, logros, educación, proyectos, idiomas) "
            "debe estar en inglés, aunque la oferta o el CV original estén en otro idioma."
        )
    if language == "es":
        return (
            "IDIOMA DEL DOCUMENTO: español. "
            "Todo el contenido textual del CV (título, resumen, logros, educación, proyectos, idiomas) "
            "debe estar en español, aunque la oferta o el CV original estén en otro idioma."
        )
    return (
        "IDIOMA DEL DOCUMENTO: automáticamente según la oferta. "
        "Si la oferta está en inglés, genera el CV en inglés; si está en español, en español. "
        "Si la oferta es mixta, prioriza el idioma predominante del texto de la oferta."
    )


def _adaptation_rules() -> str:
    return """ADAPTACIÓN A LA POSTULACIÓN (obligatorio):
- Analiza requisitos, responsabilidades y keywords de la oferta antes de redactar.
- "titulo_profesional" debe orientarse al rol solicitado (sin inventar un cargo falso); refleja el encaje con la vacante.
- "resumen" debe responder a: por qué este candidato encaja en ESTA oferta (3-5 oraciones). Incluye tecnologías/competencias pedidas que sí consten en el CV.
- En cada experiencia, prioriza logros alineados con la oferta; reformúlalos para evidenciar impacto relevante; deja o acorta lo genérico.
- "habilidades": ordena primero las que coinciden con la oferta; no copies la lista del CV base sin filtrar.
- NO copies párrafos del CV original casi literales: reescribe con foco en la vacante.
- Mantén veracidad: solo hechos presentes en el CV original, perfil o GitHub."""


def _build_prompt(
    cv_text: str,
    job_text: str,
    github_context: dict[str, Any],
    linkedin_url: str | None,
    personal_info: dict[str, str | None],
    previous_content: dict[str, Any] | None = None,
    feedback: str | None = None,
    language: str = "auto",
    creativity: str = "medium",
) -> str:
    linkedin_line = linkedin_url or "No proporcionado"
    github_json = json.dumps(github_context, ensure_ascii=False, indent=2)
    creativity_key = creativity if creativity in CREATIVITY_INSTRUCTIONS else "medium"

    personal_lines = []
    for key, label in [
        ("full_name", "Nombre preferido"),
        ("email", "Email"),
        ("phone", "Teléfono"),
        ("location", "Ubicación"),
        ("personal_notes", "Notas personales"),
    ]:
        value = personal_info.get(key)
        if value:
            personal_lines.append(f"- {label}: {value}")
    personal_block = "\n".join(personal_lines) if personal_lines else "No proporcionada."

    regeneration_block = ""
    if previous_content and feedback:
        prev_json = json.dumps(previous_content, ensure_ascii=False, indent=2)
        regeneration_block = f"""
REGENERACIÓN CON FEEDBACK DEL USUARIO:
El usuario ya recibió una versión anterior del CV y pide ajustes. Usa la versión anterior como base y aplica el feedback.

VERSIÓN ANTERIOR:
{prev_json}

FEEDBACK DEL USUARIO (aplicar obligatoriamente):
{feedback.strip()}
"""

    return f"""Eres un experto en redacción de CVs profesionales orientados a ATS y a postulaciones concretas.

Tu tarea es ADAPTAR el CV del candidato a la oferta de trabajo: el resultado debe ser claramente distinto del CV base y alineado con los requisitos del puesto.

REGLAS ESTRICTAS:
- NO inventes experiencia, empresas, títulos, fechas ni logros que no estén en el CV original o la información personal del perfil.
- Si hay datos de GitHub disponibles, úsalos solo como referencia secundaria; si no hay GitHub, ignora esa sección por completo.
- Puedes reformular, condensar, reordenar y seleccionar información existente.
- Prioriza SIEMPRE la experiencia laboral profesional sobre proyectos personales o repos de GitHub.
- La sección "proyectos_destacados" es SECUNDARIA: incluye como máximo 1-2 proyectos y solo si son directamente relevantes para la oferta. Si no hay proyectos claramente relevantes, devuelve una lista vacía [].
- Usa GitHub solo para complementar habilidades técnicas cuando sea coherente con el CV; no conviertas repos personales en experiencia laboral.
- Si hay "Nombre preferido" en la información personal, úsalo como "nombre" en el JSON.
- Incorpora email, teléfono y ubicación del perfil cuando estén disponibles (no inventes contacto).
- Usa las notas personales del perfil para enriquecer el resumen o habilidades cuando sea pertinente.
- El tono debe ser profesional, directo y con impacto.
- {_language_instruction(language)}
- Responde ÚNICAMENTE con JSON válido, sin markdown ni texto adicional.

{_adaptation_rules()}

{CREATIVITY_INSTRUCTIONS[creativity_key]}

ESTILO REDACCIONAL (CV en español):
- Ordena "experiencia" en orden cronológico inverso: del puesto más reciente al más antiguo, según el campo "periodo".
- En "logros" de cada experiencia, redacta cada ítem con verbo en INFINITIVO al inicio (Desarrollar, Implementar, Liderar, Optimizar, Gestionar…).
- NO uses pretérito indefinido ni pretérito perfecto en logros (evita "Desarrollé", "He implementado", "Gestionó").
- En "resumen", "titulo_profesional" y "descripcion" de proyectos, NO uses tercera persona ni verbos como "posee", "cuenta con", "tiene", "es un profesional que".
- Prefiere construcciones nominales con "con": "Desarrollador con experiencia en…", "Profesional con trayectoria en…", "Con sólidos conocimientos en…".
- Ejemplo de resumen correcto: "Desarrollador backend con experiencia en Python y APIs REST. Perfil orientado al trabajo en equipo y a soluciones escalables."
- Ejemplo de logro correcto: "Desarrollar APIs REST con FastAPI para integración de servicios internos."

ESTILO REDACCIONAL (CV en inglés):
- Ordena "experiencia" en reverse chronological order (most recent first).
- Usa verbos de acción en pasado en logros (Developed, Led, Implemented…).
- Title and summary should use natural English professional tone (no third-person "he/she is").

LinkedIn (solo referencia, no scrapear): {linkedin_line}

INFORMACIÓN PERSONAL DEL PERFIL:
{personal_block}

DATOS DE GITHUB (referencia secundaria):
{github_json}
{regeneration_block}
CV ORIGINAL:
{cv_text}

OFERTA DE TRABAJO:
{job_text}

Formato JSON requerido:
{{
  "nombre": "string",
  "titulo_profesional": "string orientado a la oferta",
  "resumen": "string de 3-5 oraciones",
  "experiencia": [
    {{"empresa": "string", "puesto": "string", "periodo": "string", "logros": ["string"]}}
  ],
  "habilidades": ["string"],
  "educacion": [
    {{"titulo": "string", "institucion": "string", "periodo": "string"}}
  ],
  "proyectos_destacados": [
    {{"nombre": "string", "descripcion": "string", "tecnologias": ["string"]}}
  ],
  "idiomas": ["string"]
}}"""


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def _experience_sort_key(periodo: str) -> tuple[int, int]:
    """Most recent experience first (reverse chronological)."""
    lowered = periodo.lower()
    years = [int(match) for match in re.findall(r"\b(?:19|20)\d{2}\b", periodo)]
    is_current = any(
        word in lowered
        for word in ("actualidad", "present", "actual", "hoy", "now", "current")
    )
    end_year = 9999 if is_current else (max(years) if years else 0)
    start_year = min(years) if years else 0
    return (end_year, start_year)


def _sort_experience(content: AdaptedCVContent) -> AdaptedCVContent:
    if len(content.experiencia) < 2:
        return content
    sorted_experience = sorted(
        content.experiencia,
        key=lambda item: _experience_sort_key(item.periodo),
        reverse=True,
    )
    return content.model_copy(update={"experiencia": sorted_experience})


def _is_quota_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "429" in msg or "quota" in msg or "resourceexhausted" in msg


def _has_zero_quota(exc: Exception) -> bool:
    return "limit: 0" in str(exc)


def _retry_delay_seconds(exc: Exception, attempt: int) -> float:
    match = re.search(r"retry in ([0-9.]+)s", str(exc), re.IGNORECASE)
    if match:
        return float(match.group(1)) + 0.5
    return min(2**attempt, 8)


def _quota_error_message(exc: Exception) -> str:
    if _has_zero_quota(exc):
        return (
            "Tu API key no tiene cuota activa para Gemini. "
            "En Google AI Studio, abre tu proyecto → Configuración → activa facturación "
            "(el tier gratuito sigue sin cobrar hasta superar los límites). "
            "Luego crea una API key nueva en ese proyecto. "
            "Más info: https://ai.google.dev/gemini-api/docs/rate-limits"
        )
    return (
        "Cuota de Gemini agotada temporalmente. Espera un minuto e inténtalo de nuevo. "
        "Revisa tu uso en https://ai.dev/rate-limit"
    )


def _generation_config(creativity: str) -> dict[str, Any]:
    temperature = CREATIVITY_TEMPERATURE.get(creativity, CREATIVITY_TEMPERATURE["medium"])
    return {
        "temperature": temperature,
        "response_mime_type": "application/json",
    }


def _generate_with_model(
    api_key: str, model_name: str, prompt: str, creativity: str
) -> str:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)
    response = model.generate_content(
        prompt, generation_config=_generation_config(creativity)
    )
    raw = response.text or ""
    if not raw.strip():
        raise ValueError("Gemini no devolvió contenido.")
    return raw


def adapt_cv_with_gemini(
    api_key: str,
    cv_text: str,
    job_text: str,
    github_context: dict[str, Any],
    linkedin_url: str | None,
    personal_info: dict[str, str | None] | None = None,
    previous_content: dict[str, Any] | None = None,
    feedback: str | None = None,
    language: str = "auto",
    creativity: str = "medium",
) -> AdaptedCVContent:
    prompt = _build_prompt(
        cv_text,
        job_text,
        github_context,
        linkedin_url,
        personal_info or {},
        previous_content,
        feedback,
        language=language,
        creativity=creativity,
    )
    last_quota_error: Exception | None = None

    for model_name in GEMINI_MODELS:
        for attempt in range(GEMINI_MAX_RETRIES):
            try:
                raw = _generate_with_model(api_key, model_name, prompt, creativity)
                data = _extract_json(raw)
                return _sort_experience(AdaptedCVContent.model_validate(data))
            except ValueError:
                raise
            except Exception as exc:
                if not _is_quota_error(exc):
                    raise ValueError(f"Error de Gemini ({model_name}): {exc}") from exc

                last_quota_error = exc
                if _has_zero_quota(exc):
                    break
                time.sleep(_retry_delay_seconds(exc, attempt))

    if last_quota_error:
        raise ValueError(_quota_error_message(last_quota_error))

    raise ValueError("No se pudo conectar con Gemini. Verifica tu API key.")
