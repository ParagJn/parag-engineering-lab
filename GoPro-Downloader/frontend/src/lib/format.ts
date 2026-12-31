import type { FileState, TransferProgress } from "./types";

export function fmtBytes(n: number): string {
  if (!n || n < 0 || !Number.isFinite(n)) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < units.length - 1) {
    n /= 1024;
    i++;
  }
  return `${n.toFixed(i ? 1 : 0)} ${units[i]}`;
}

export const fmtSpeed = (n: number): string => `${fmtBytes(n)}/s`;

/** "42s", "3m 05s", "1h 12m" - or "" when unknown. */
export function fmtEta(seconds: number | null): string {
  if (seconds === null || !Number.isFinite(seconds) || seconds < 0) return "";
  const s = Math.round(seconds);
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${Math.floor(s / 60)}m ${String(s % 60).padStart(2, "0")}s`;
  return `${Math.floor(s / 3600)}h ${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}m`;
}

export const plural = (n: number, one: string, many = `${one}s`): string => `${n} ${n === 1 ? one : many}`;

/** Yesterday as YYYY-MM-DD in the local timezone. */
export function yesterday(now = new Date()): string {
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
  const p = (x: number) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export interface Summary {
  count: number;
  total: number;
  got: number;
  pct: number;
  done: number;
  verified: number;
  failed: number;
  active: number;
  speed: number;
  eta: number | null;
}

/** Totals for a transfer. Uses the server's totals (they cover every file even when only some rows are sent). */
export function summaryFromProgress(p: TransferProgress): Summary {
  const t = p.totals;
  if (!t) return summarize(p.files);
  const remaining = Math.max(0, t.bytes - t.got);
  return {
    count: t.count, total: t.bytes, got: t.got, pct: t.bytes ? (t.got / t.bytes) * 100 : 0,
    done: t.done, verified: t.verified, failed: t.failed, active: t.active, speed: t.speed,
    eta: t.speed > 0 ? remaining / t.speed : null,
  };
}

export function summarize(files: FileState[]): Summary {
  let total = 0, got = 0, done = 0, verified = 0, failed = 0, active = 0, speed = 0;
  for (const f of files) {
    total += f.total || 0;
    got += Math.min(f.bytes || 0, f.total || f.bytes || 0);
    if (f.status === "done" || f.status === "skipped") {
      done++;
      if (f.verified) verified++;
    } else if (f.status === "failed") failed++;
    if (f.status === "downloading") {
      active++;
      speed += f.speed || 0;
    }
  }
  const remaining = Math.max(0, total - got);
  return {
    count: files.length, total, got, pct: total ? (got / total) * 100 : 0,
    done, verified, failed, active, speed, eta: speed > 0 ? remaining / speed : null,
  };
}
