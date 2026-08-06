import { useState } from "react";
import { deleteGeneration, viewPdf, type GenerationSummary } from "../api/client";

interface Props {
  item: GenerationSummary;
  onDeleted: () => void;
}

export default function GenerationCard({ item, onDeleted }: Props) {
  const [viewing, setViewing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDelete = async () => {
    if (!confirm(`¿Eliminar "${item.job_title}" del historial?`)) return;
    await deleteGeneration(item.id);
    onDeleted();
  };

  const handleView = async () => {
    setError(null);
    setViewing(true);
    try {
      await viewPdf(item.id, item.pdf_filename, item.pdf_path);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo abrir el PDF");
    } finally {
      setViewing(false);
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
        <button className="secondary" onClick={handleView} disabled={viewing}>
          {viewing ? "Abriendo..." : "Visualizar"}
        </button>
        <button className="danger" onClick={handleDelete}>
          Eliminar
        </button>
      </div>
    </div>
  );
}
