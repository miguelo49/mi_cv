import { useEffect, useState } from "react";
import { getProfile, updateProfile } from "../api/client";
import UploadCV from "../components/UploadCV";

export default function PersonalDataPage({ onProfileChange }: { onProfileChange: () => void }) {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [location, setLocation] = useState("");
  const [personalNotes, setPersonalNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const data = await getProfile();
    setFullName(data.full_name ?? "");
    setEmail(data.email ?? "");
    setPhone(data.phone ?? "");
    setLocation(data.location ?? "");
    setPersonalNotes(data.personal_notes ?? "");
  };

  useEffect(() => {
    load().catch(console.error);
  }, []);

  const handleSave = async () => {
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      await updateProfile({
        full_name: fullName,
        email,
        phone,
        location,
        personal_notes: personalNotes,
      });
      setMessage("Datos personales guardados.");
      onProfileChange();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al guardar");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="single-card-page">
      <div className="card">
        <h2>Datos personales</h2>
        <p className="muted">
          Tu CV base y datos de contacto. La IA los usará como referencia al generar CVs adaptados
          para cada propuesta.
        </p>

        <UploadCV
          embedded
          onUploaded={() => {
            load();
            onProfileChange();
          }}
        />

        <h3 className="section-title">Contacto y contexto</h3>

        <label htmlFor="full-name">Nombre completo</label>
        <input
          id="full-name"
          type="text"
          placeholder="Ej: Miguel Ángel Pérez"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
        />

        <div className="field-row">
          <div>
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="text"
              placeholder="tu@email.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="phone">Teléfono</label>
            <input
              id="phone"
              type="text"
              placeholder="+56 9 1234 5678"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
            />
          </div>
        </div>

        <label htmlFor="location">Ubicación</label>
        <input
          id="location"
          type="text"
          placeholder="Ej: Santiago, Chile"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
        />

        <label htmlFor="personal-notes">Notas personales (opcional)</label>
        <textarea
          id="personal-notes"
          placeholder="Certificaciones, disponibilidad, logros clave, intereses profesionales..."
          value={personalNotes}
          onChange={(e) => setPersonalNotes(e.target.value)}
        />

        {error && <div className="error">{error}</div>}
        {message && <div className="success">{message}</div>}

        <button className="primary" onClick={handleSave} disabled={loading}>
          {loading ? "Guardando..." : "Guardar datos personales"}
        </button>
      </div>
    </div>
  );
}
