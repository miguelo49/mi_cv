import { useEffect, useRef, useState } from "react";
import { getProfile, uploadCV, type Profile } from "../api/client";

interface Props {
  onUploaded: () => void;
  embedded?: boolean;
}

export default function UploadCV({ onUploaded, embedded = false }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadProfile = async () => {
    const data = await getProfile();
    setProfile(data);
  };

  useEffect(() => {
    loadProfile().catch(console.error);
  }, []);

  const handleFile = async (file: File) => {
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      await uploadCV(file);
      setMessage(`CV base "${file.name}" subido correctamente.`);
      await loadProfile();
      onUploaded();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al subir CV");
    } finally {
      setLoading(false);
    }
  };

  const content = (
    <>
      <h3 className="section-title">CV base de referencia</h3>
      <p className="muted">
        Sube tu CV en PDF. Este archivo no se modifica: la app lo usa como referencia de tu
        experiencia, estudios y logros al crear cada CV adaptado a una propuesta de trabajo.
      </p>
      {profile?.cv_filename && (
        <p>
          Archivo actual: <strong>{profile.cv_filename}</strong>
          {profile.cv_uploaded_at && (
            <span className="muted"> — {new Date(profile.cv_uploaded_at).toLocaleString("es")}</span>
          )}
        </p>
      )}
      {error && <div className="error">{error}</div>}
      {message && <div className="success">{message}</div>}
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,application/pdf"
        hidden
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) handleFile(file);
          e.target.value = "";
        }}
      />
      <button className="primary" onClick={() => inputRef.current?.click()} disabled={loading}>
        {loading ? "Subiendo..." : profile?.cv_filename ? "Reemplazar CV base" : "Subir CV base"}
      </button>
    </>
  );

  if (embedded) {
    return <div className="upload-section">{content}</div>;
  }

  return <div className="card">{content}</div>;
}
