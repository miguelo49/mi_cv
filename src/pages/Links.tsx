import { useEffect, useState } from "react";
import { getProfile, updateProfile, type Profile } from "../api/client";

export default function LinksPage({ onProfileChange }: { onProfileChange: () => void }) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [githubUrl, setGithubUrl] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const data = await getProfile();
    setProfile(data);
    setGithubUrl(data.github_url ?? "");
    setLinkedinUrl(data.linkedin_url ?? "");
  };

  useEffect(() => {
    load().catch(console.error);
  }, []);

  const handleSave = async () => {
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await updateProfile({
        github_url: githubUrl,
        linkedin_url: linkedinUrl,
        api_key: apiKey || undefined,
      });
      setProfile(updated);
      setApiKey("");
      setMessage("Enlaces guardados.");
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
        <h2>Enlaces</h2>
        <p className="muted">LinkedIn, GitHub (opcional) y la clave de Gemini para generar CVs.</p>

        <label htmlFor="github">URL de GitHub (opcional)</label>
        <input
          id="github"
          type="url"
          placeholder="https://github.com/tu-usuario"
          value={githubUrl}
          onChange={(e) => setGithubUrl(e.target.value)}
        />

        <label htmlFor="linkedin">URL de LinkedIn</label>
        <input
          id="linkedin"
          type="url"
          placeholder="https://linkedin.com/in/tu-perfil"
          value={linkedinUrl}
          onChange={(e) => setLinkedinUrl(e.target.value)}
        />

        <div className="help-box">
          <h3>¿Dónde consigo mi API key de Gemini?</h3>
          <ol>
            <li>
              Entra a{" "}
              <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer">
                Google AI Studio
              </a>
            </li>
            <li>Inicia sesión con tu cuenta de Google.</li>
            <li>Haz clic en <strong>Crear clave de API</strong> y elige un proyecto.</li>
            <li>Copia la clave (empieza con <code>AIza...</code>) y pégala abajo.</li>
          </ol>
          <p className="muted" style={{ margin: 0 }}>
            La clave es gratuita con límites generosos. Google puede pedir activar facturación
            en el proyecto (sin cobrar mientras estés en el tier free). No compartas la clave.
          </p>
        </div>

        <div className="label-row">
          <label htmlFor="api-key">API key de Gemini</label>
          <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer">
            Obtener clave →
          </a>
        </div>
        <input
          id="api-key"
          type="password"
          placeholder={profile?.has_api_key ? `Configurada (${profile.api_key_hint})` : "AIza..."}
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
        />

        {error && <div className="error">{error}</div>}
        {message && <div className="success">{message}</div>}

        <button className="primary" onClick={handleSave} disabled={loading}>
          {loading ? "Guardando..." : "Guardar enlaces"}
        </button>
      </div>
    </div>
  );
}
