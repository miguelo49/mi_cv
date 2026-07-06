import { useRef, useState } from "react";
import { downloadPdf, generateCV, type GenerateResponse } from "../api/client";

const STEPS = [
  "Extrayendo datos",
  "Preparando contexto",
  "Adaptando con IA",
  "Generando PDF",
];

interface Props {
  isReady: boolean;
}

export default function GenerateForm({ isReady }: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [jobTitle, setJobTitle] = useState("");
  const [jobText, setJobText] = useState("");
  const [jobFile, setJobFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [showFeedback, setShowFeedback] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [downloading, setDownloading] = useState(false);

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
      });
      setResult(response);
      setShowFeedback(false);
      setFeedback("");
      setStep(STEPS.length - 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al generar CV");
    } finally {
      window.clearInterval(interval);
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    setResult(null);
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

  const handleDownload = async () => {
    if (!result) return;
    setError(null);
    setDownloading(true);
    try {
      await downloadPdf(result.id, result.pdf_filename);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo descargar el PDF");
    } finally {
      setDownloading(false);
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
          <div className="success">PDF generado: {result.pdf_filename}</div>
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
              onClick={handleDownload}
              disabled={loading || downloading}
            >
              {downloading ? "Descargando..." : "Descargar PDF"}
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
