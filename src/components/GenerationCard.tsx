import { deleteGeneration, downloadPdf, type GenerationSummary } from "../api/client";

interface Props {
  item: GenerationSummary;
  onDeleted: () => void;
}

export default function GenerationCard({ item, onDeleted }: Props) {
  const handleDelete = async () => {
    if (!confirm(`¿Eliminar "${item.job_title}" del historial?`)) return;
    await deleteGeneration(item.id);
    onDeleted();
  };

  return (
    <div className="history-item">
      <div>
        <strong>{item.job_title}</strong>
        <div className="muted">
          {new Date(item.created_at).toLocaleString("es")} — {item.pdf_filename}
        </div>
      </div>
      <div style={{ display: "flex", gap: 8 }}>
        <button className="secondary" onClick={() => downloadPdf(item.id, item.pdf_filename)}>
          Descargar
        </button>
        <button className="danger" onClick={handleDelete}>
          Eliminar
        </button>
      </div>
    </div>
  );
}
