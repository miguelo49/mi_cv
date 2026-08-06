import { useCallback, useEffect, useState } from "react";
import {
  activateProfile,
  createProfile,
  deleteProfile,
  getProfile,
  listProfiles,
  renameProfile,
  waitForBackend,
  type Profile,
  type ProfileSummary,
} from "./api/client";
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
  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [profileBusy, setProfileBusy] = useState(false);

  const refreshAll = useCallback(async () => {
    const [data, list] = await Promise.all([getProfile(), listProfiles()]);
    setProfile(data);
    setProfiles(list);
  }, []);

  useEffect(() => {
    waitForBackend()
      .then(async () => {
        setReady(true);
        await refreshAll();
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Error de inicio"));
  }, [refreshAll]);

  const handleSwitch = async (id: number) => {
    if (!profile || id === profile.id || profileBusy) return;
    setProfileBusy(true);
    setError(null);
    try {
      await activateProfile(id);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cambiar de perfil");
    } finally {
      setProfileBusy(false);
    }
  };

  const handleCreate = async () => {
    const name = window.prompt("Nombre del nuevo perfil:");
    if (!name?.trim()) return;
    setProfileBusy(true);
    try {
      await createProfile(name.trim(), true);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear el perfil");
    } finally {
      setProfileBusy(false);
    }
  };

  const handleRename = async () => {
    if (!profile) return;
    const name = window.prompt("Nuevo nombre del perfil:", profile.display_name);
    if (!name?.trim()) return;
    setProfileBusy(true);
    try {
      await renameProfile(profile.id, name.trim());
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo renombrar el perfil");
    } finally {
      setProfileBusy(false);
    }
  };

  const handleDelete = async () => {
    if (!profile) return;
    if (profiles.length <= 1) {
      window.alert("No puedes eliminar el único perfil.");
      return;
    }
    const ok = window.confirm(
      `¿Eliminar el perfil "${profile.display_name}"? Se borrarán su CV base e historial.`
    );
    if (!ok) return;
    setProfileBusy(true);
    try {
      await deleteProfile(profile.id);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo eliminar el perfil");
    } finally {
      setProfileBusy(false);
    }
  };

  if (error && !ready) {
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

  const profileId = profile?.id ?? 0;

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-brand">
          <img src="/logo.png" alt="Mi CV" className="app-logo" width={40} height={40} />
          <h1>Mi CV</h1>
        </div>

        <div className="header-actions">
          <div className="profile-switcher">
            <label htmlFor="profile-select" className="profile-switcher-label">
              Perfil
            </label>
            <select
              id="profile-select"
              value={profile?.id ?? ""}
              disabled={profileBusy || profiles.length === 0}
              onChange={(e) => handleSwitch(Number(e.target.value))}
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.display_name}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="header-btn"
              onClick={handleCreate}
              disabled={profileBusy}
              title="Nuevo perfil"
            >
              +
            </button>
            <button
              type="button"
              className="header-btn"
              onClick={handleRename}
              disabled={profileBusy || !profile}
              title="Renombrar"
            >
              ✎
            </button>
            <button
              type="button"
              className="header-btn danger-btn"
              onClick={handleDelete}
              disabled={profileBusy || profiles.length <= 1}
              title="Eliminar perfil"
            >
              ×
            </button>
          </div>
          {profile && (
            <span className={`status-badge ${profile.is_ready ? "ok" : "warn"}`}>
              {profile.is_ready ? "Listo para generar" : `Falta: ${formatMissing(profile.missing)}`}
            </span>
          )}
        </div>
      </header>

      {error && ready && (
        <div className="error" style={{ marginBottom: 8 }}>
          {error}
          <button
            type="button"
            className="secondary"
            style={{ marginLeft: 8, padding: "2px 8px" }}
            onClick={() => setError(null)}
          >
            Cerrar
          </button>
        </div>
      )}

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
          <HomePage key={profileId} isReady={profile?.is_ready ?? false} />
        </main>
      )}
      {tab === "personal" && (
        <main className="app-content">
          <PersonalDataPage key={profileId} onProfileChange={refreshAll} />
        </main>
      )}
      {tab === "links" && (
        <main className="app-content">
          <LinksPage key={profileId} onProfileChange={refreshAll} />
        </main>
      )}
      {tab === "history" && (
        <main className="app-content">
          <HistoryPage key={profileId} />
        </main>
      )}
    </div>
  );
}
