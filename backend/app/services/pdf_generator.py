"""Generate PDF from adapted CV content."""

from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path

from weasyprint import HTML

from app.schemas import AdaptedCVContent

FONTS_DIR = Path(__file__).resolve().parent.parent.parent / "fonts"


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "_", text, flags=re.UNICODE)
    return text[:60] or "propuesta"


def _font_url(filename: str) -> str:
    return (FONTS_DIR / filename).as_uri()


def _language_level(text: str) -> int:
    lowered = text.lower()
    if any(word in lowered for word in ("nativo", "native", "materno", "lengua materna")):
        return 100
    if "c2" in lowered:
        return 95
    if "c1" in lowered:
        return 85
    if "b2" in lowered:
        return 65
    if "b1" in lowered:
        return 50
    if "a2" in lowered:
        return 35
    if "a1" in lowered:
        return 25
    if any(word in lowered for word in ("avanzado", "advanced", "fluido", "fluent")):
        return 85
    if any(word in lowered for word in ("intermedio", "intermediate", "medio")):
        return 55
    if any(word in lowered for word in ("básico", "basico", "basic", "elemental")):
        return 30
    return 60


def _parse_language(item: str) -> tuple[str, str, int]:
    cleaned = item.strip()
    if ":" in cleaned:
        name, detail = cleaned.split(":", 1)
    elif " - " in cleaned:
        name, detail = cleaned.split(" - ", 1)
    else:
        name, detail = cleaned, cleaned
    return name.strip(), detail.strip(), _language_level(cleaned)


def _render_html(
    content: AdaptedCVContent,
    github_url: str | None,
    linkedin_url: str | None,
    email: str | None = None,
    phone: str | None = None,
    location: str | None = None,
) -> str:
    def esc(value: str) -> str:
        return html.escape(value)

    contact_items = []
    if location:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-icon">&#9679;</span>'
            f'<div><span class="contact-label">Ubicación</span>{esc(location)}</div></div>'
        )
    if phone:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-icon">&#9679;</span>'
            f'<div><span class="contact-label">Teléfono</span>{esc(phone)}</div></div>'
        )
    if email:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-icon">&#9679;</span>'
            f'<div><span class="contact-label">Email</span>{esc(email)}</div></div>'
        )
    if github_url:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-icon">&#9679;</span>'
            f'<div><span class="contact-label">GitHub</span>'
            f'<a href="{esc(github_url)}">{esc(github_url.replace("https://", ""))}</a></div></div>'
        )
    if linkedin_url:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-icon">&#9679;</span>'
            f'<div><span class="contact-label">LinkedIn</span>'
            f'<a href="{esc(linkedin_url)}">{esc(linkedin_url.replace("https://", ""))}</a></div></div>'
        )
    contact_html = "".join(contact_items)

    skills_html = "".join(f"<li>{esc(skill)}</li>" for skill in content.habilidades)
    if not skills_html:
        skills_html = "<li>—</li>"

    languages_html = ""
    for item in content.idiomas:
        name, detail, level = _parse_language(item)
        languages_html += f"""
        <div class="lang-item">
          <div class="lang-header">
            <span class="lang-name">{esc(name)}</span>
            <span class="lang-detail">{esc(detail)}</span>
          </div>
          <div class="lang-bar"><span style="width: {level}%;"></span></div>
        </div>"""
    if not languages_html:
        languages_html = '<div class="lang-item"><span class="lang-name">—</span></div>'

    exp_html = ""
    for item in content.experiencia:
        logros = "".join(f"<li>{esc(l)}</li>" for l in item.logros)
        exp_html += f"""
        <div class="timeline-item">
          <div class="timeline-marker"></div>
          <div class="timeline-content">
            <div class="entry-header">
              <div>
                <div class="entry-title">{esc(item.puesto)}</div>
                <div class="entry-sub">{esc(item.empresa)}</div>
              </div>
              <span class="entry-date">{esc(item.periodo)}</span>
            </div>
            <ul>{logros}</ul>
          </div>
        </div>"""

    edu_html = ""
    for item in content.educacion:
        edu_html += f"""
        <div class="edu-item">
          <div class="entry-header">
            <div>
              <div class="entry-title">{esc(item.titulo)}</div>
              <div class="entry-sub">{esc(item.institucion)}</div>
            </div>
            <span class="entry-date">{esc(item.periodo)}</span>
          </div>
        </div>"""

    proj_html = ""
    for item in content.proyectos_destacados:
        techs = "".join(f"<span class='tag tag-sm'>{esc(t)}</span>" for t in item.tecnologias)
        proj_html += f"""
        <div class="project-item">
          <div class="entry-title">{esc(item.nombre)}</div>
          <p class="project-desc">{esc(item.descripcion)}</p>
          <div class="tags">{techs}</div>
        </div>"""

    projects_section = ""
    if content.proyectos_destacados:
        projects_section = f"""
        <section class="section">
          <div class="section-heading">
            <span class="section-icon">&#9632;</span>
            <h2>Proyectos relevantes</h2>
          </div>
          {proj_html}
        </section>"""

    font_regular = _font_url("SourceSans3-Regular.woff2")
    font_semibold = _font_url("SourceSans3-Semibold.woff2")
    font_bold = _font_url("SourceSans3-Bold.woff2")
    font_serif = _font_url("SourceSerif4-Semibold.woff2")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8"/>
  <style>
    @page {{
      size: A4;
      margin: 0;
    }}
    @font-face {{
      font-family: 'Source Sans 3';
      src: url('{font_regular}') format('woff2');
      font-weight: 400;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'Source Sans 3';
      src: url('{font_semibold}') format('woff2');
      font-weight: 600;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'Source Sans 3';
      src: url('{font_bold}') format('woff2');
      font-weight: 700;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'Source Serif 4';
      src: url('{font_serif}') format('woff2');
      font-weight: 600;
      font-style: normal;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      font-family: 'Source Sans 3', 'DejaVu Sans', sans-serif;
      color: #334155;
      font-size: 10pt;
      line-height: 1.5;
      margin: 0;
      padding: 0;
    }}
    .sidebar {{
      position: fixed;
      top: 0;
      left: 0;
      bottom: 0;
      width: 32%;
      background: #1e3a5f;
      color: #f1f5f9;
      padding: 30px 22px;
      z-index: 1;
    }}
    .sidebar-block {{
      margin-bottom: 22px;
      padding-top: 16px;
      border-top: 1px solid rgba(255, 255, 255, 0.15);
    }}
    .sidebar-block:first-child {{
      border-top: none;
      padding-top: 0;
    }}
    .sidebar-block h3 {{
      margin: 0 0 10px;
      font-size: 8.5pt;
      text-transform: uppercase;
      letter-spacing: 0.14em;
      color: #93c5fd;
      font-weight: 600;
    }}
    .contact-item {{
      display: flex;
      gap: 8px;
      margin-bottom: 10px;
      font-size: 8.8pt;
      line-height: 1.35;
      word-break: break-word;
    }}
    .contact-icon {{
      color: #60a5fa;
      font-size: 7pt;
      line-height: 1.8;
      flex-shrink: 0;
    }}
    .contact-label {{
      display: block;
      font-size: 7pt;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #93c5fd;
      margin-bottom: 1px;
    }}
    .sidebar a {{
      color: #dbeafe;
      text-decoration: none;
    }}
    .skill-list {{
      margin: 0;
      padding-left: 16px;
      color: #e2e8f0;
      font-size: 8.8pt;
    }}
    .skill-list li {{
      margin-bottom: 5px;
    }}
    .lang-item {{
      margin-bottom: 12px;
    }}
    .lang-header {{
      display: flex;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 4px;
      font-size: 8.8pt;
    }}
    .lang-name {{
      font-weight: 600;
      color: #f8fafc;
    }}
    .lang-detail {{
      color: #bfdbfe;
      font-size: 8pt;
      text-align: right;
    }}
    .lang-bar {{
      height: 4px;
      background: rgba(255, 255, 255, 0.15);
      border-radius: 999px;
      overflow: hidden;
    }}
    .lang-bar span {{
      display: block;
      height: 100%;
      background: linear-gradient(90deg, #60a5fa, #93c5fd);
      border-radius: 999px;
    }}
    .main {{
      margin-left: 32%;
      width: 68%;
      padding: 32px 34px 28px 30px;
      background: #fff;
      min-height: 297mm;
    }}
    .hero {{
      margin-bottom: 24px;
      padding-bottom: 18px;
      border-bottom: 2px solid #e2e8f0;
    }}
    .hero h1 {{
      font-family: 'Source Serif 4', Georgia, serif;
      font-size: 26pt;
      font-weight: 600;
      margin: 0 0 6px;
      line-height: 1.05;
      color: #1e3a5f;
      letter-spacing: -0.01em;
    }}
    .hero .subtitle {{
      font-size: 12pt;
      color: #64748b;
      font-weight: 600;
      margin: 0;
    }}
    .section {{
      margin-bottom: 20px;
    }}
    .section-heading {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 12px;
      break-after: avoid-page;
    }}
    .section-icon {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 18px;
      height: 18px;
      background: #1e3a5f;
      color: #fff;
      font-size: 8pt;
      line-height: 1;
    }}
    .section h2 {{
      font-size: 10.5pt;
      margin: 0;
      color: #1e3a5f;
      font-weight: 700;
      letter-spacing: 0.04em;
    }}
    .summary {{
      margin: 0;
      color: #475569;
      font-size: 10.2pt;
      line-height: 1.55;
    }}
    .timeline {{
      position: relative;
      padding-left: 18px;
      border-left: 2px solid #cbd5e1;
    }}
    .timeline-item {{
      position: relative;
      margin-bottom: 16px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .timeline-marker {{
      position: absolute;
      left: -24px;
      top: 4px;
      width: 10px;
      height: 10px;
      background: #fff;
      border: 2px solid #3b82f6;
      border-radius: 2px;
    }}
    .timeline-content {{
      padding-left: 4px;
    }}
    .entry-header {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 4px;
    }}
    .entry-title {{
      font-weight: 700;
      color: #0f172a;
      font-size: 10.5pt;
    }}
    .entry-sub {{
      color: #64748b;
      font-size: 9.5pt;
      margin-top: 1px;
    }}
    .entry-date {{
      color: #64748b;
      font-size: 8.8pt;
      white-space: nowrap;
      font-weight: 600;
      flex-shrink: 0;
    }}
    ul {{
      margin: 4px 0 0 14px;
      padding: 0;
      color: #475569;
    }}
    li {{
      margin-bottom: 3px;
      break-inside: avoid;
      page-break-inside: avoid;
      orphans: 2;
      widows: 2;
    }}
    .edu-item {{
      margin-bottom: 10px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .project-item {{
      margin-bottom: 12px;
      padding-left: 12px;
      border-left: 2px solid #e2e8f0;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .project-desc {{
      margin: 3px 0 5px;
      color: #64748b;
      font-size: 9pt;
    }}
    .tag {{
      display: inline-block;
      background: #eff6ff;
      color: #1e40af;
      border: 1px solid #bfdbfe;
      padding: 2px 8px;
      border-radius: 999px;
      margin: 0 4px 4px 0;
      font-size: 7.8pt;
    }}
    .tag-sm {{
      font-size: 7.2pt;
      padding: 2px 6px;
    }}
    .tags {{
      margin-top: 2px;
    }}
  </style>
</head>
<body>
    <aside class="sidebar">
      <div class="sidebar-block">
        <h3>Contacto</h3>
        {contact_html or '<div class="contact-item"><div>Sin datos de contacto</div></div>'}
      </div>
      <div class="sidebar-block">
        <h3>Habilidades</h3>
        <ul class="skill-list">{skills_html}</ul>
      </div>
      <div class="sidebar-block">
        <h3>Idiomas</h3>
        {languages_html}
      </div>
    </aside>
    <main class="main">
      <header class="hero">
        <h1>{esc(content.nombre)}</h1>
        <p class="subtitle">{esc(content.titulo_profesional)}</p>
      </header>
      <section class="section">
        <div class="section-heading">
          <span class="section-icon">&#9632;</span>
          <h2>Perfil profesional</h2>
        </div>
        <p class="summary">{esc(content.resumen)}</p>
      </section>
      <section class="section">
        <div class="section-heading">
          <span class="section-icon">&#9632;</span>
          <h2>Experiencia laboral</h2>
        </div>
        <div class="timeline">
          {exp_html or '<p class="summary">Sin experiencia registrada.</p>'}
        </div>
      </section>
      <section class="section">
        <div class="section-heading">
          <span class="section-icon">&#9632;</span>
          <h2>Formación académica</h2>
        </div>
        {edu_html or '<p class="summary">Sin educación registrada.</p>'}
      </section>
      {projects_section}
    </main>
</body>
</html>"""


def generate_cv_pdf(
    content: AdaptedCVContent,
    output_dir: Path,
    job_title: str,
    github_url: str | None,
    linkedin_url: str | None,
    email: str | None = None,
    phone: str | None = None,
    location: str | None = None,
) -> tuple[Path, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    filename = f"CV_{_slugify(job_title)}_{date_str}.pdf"
    output_path = output_dir / filename

    html_content = _render_html(
        content,
        github_url,
        linkedin_url,
        email=email,
        phone=phone,
        location=location,
    )
    HTML(string=html_content, base_url=str(FONTS_DIR)).write_pdf(output_path)

    return output_path, filename
