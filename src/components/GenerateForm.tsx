import { useRef, useState, type CSSProperties } from "react";
import {
  generateCV,
  savePdfAs,
  viewPdf,
  type CreativityLevel,
  type CvLanguage,
  type GenerateResponse,
  type PdfFormat,
} from "../api/client";

const STEPS = [
  "Extrayendo datos",
  "Preparando contexto",
  "Adaptando con IA",
  "Generando PDF",
];

const PDF_FORMATS: Array<{
  id: PdfFormat;
  label: string;
  layout: "sidebar" | "header";
  sidebar: string;
  accent: string;
  content: string;
}> = [
  {
    id: "navy",
    label: "Marino",
    layout: "sidebar",
    sidebar: "#1e3a5f",
    accent: "#3b82f6",
    content: "#ffffff",
  },
  {
    id: "classic",
    label: "Clásico",
    layout: "header",
    sidebar: "#0f172a",
    accent: "#334155",
    content: "#ffffff",
  },
  {
    id: "minimal",
    label: "Minimal",
    layout: "header",
    sidebar: "#111827",
    accent: "#111827",
    content: "#f9fafb",
  },
  {
    id: "emerald",
    label: "Esmeralda",
    layout: "sidebar",
    sidebar: "#064e3b",
    accent: "#10b981",
    content: "#ffffff",
  },
];

const LANGUAGE_OPTIONS: Array<{ id: CvLanguage; label: string; hint: string }> = [
  { id: "auto", label: "Auto", hint: "Según la oferta" },
  { id: "es", label: "Español", hint: "Forzar ES" },
  { id: "en", label: "English", hint: "Forzar EN" },
];

const CREATIVITY_OPTIONS: Array<{
  id: CreativityLevel;
  label: string;
  hint: string;
}> = [
  { id: "low", label: "Baja", hint: "Cercano al CV base" },
  { id: "medium", label: "Media", hint: "Adaptado a la oferta" },
  { id: "high", label: "Alta", hint: "Máxima personalización" },
];

interface Props {
  isReady: boolean;
}

export default function GenerateForm({ isReady }: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [jobTitle, setJobTitle] = useState("");
  const [jobText, setJobText] = useState("");
  const [jobFile, setJobFile] = useState<File | null>(null);
  const [pdfFormat, setPdfFormat] = useState<PdfFormat>("navy");
  const [language, setLanguage] = useState<CvLanguage>("auto");
  const [creativity, setCreativity] = useState<CreativityLevel>("medium");
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [savedPath, setSavedPath] = useState<string | null>(null);
  const [showFeedback, setShowFeedback] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [viewing, setViewing] = useState(false);

  const runGeneration = async (params: {
    feedback?: string;
    previousGenerationId?: number;
  }) => {
    setError(null);
    setLoading(true);
    setStep(0);

    const interval = window.setInterval(() => {
      setStep((s) => Math.min(s + 1, STEPS.length - 1));
    }, 1200);

    try {
      const response = await generateCV({
        jobTitle: jobTitle || undefined,
        jobText: jobText || undefined,
        jobFile,
        feedback: params.feedback,
        previousGenerationId: params.previousGenerationId,
        pdfFormat,
        language,
        creativity,
      });
      setResult(response);
      setShowFeedback(false);
      setFeedback("");
      setStep(STEPS.length - 1);
      setSavedPath(null);

      // Desktop: ask where to save right after generation
      try {
        const path = await savePdfAs(response.id, response.pdf_filename);
        setSavedPath(path);
        if (!path) {
          setError("No se eligió carpeta para guardar. Puedes visualizar y guardar después.");
        }
      } catch (saveErr) {
        setError(
          saveErr instanceof Error
            ? saveErr.message
            : "El PDF se generó, pero no se pudo guardar."
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al generar CV");
    } finally {
      window.clearInterval(interval);
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    setResult(null);
    setSavedPath(null);
    await runGeneration({});
  };

  const handleRegenerate = async () => {
    if (!result || !feedback.trim()) {
      setError("Escribe qué quieres mejorar antes de regenerar.");
      return;
    }
    await runGeneration({
      feedback: feedback.trim(),
      previousGenerationId: result.id,
    });
  };

  const handleView = async () => {
    if (!result) return;
    setError(null);
    setViewing(true);
    try {
      await viewPdf(result.id, result.pdf_filename, result.pdf_path);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo abrir el PDF");
    } finally {
      setViewing(false);
    }
  };

  return (
    <div className="card">
      <h2>Generar CV para propuesta</h2>
      <p className="muted">
        Pega la descripción de la oferta o sube un archivo (PDF, DOCX, TXT).
      </p>

      <label htmlFor="job-title">Título de la propuesta (opcional)</label>
      <input
        id="job-title"
        type="text"
        placeholder="Ej: Backend Developer — Acme"
        value={jobTitle}
        onChange={(e) => setJobTitle(e.target.value)}
        disabled={loading || showFeedback}
      />

      <label htmlFor="job-text">Descripción de la oferta</label>
      <textarea
        id="job-text"
        placeholder="Pega aquí la descripción de la oferta de trabajo..."
        value={jobText}
        onChange={(e) => setJobText(e.target.value)}
        disabled={loading || showFeedback}
      />

      <label>Archivo de la oferta (opcional)</label>
      <input
        ref={fileRef}
        type="file"
        accept=".pdf,.docx,.txt,.md"
        onChange={(e) => setJobFile(e.target.files?.[0] ?? null)}
        disabled={loading || showFeedback}
      />
      {jobFile && <p className="muted">Archivo seleccionado: {jobFile.name}</p>}

      <div className="gen-options-row">
        <fieldset className="format-picker gen-option-group" disabled={loading || showFeedback}>
          <legend>Idioma del documento</legend>
          <div className="chip-options">
            {LANGUAGE_OPTIONS.map((opt) => (
              <label
                key={opt.id}
                className={`chip-option ${language === opt.id ? "selected" : ""}`}
                title={opt.hint}
              >
                <input
                  type="radio"
                  name="cv-language"
                  value={opt.id}
                  checked={language === opt.id}
                  onChange={() => setLanguage(opt.id)}
                />
                <span className="chip-label">{opt.label}</span>
                <span className="chip-hint">{opt.hint}</span>
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset className="format-picker gen-option-group" disabled={loading || showFeedback}>
          <legend>Creatividad / adaptación</legend>
          <div className="chip-options">
            {CREATIVITY_OPTIONS.map((opt) => (
              <label
                key={opt.id}
                className={`chip-option ${creativity === opt.id ? "selected" : ""}`}
                title={opt.hint}
              >
                <input
                  type="radio"
                  name="cv-creativity"
                  value={opt.id}
                  checked={creativity === opt.id}
                  onChange={() => setCreativity(opt.id)}
                />
                <span className="chip-label">{opt.label}</span>
                <span className="chip-hint">{opt.hint}</span>
              </label>
            ))}
          </div>
        </fieldset>
      </div>

      <fieldset className="format-picker" disabled={loading || showFeedback}>
        <legend>Formato del PDF</legend>
        <div className="format-options">
          {PDF_FORMATS.map((fmt) => (
            <label
              key={fmt.id}
              className={`format-option ${pdfFormat === fmt.id ? "selected" : ""}`}
            >
              <input
                type="radio"
                name="pdf-format"
                value={fmt.id}
                checked={pdfFormat === fmt.id}
                onChange={() => setPdfFormat(fmt.id)}
              />
              <span
                className={`format-swatch layout-${fmt.layout}`}
                style={
                  {
                    "--swatch-sidebar": fmt.sidebar,
                    "--swatch-accent": fmt.accent,
                    "--swatch-content": fmt.content,
                  } as CSSProperties
                }
                aria-hidden="true"
              >
                <span className="format-swatch-bar" />
                <span className="format-swatch-body">
                  <span className="format-swatch-line" />
                  <span className="format-swatch-line short" />
                  <span className="format-swatch-dot" />
                </span>
              </span>
              <span className="format-label">{fmt.label}</span>
            </label>
          ))}
        </div>
      </fieldset>

      {error && <div className="error">{error}</div>}

      {loading && (
        <ul className="progress-steps">
          {STEPS.map((label, i) => (
            <li key={label} className={i <= step ? "active" : ""}>
              {i <= step ? "●" : "○"} {label}
            </li>
          ))}
        </ul>
      )}

      {!result && (
        <button
          className="primary"
          onClick={handleGenerate}
          disabled={loading || !isReady || (!jobText.trim() && !jobFile)}
        >
          {loading ? "Generando..." : "Generar nuevo CV para propuesta de trabajo"}
        </button>
      )}

      {!isReady && !result && (
        <p className="muted" style={{ marginTop: 12 }}>
          Completa Datos personales y Enlaces antes de generar.
        </p>
      )}

      {result && (
        <div style={{ marginTop: 20 }}>
          <div className="success">
            PDF generado: {result.pdf_filename}
            {savedPath ? `\nGuardado en: ${savedPath}` : ""}
          </div>
          <div className="preview-box">
            <strong>{result.adapted_content.nombre}</strong>
            {"\n"}
            {result.adapted_content.titulo_profesional}
            {"\n\n"}
            {result.adapted_content.resumen}
          </div>

          {showFeedback && (
            <div className="feedback-box">
              <label htmlFor="feedback">¿Qué quieres mejorar?</label>
              <textarea
                id="feedback"
                placeholder="Ej: Menos énfasis en proyectos personales, resumen más corto, destacar experiencia en Python..."
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                disabled={loading}
              />
            </div>
          )}

          <div style={{ marginTop: 12, display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              className="secondary"
              onClick={handleView}
              disabled={loading || viewing}
            >
              {viewing ? "Abriendo..." : "Visualizar"}
            </button>
            {!showFeedback ? (
              <button
                className="primary"
                onClick={() => {
                  setError(null);
                  setShowFeedback(true);
                }}
                disabled={loading}
              >
                Regenerar con feedback
              </button>
            ) : (
              <>
                <button
                  className="primary"
                  onClick={handleRegenerate}
                  disabled={loading || !feedback.trim()}
                >
                  {loading ? "Regenerando..." : "Aplicar feedback y regenerar"}
                </button>
                <button
                  className="secondary"
                  onClick={() => {
                    setShowFeedback(false);
                    setFeedback("");
                    setError(null);
                  }}
                  disabled={loading}
                >
                  Cancelar
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
