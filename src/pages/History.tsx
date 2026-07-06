import { useEffect, useState } from "react";
import { revealItemInDir } from "@tauri-apps/plugin-opener";
import GenerationCard from "../components/GenerationCard";
import { getGeneratedDir, listHistory, type GenerationSummary } from "../api/client";

export default function HistoryPage() {
  const [items, setItems] = useState<GenerationSummary[]>([]);
  const [generatedDir, setGeneratedDir] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [history, dir] = await Promise.all([listHistory(), getGeneratedDir()]);
      setItems(history);
      setGeneratedDir(dir);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al cargar historial");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openFolder = async () => {
    if (!generatedDir) return;
    try {
      await revealItemInDir(generatedDir);
    } catch {
      setError("No se pudo abrir la carpeta de PDFs.");
    }
  };

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Historial</h2>
        <button className="secondary" onClick={openFolder} disabled={!generatedDir}>
          Abrir carpeta de PDFs
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {items.length === 0 ? (
        <p className="muted">Aún no has generado ningún CV.</p>
      ) : (
        items.map((item) => (
          <GenerationCard key={item.id} item={item} onDeleted={load} />
        ))
      )}
    </div>
  );
}
