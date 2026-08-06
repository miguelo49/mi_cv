import { invoke, isTauri } from "@tauri-apps/api/core";
import { save } from "@tauri-apps/plugin-dialog";
import { writeFile } from "@tauri-apps/plugin-fs";
import { openPath } from "@tauri-apps/plugin-opener";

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

export type PdfFormat = "navy" | "classic" | "minimal" | "emerald";
export type CvLanguage = "auto" | "es" | "en";
export type CreativityLevel = "low" | "medium" | "high";

export interface ProfileSummary {
  id: number;
  display_name: string;
  is_active: boolean;
  is_ready: boolean;
}

export interface Profile {
  id: number;
  display_name: string;
  is_active: boolean;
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
  pdf_path: string;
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
  pdf_path: string;
  created_at: string;
}

async function readError(res: Response, fallback: string): Promise<string> {
  const err = await res.json().catch(() => ({ detail: res.statusText }));
  return typeof err.detail === "string" ? err.detail : fallback;
}

export async function listProfiles(): Promise<ProfileSummary[]> {
  const res = await apiFetch("/api/profiles");
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function createProfile(displayName: string, activate = true): Promise<ProfileSummary> {
  const res = await apiFetch("/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ display_name: displayName, activate }),
  });
  if (!res.ok) throw new Error(await readError(res, "Error al crear perfil"));
  return res.json();
}

export async function activateProfile(id: number): Promise<ProfileSummary> {
  const res = await apiFetch(`/api/profiles/${id}/activate`, { method: "POST" });
  if (!res.ok) throw new Error(await readError(res, "Error al cambiar de perfil"));
  return res.json();
}

export async function renameProfile(id: number, displayName: string): Promise<ProfileSummary> {
  const res = await apiFetch(`/api/profiles/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ display_name: displayName }),
  });
  if (!res.ok) throw new Error(await readError(res, "Error al renombrar perfil"));
  return res.json();
}

export async function deleteProfile(id: number): Promise<void> {
  const res = await apiFetch(`/api/profiles/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(await readError(res, "Error al eliminar perfil"));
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
  if (!res.ok) throw new Error(await readError(res, "Error al guardar perfil"));
  return res.json();
}

export async function uploadCV(file: File): Promise<void> {
  const form = new FormData();
  form.append("file", file);
  const res = await apiFetch("/api/profile/cv", { method: "POST", body: form });
  if (!res.ok) throw new Error(await readError(res, "Error al subir CV"));
}

export async function generateCV(params: {
  jobTitle?: string;
  jobText?: string;
  jobFile?: File | null;
  feedback?: string;
  previousGenerationId?: number;
  pdfFormat?: PdfFormat;
  language?: CvLanguage;
  creativity?: CreativityLevel;
}): Promise<GenerateResponse> {
  const form = new FormData();
  if (params.jobTitle) form.append("job_title", params.jobTitle);
  if (params.jobText) form.append("job_text", params.jobText);
  if (params.jobFile) form.append("job_file", params.jobFile);
  if (params.feedback) form.append("feedback", params.feedback);
  if (params.previousGenerationId != null) {
    form.append("previous_generation_id", String(params.previousGenerationId));
  }
  if (params.pdfFormat) form.append("pdf_format", params.pdfFormat);
  if (params.language) form.append("language", params.language);
  if (params.creativity) form.append("creativity", params.creativity);

  const res = await apiFetch("/api/generate", { method: "POST", body: form });
  if (!res.ok) throw new Error(await readError(res, "Error al generar CV"));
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

async function fetchPdfBytes(id: number): Promise<Uint8Array<ArrayBuffer>> {
  const res = await apiFetch(`/api/history/${id}/pdf`);
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(detail || "No se pudo obtener el PDF");
  }
  return new Uint8Array(await res.arrayBuffer());
}

function downloadPdfWeb(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function openPdfWeb(blob: Blob): void {
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank", "noopener,noreferrer");
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

/** Ask where to save the PDF and write it. Returns the path, or null if cancelled. */
export async function savePdfAs(id: number, filename: string): Promise<string | null> {
  const bytes = await fetchPdfBytes(id);

  if (isTauri()) {
    const path = await save({
      defaultPath: filename,
      filters: [{ name: "PDF", extensions: ["pdf"] }],
    });
    if (!path) return null;
    await writeFile(path, bytes);
    return path;
  }

  downloadPdfWeb(new Blob([bytes], { type: "application/pdf" }), filename);
  return null;
}

async function resolveGeneratedPdfPath(id: number, knownPath?: string | null): Promise<string> {
  if (knownPath) return knownPath;
  const res = await apiFetch(`/api/history/${id}`);
  if (!res.ok) throw new Error(await res.text());
  const data = (await res.json()) as { pdf_path?: string };
  if (!data.pdf_path) throw new Error("No se encontró la ruta del PDF generado.");
  return data.pdf_path;
}

/** Open the already-generated PDF in the system viewer (no save dialog). */
export async function viewPdf(
  id: number,
  _filename?: string,
  knownPath?: string | null,
): Promise<string | null> {
  if (isTauri()) {
    const path = await resolveGeneratedPdfPath(id, knownPath);
    await openPath(path);
    return path;
  }

  const bytes = await fetchPdfBytes(id);
  openPdfWeb(new Blob([bytes], { type: "application/pdf" }));
  return null;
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
