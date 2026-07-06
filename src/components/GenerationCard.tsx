import { useState } from "react";
import { deleteGeneration, downloadPdf, type GenerationSummary } from "../api/client";

interface Props {
  item: GenerationSummary;
  onDeleted: () => void;
}

export default function GenerationCard({ item, onDeleted }: Props) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDelete = async () => {
    if (!confirm(`¿Eliminar "${item.job_title}" del historial?`)) return;
    await deleteGeneration(item.id);
    onDeleted();
  };

  const handleDownload = async () => {
    setError(null);
    setDownloading(true);
    try {
      await downloadPdf(item.id, item.pdf_filename);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo descargar el PDF");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="history-item">
      <div>
        <strong>{item.job_title}</strong>
        <div className="muted">
          {new Date(item.created_at).toLocaleString("es")} — {item.pdf_filename}
        </div>
        {error && <div className="error" style={{ marginTop: 6 }}>{error}</div>}
      </div>
      <div style={{ display: "flex", gap: 8 }}>
        <button className="secondary" onClick={handleDownload} disabled={downloading}>
          {downloading ? "Descargando..." : "Descargar"}
        </button>
        <button className="danger" onClick={handleDelete}>
          Eliminar
        </button>
      </div>
    </div>
  );
}
