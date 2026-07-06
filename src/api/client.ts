import { invoke, isTauri } from "@tauri-apps/api/core";
import { save } from "@tauri-apps/plugin-dialog";
import { writeFile } from "@tauri-apps/plugin-fs";

let cachedBaseUrl: string | null = null;

export async function getApiBaseUrl(): Promise<string> {
  if (cachedBaseUrl) return cachedBaseUrl;
  try {
    cachedBaseUrl = await invoke<string>("get_api_url");
  } catch {
    cachedBaseUrl = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
  }
  return cachedBaseUrl!;
}

export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  const base = await getApiBaseUrl();
  return fetch(`${base}${path}`, init);
}

export interface Profile {
  github_url: string | null;
  linkedin_url: string | null;
  has_api_key: boolean;
  api_key_hint: string | null;
  full_name: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  personal_notes: string | null;
  cv_filename: string | null;
  cv_uploaded_at: string | null;
  is_ready: boolean;
  missing: string[];
}

export interface ProfileUpdate {
  github_url?: string | null;
  linkedin_url?: string | null;
  api_key?: string | null;
  full_name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  personal_notes?: string | null;
}

export interface GenerationSummary {
  id: number;
  job_title: string;
  pdf_filename: string;
  created_at: string;
}

export interface AdaptedCVContent {
  nombre: string;
  titulo_profesional: string;
  resumen: string;
  experiencia: Array<{
    empresa: string;
    puesto: string;
    periodo: string;
    logros: string[];
  }>;
  habilidades: string[];
  educacion: Array<{
    titulo: string;
    institucion: string;
    periodo: string;
  }>;
  proyectos_destacados: Array<{
    nombre: string;
    descripcion: string;
    tecnologias: string[];
  }>;
  idiomas: string[];
}

export interface GenerateResponse {
  id: number;
  job_title: string;
  adapted_content: AdaptedCVContent;
  pdf_filename: string;
  created_at: string;
}

export async function getProfile(): Promise<Profile> {
  const res = await apiFetch("/api/profile");
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function updateProfile(data: ProfileUpdate): Promise<Profile> {
  const res = await apiFetch("/api/profile", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Error al guardar perfil");
  }
  return res.json();
}

export async function uploadCV(file: File): Promise<void> {
  const form = new FormData();
  form.append("file", file);
  const res = await apiFetch("/api/profile/cv", { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Error al subir CV");
  }
}

export async function generateCV(params: {
  jobTitle?: string;
  jobText?: string;
  jobFile?: File | null;
  feedback?: string;
  previousGenerationId?: number;
}): Promise<GenerateResponse> {
  const form = new FormData();
  if (params.jobTitle) form.append("job_title", params.jobTitle);
  if (params.jobText) form.append("job_text", params.jobText);
  if (params.jobFile) form.append("job_file", params.jobFile);
  if (params.feedback) form.append("feedback", params.feedback);
  if (params.previousGenerationId != null) {
    form.append("previous_generation_id", String(params.previousGenerationId));
  }

  const res = await apiFetch("/api/generate", { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Error al generar CV");
  }
  return res.json();
}

export async function listHistory(): Promise<GenerationSummary[]> {
  const res = await apiFetch("/api/history");
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function deleteGeneration(id: number): Promise<void> {
  const res = await apiFetch(`/api/history/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(await res.text());
}

export async function getGeneratedDir(): Promise<string> {
  const res = await apiFetch("/api/history/data/generated-dir");
  if (!res.ok) throw new Error(await res.text());
  const data = await res.json();
  return data.path;
}

async function downloadPdfWeb(blob: Blob, filename: string): Promise<void> {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadPdf(id: number, filename: string): Promise<void> {
  const res = await apiFetch(`/api/history/${id}/pdf`);
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(detail || "No se pudo descargar el PDF");
  }

  const bytes = new Uint8Array(await res.arrayBuffer());

  if (isTauri()) {
    const path = await save({
      defaultPath: filename,
      filters: [{ name: "PDF", extensions: ["pdf"] }],
    });
    if (!path) return;
    await writeFile(path, bytes);
    return;
  }

  await downloadPdfWeb(new Blob([bytes], { type: "application/pdf" }), filename);
}

export async function waitForBackend(timeoutMs = 30000): Promise<void> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      await getApiBaseUrl();
      const res = await apiFetch("/api/health");
      if (res.ok) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error("El backend no está disponible.");
}
