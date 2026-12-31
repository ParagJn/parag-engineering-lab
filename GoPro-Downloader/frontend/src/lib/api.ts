import type { Info, Mode, Policy, ScanResult, TransferProgress, Video } from "./types";

/** Per-launch token the Python server embeds in the page; every /api call must send it. */
const APP_TOKEN = document.querySelector('meta[name="app-token"]')?.getAttribute("content") ?? "";

export class ApiError extends Error {
  constructor(message: string, public status = 0, public code?: string) {
    super(message);
    this.name = "ApiError";
  }
}

export const errorMessage = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong.");

async function api<T>(path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { "X-App-Token": APP_TOKEN };
  const init: RequestInit = { cache: "no-store", headers };
  if (body !== undefined) {
    init.method = "POST";
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("Can't reach the app. Is it still running in the terminal?");
  }
  const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) {
    throw new ApiError(String(data.error ?? `Request failed (${res.status})`), res.status, data.code as string | undefined);
  }
  return data as T;
}

export const getInfo = () => api<Info>("/api/info");
export const getProgress = () => api<TransferProgress>("/api/progress");
export const testToken = (token: string) => api<{ valid: boolean; items: number }>("/api/token/test", { token });
export const searchVideos = (token: string, date: string) => api<{ items: Video[] }>("/api/search", { token, date });
export const cancelTransfer = () => api<{ ok: boolean }>("/api/cancel", {});

export interface StartRequest {
  token: string;
  date: string;
  dest: string;
  mode: Mode;
  items: Video[];
  workers: number;
}
export const startTransfer = (r: StartRequest) => api<{ ok: boolean }>("/api/download", r);
export const rerunTransfer = (token: string) => api<{ ok: boolean }>("/api/download", { token, rerun: true });

/** Opens the macOS Finder chooser on this computer; resolves with the chosen absolute paths ([] if cancelled). */
export const pickLocal = (kind: "files" | "folders") => api<{ paths: string[] }>("/api/local/pick", { kind });
export const scanLocal = (paths: string[], includeHidden: boolean) => api<ScanResult>("/api/local/scan", { paths, includeHidden });

export interface UploadRequest {
  paths: string[];
  dest: string;
  policy: Policy;
  workers: number;
  includeHidden: boolean;
}
export const startUpload = (r: UploadRequest) => api<{ ok: boolean; count: number; bytes: number }>("/api/upload", r);
export const rerunUpload = () => api<{ ok: boolean }>("/api/upload", { rerun: true });

export const driveAuthUrl = () => api<{ url: string }>("/api/gdrive/auth");
export const saveDriveClient = (json: unknown) => api<{ ok: boolean; gdrive: Info["gdrive"] }>("/api/gdrive/client", json);
export const disconnectDrive = () => api<{ ok: boolean; gdrive: Info["gdrive"] }>("/api/gdrive/disconnect", {});
