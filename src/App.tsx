import { useCallback, useEffect, useState } from "react";
import { getProfile, waitForBackend, type Profile } from "./api/client";
import HomePage from "./pages/Home";
import HistoryPage from "./pages/History";
import PersonalDataPage from "./pages/PersonalData";
import LinksPage from "./pages/Links";

type Tab = "generate" | "personal" | "links" | "history";

const MISSING_LABELS: Record<string, string> = {
  cv: "CV base",
  api_key: "API key",
};

function formatMissing(missing: string[]): string {
  return missing.map((item) => MISSING_LABELS[item] ?? item).join(", ");
}

export default function App() {
  const [tab, setTab] = useState<Tab>("generate");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshProfile = useCallback(async () => {
    try {
      const data = await getProfile();
      setProfile(data);
    } catch {
      // ignore until backend ready
    }
  }, []);

  useEffect(() => {
    waitForBackend()
      .then(async () => {
        setReady(true);
        await refreshProfile();
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Error de inicio"));
  }, [refreshProfile]);

  if (error) {
    return (
      <div className="loading-screen">
        <div className="error">{error}</div>
        <p className="muted">Verifica que Python y el entorno virtual estén instalados.</p>
      </div>
    );
  }

  if (!ready) {
    return (
      <div className="loading-screen">
        <img src="/logo.png" alt="Mi CV" className="app-logo app-logo-lg" width={80} height={80} />
        <h2>Mi CV</h2>
        <p className="muted">Iniciando backend...</p>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-brand">
          <img src="/logo.png" alt="Mi CV" className="app-logo" width={40} height={40} />
          <h1>Mi CV</h1>
        </div>
        {profile && (
          <span className={`status-badge ${profile.is_ready ? "ok" : "warn"}`}>
            {profile.is_ready ? "Listo para generar" : `Falta: ${formatMissing(profile.missing)}`}
          </span>
        )}
      </header>

      <nav className="tabs">
        <button className={tab === "generate" ? "active" : ""} onClick={() => setTab("generate")}>
          Generar CV
        </button>
        <button className={tab === "personal" ? "active" : ""} onClick={() => setTab("personal")}>
          Datos personales
        </button>
        <button className={tab === "links" ? "active" : ""} onClick={() => setTab("links")}>
          Enlaces
        </button>
        <button className={tab === "history" ? "active" : ""} onClick={() => setTab("history")}>
          Historial
        </button>
      </nav>

      {tab === "generate" && (
        <main className="app-content">
          <HomePage isReady={profile?.is_ready ?? false} />
        </main>
      )}
      {tab === "personal" && (
        <main className="app-content">
          <PersonalDataPage onProfileChange={refreshProfile} />
        </main>
      )}
      {tab === "links" && (
        <main className="app-content">
          <LinksPage onProfileChange={refreshProfile} />
        </main>
      )}
      {tab === "history" && (
        <main className="app-content">
          <HistoryPage />
        </main>
      )}
    </div>
  );
}
