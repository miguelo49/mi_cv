"""Generate PDF from adapted CV content."""

from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path

from weasyprint import HTML

from app.schemas import AdaptedCVContent


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "_", text, flags=re.UNICODE)
    return text[:60] or "propuesta"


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
    if email:
        contact_items.append(f'<div class="contact-item"><span class="contact-label">Email</span>{esc(email)}</div>')
    if phone:
        contact_items.append(f'<div class="contact-item"><span class="contact-label">Tel</span>{esc(phone)}</div>')
    if location:
        contact_items.append(f'<div class="contact-item"><span class="contact-label">Ubicación</span>{esc(location)}</div>')
    if github_url:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-label">GitHub</span>'
            f'<a href="{esc(github_url)}">{esc(github_url.replace("https://", ""))}</a></div>'
        )
    if linkedin_url:
        contact_items.append(
            f'<div class="contact-item"><span class="contact-label">LinkedIn</span>'
            f'<a href="{esc(linkedin_url)}">{esc(linkedin_url.replace("https://", ""))}</a></div>'
        )
    contact_html = "".join(contact_items)

    exp_html = ""
    for item in content.experiencia:
        logros = "".join(f"<li>{esc(l)}</li>" for l in item.logros)
        exp_html += f"""
        <div class="entry">
          <div class="entry-header">
            <div>
              <div class="entry-title">{esc(item.puesto)}</div>
              <div class="entry-sub">{esc(item.empresa)}</div>
            </div>
            <span class="entry-date">{esc(item.periodo)}</span>
          </div>
          <ul>{logros}</ul>
        </div>"""

    edu_html = ""
    for item in content.educacion:
        edu_html += f"""
        <div class="entry compact">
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
        <div class="entry compact project">
          <div class="entry-title">{esc(item.nombre)}</div>
          <p class="project-desc">{esc(item.descripcion)}</p>
          <div class="tags">{techs}</div>
        </div>"""

    skills = "".join(f"<span class='tag'>{esc(s)}</span>" for s in content.habilidades)
    idiomas = ", ".join(esc(i) for i in content.idiomas)

    projects_section = ""
    if content.proyectos_destacados:
        projects_section = f"""
        <section class="section section-muted">
          <h2>Proyectos relevantes</h2>
          {proj_html}
        </section>"""

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8"/>
  <style>
    @page {{
      size: A4;
      margin: 0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: 'DejaVu Sans', sans-serif;
      color: #1e293b;
      font-size: 10pt;
      line-height: 1.45;
      margin: 0;
    }}
    .layout {{
      display: flex;
      min-height: 297mm;
    }}
    .sidebar {{
      width: 34%;
      background: linear-gradient(180deg, #0f2f5e 0%, #1a5098 55%, #2563eb 100%);
      color: #f8fafc;
      padding: 28px 22px;
    }}
    .sidebar h1 {{
      font-size: 22pt;
      margin: 0 0 6px;
      line-height: 1.1;
      color: #fff;
      letter-spacing: 0.02em;
    }}
    .sidebar .subtitle {{
      font-size: 11pt;
      color: #bfdbfe;
      margin-bottom: 18px;
      font-weight: 600;
    }}
    .sidebar-block {{
      margin-bottom: 18px;
      padding-top: 14px;
      border-top: 1px solid rgba(255, 255, 255, 0.18);
    }}
    .sidebar-block h3 {{
      margin: 0 0 8px;
      font-size: 9pt;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      color: #93c5fd;
    }}
    .contact-item {{
      margin-bottom: 6px;
      font-size: 8.8pt;
      line-height: 1.35;
      word-break: break-word;
    }}
    .contact-label {{
      display: block;
      font-size: 7.5pt;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #93c5fd;
      margin-bottom: 1px;
    }}
    .sidebar a {{
      color: #dbeafe;
      text-decoration: none;
    }}
    .tag {{
      display: inline-block;
      background: rgba(255, 255, 255, 0.14);
      color: #eff6ff;
      border: 1px solid rgba(191, 219, 254, 0.35);
      padding: 3px 8px;
      border-radius: 999px;
      margin: 0 4px 4px 0;
      font-size: 8.2pt;
    }}
    .tag-sm {{
      font-size: 7.5pt;
      padding: 2px 7px;
    }}
    .main {{
      width: 66%;
      padding: 28px 30px 28px 26px;
      background: #fff;
    }}
    .section {{
      margin-bottom: 18px;
    }}
    .section h2 {{
      font-size: 11pt;
      margin: 0 0 10px;
      color: #1e4d8c;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      border-bottom: 2px solid #dbeafe;
      padding-bottom: 5px;
    }}
    .section-muted h2 {{
      color: #64748b;
      border-bottom-color: #e2e8f0;
      font-size: 9.5pt;
    }}
    .summary {{
      margin: 0;
      color: #334155;
      font-size: 10.2pt;
    }}
    .entry {{
      margin-bottom: 12px;
      padding-left: 10px;
      border-left: 3px solid #3b82f6;
    }}
    .entry.compact {{
      border-left-color: #93c5fd;
      margin-bottom: 8px;
    }}
    .entry.project {{
      border-left-color: #cbd5e1;
    }}
    .entry-header {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 4px;
    }}
    .entry-title {{
      font-weight: bold;
      color: #0f172a;
      font-size: 10.5pt;
    }}
    .entry-sub {{
      color: #475569;
      font-size: 9.5pt;
      margin-top: 1px;
    }}
    .entry-date {{
      color: #64748b;
      font-size: 8.8pt;
      white-space: nowrap;
      font-weight: 600;
    }}
    ul {{
      margin: 4px 0 0 14px;
      padding: 0;
      color: #334155;
    }}
    li {{
      margin-bottom: 3px;
    }}
    .project-desc {{
      margin: 3px 0 5px;
      color: #64748b;
      font-size: 9pt;
    }}
    .tags {{
      margin-top: 2px;
    }}
    .languages {{
      margin: 0;
      color: #475569;
      font-size: 9.8pt;
    }}
  </style>
</head>
<body>
  <div class="layout">
    <aside class="sidebar">
      <h1>{esc(content.nombre)}</h1>
      <div class="subtitle">{esc(content.titulo_profesional)}</div>
      <div class="sidebar-block">
        <h3>Contacto</h3>
        {contact_html or '<div class="contact-item">Sin datos de contacto</div>'}
      </div>
      <div class="sidebar-block">
        <h3>Habilidades</h3>
        <div>{skills or '<span class="tag">—</span>'}</div>
      </div>
    </aside>
    <main class="main">
      <section class="section">
        <h2>Resumen</h2>
        <p class="summary">{esc(content.resumen)}</p>
      </section>
      <section class="section">
        <h2>Experiencia</h2>
        {exp_html or '<p class="summary">Sin experiencia registrada.</p>'}
      </section>
      <section class="section">
        <h2>Educación</h2>
        {edu_html or '<p class="summary">Sin educación registrada.</p>'}
      </section>
      <section class="section">
        <h2>Idiomas</h2>
        <p class="languages">{idiomas or '—'}</p>
      </section>
      {projects_section}
    </main>
  </div>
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
    HTML(string=html_content).write_pdf(output_path)

    return output_path, filename
