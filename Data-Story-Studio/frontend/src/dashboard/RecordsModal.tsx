import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Filter, QueryData, Unit } from "../lib/types";
import { DataTable } from "./DataTable";
import { IconX, Spinner } from "./icons";

export type RecordsView = { title: string; subtitle?: string; filters: Filter[]; narrow: Filter[] };

/** The rows behind whatever was clicked (a bar, tile, period, cell or bin), in a sortable table over the dashboard. */
export function RecordsModal({ dsId, scope, view, onClose, onFilter }: {
  dsId: string;
  scope: string;
  view: RecordsView;
  onClose: () => void;
  onFilter?: () => void;
}) {
  const [res, setRes] = useState<{ data: QueryData; total: number; labels: string[]; units: (Unit | null)[]; record_label: string } | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    setRes(null);
    setErr(null);
    api.records(dsId, scope, view.filters).then((r) => live && setRes(r)).catch((e) => live && setErr(e.message ?? String(e)));
    return () => {
      live = false;
    };
  }, [dsId, scope, view]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-3 sm:p-6 no-print" role="dialog" aria-modal="true" aria-label={view.title}>
      <div className="absolute inset-0 bg-ink/40" onClick={onClose} />
      <div className="card relative w-full max-w-[1100px] max-h-[92vh] flex flex-col p-4 sm:p-5 shadow-2xl">
        <header className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-accent mb-1">Records behind this</div>
            <h3 className="text-base sm:text-lg font-semibold text-ink leading-snug">{view.title}</h3>
            <p className="mt-0.5 text-[12.5px] text-ink-2">
              {res ? `${res.total.toLocaleString("en-US")} ${res.total === 1 ? "record" : "records"}` : "Loading…"}
              {view.subtitle ? ` · ${view.subtitle}` : ""}
              {res && res.total > res.data.rows.length ? ` · showing the first ${res.data.rows.length.toLocaleString("en-US")}` : ""}
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            {onFilter && (
              <button onClick={onFilter} className="px-3 py-1.5 rounded-lg border border-hair bg-surface text-[12.5px] text-ink hover:bg-sunken" title="Narrow every panel on the dashboard to these records">
                Filter dashboard to this
              </button>
            )}
            <button onClick={onClose} aria-label="Close" title="Close (Esc)" className="p-1.5 rounded-lg text-muted hover:text-ink hover:bg-sunken">
              <IconX />
            </button>
          </div>
        </header>
        <div className="mt-4 min-h-0 overflow-auto">
          {!res && !err && (
            <div className="py-16 grid place-items-center text-muted">
              <Spinner />
            </div>
          )}
          {err && <p className="py-8 text-center text-[13px] text-bad">{err}</p>}
          {res && <DataTable data={res.data} labels={res.labels} units={res.units} max={5000} tall filename={view.title.replace(/[^A-Za-z0-9]+/g, "-").slice(0, 50) || "records"} />}
        </div>
        <p className="mt-2 text-[11px] text-muted">Click a column heading to sort. Esc closes.</p>
      </div>
    </div>
  );
}
