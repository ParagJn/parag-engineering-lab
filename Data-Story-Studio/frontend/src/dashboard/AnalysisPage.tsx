import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import { fmtDateTime, fmtPct, fmtValue, isNum } from "../lib/format";
import type { Analysis, AnalysisColumn, DatasetSummary } from "../lib/types";
import { ROLE_LABEL, roleDot } from "../setup/roles";
import { AskPanel } from "./AskPanel";
import { PanelCard, type PanelActions } from "./PanelCard";
import { IconBack, IconChat, IconInfo, Spinner } from "./icons";
import { Logo } from "./DashboardPage";

// A plain analysis is read-only: no redraws, filters or removal. The cards keep their Data and Query tabs.
const NO_ACTIONS: PanelActions = {};

/** The plain data analysis: what the data holds, with the charts that describe it. No story, no model. */
export function AnalysisPage({ ds, llm, onHome, onSetup, onDashboard }: { ds: DatasetSummary; llm: boolean | null; onHome: () => void; onSetup: () => void; onDashboard: () => void }) {
  const [scope, setScope] = useState(ds.scopes[0]?.id);
  const [data, setData] = useState<Analysis | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [askOpen, setAskOpen] = useState(false);

  const load = async (s: string, fresh = false) => {
    setRunning(true);
    setErr(null);
    try {
      let a: Analysis;
      if (!fresh && ds.analyses?.includes(s)) {
        try {
          a = await api.analysis(ds.id, s);
        } catch {
          a = await api.analyse(ds.id, s);
        }
      } else {
        a = await api.analyse(ds.id, s);
      }
      setData(a);
      window.scrollTo({ top: 0 });
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    if (scope) load(scope);
  }, [scope]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="flex items-start">
     <div className="flex-1 min-w-0">
      <nav className="sticky top-0 z-30 bg-page/85 backdrop-blur border-b border-hair no-print">
        <div className="mx-auto max-w-[1240px] px-4 sm:px-6 h-14 flex items-center gap-3">
          <button onClick={onHome} className="flex items-center gap-2 font-semibold text-[14px] shrink-0" title="Home">
            <Logo /> <span className="hidden sm:inline">Data Story Studio</span>
          </button>
          <span className="text-line">/</span>
          <button onClick={onSetup} className="inline-flex items-center gap-1 text-[13px] text-ink-2 hover:text-ink shrink-0">
            <IconBack className="w-3.5 h-3.5" /> Data setup
          </button>
          {ds.scopes.length > 1 && (
            <div className="flex items-center gap-1 overflow-x-auto min-w-0 ml-2">
              {ds.scopes.map((s) => (
                <button key={s.id} onClick={() => setScope(s.id)} className={`px-3 py-1.5 rounded-full text-[12.5px] whitespace-nowrap ${s.id === scope ? "bg-ink text-white" : "text-ink-2 hover:bg-sunken"}`}>
                  {s.label} <span className="opacity-60">· {fmtValue(s.rows)}</span>
                </button>
              ))}
            </div>
          )}
          <div className="ml-auto flex items-center gap-2 shrink-0">
            <button onClick={() => scope && load(scope, true)} disabled={running} className="hidden sm:inline-flex px-2.5 py-1.5 rounded-lg text-[12.5px] text-ink-2 hover:bg-sunken items-center gap-1.5 disabled:opacity-40">
              {running && <Spinner className="w-3.5 h-3.5" />} Re-run
            </button>
            <button onClick={() => setAskOpen(true)} disabled={!data} className="px-3 py-1.5 rounded-lg border border-hair bg-surface text-[13px] text-ink hover:bg-sunken inline-flex items-center gap-1.5 disabled:opacity-40">
              <IconChat className="w-3.5 h-3.5" /> Ask
            </button>
            <button onClick={onDashboard} className="px-3 py-1.5 rounded-lg bg-ink text-white text-[13px]" title="Go back to setup and choose Build a dashboard">
              Build a dashboard instead
            </button>
          </div>
        </div>
      </nav>

      {err && <p className="mx-auto max-w-[1240px] px-4 sm:px-6 mt-6 text-[13px] text-bad">{err}</p>}
      {running && !data && (
        <div className="pt-32 grid place-items-center text-muted gap-3">
          <Spinner />
          <span className="text-[13px]">Analysing the data…</span>
        </div>
      )}
      {data && <AnalysisView a={data} />}
     </div>
      <AskPanel dsId={ds.id} scope={scope!} filters={[]} open={askOpen} onClose={() => setAskOpen(false)} llm={llm} />
    </div>
  );
}

function AnalysisView({ a }: { a: Analysis }) {
  const o = a.overview;
  const roleBits = Object.entries(o.roles).map(([r, n]) => `${n} ${(ROLE_LABEL[r] ?? r).toLowerCase()}`);
  return (
    <main className="mx-auto max-w-[1240px] px-4 sm:px-6 pt-8 pb-24">
      <header>
        <div className="text-[12.5px] font-semibold uppercase tracking-wider text-accent">Data analysis</div>
        <h1 className="mt-2 text-[30px] sm:text-[42px] font-semibold tracking-tight leading-[1.08]">{a.label}</h1>
        <p className="mt-2 text-[13px] text-muted">
          Computed directly from the data on {fmtDateTime(a.generated)}. No AI wrote any of this, and every chart has the query behind it.
        </p>
      </header>

      <section className="mt-6 grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <Stat label="Records" value={fmtValue(o.rows)} note={o.period ?? undefined} />
        <Stat label="Columns" value={String(o.columns)} note={roleBits.join(" · ")} />
        <Stat label="Complete" value={fmtPct(o.completeness)} note="average across all columns" tone={o.completeness >= 0.95 ? "good" : o.completeness >= 0.8 ? "warn" : "bad"} />
        <Stat label="Relationships" value={String(a.relationships.length)} note={a.relationships.length ? "pairs of columns that move together" : "no pair moves together strongly"} />
      </section>

      <section className="mt-6 card p-5 sm:p-6">
        <h2 className="text-[15px] font-semibold">What stands out</h2>
        <ul className="mt-3 space-y-2.5">
          {a.observations.map((ob, i) => (
            <li key={i} className="flex gap-3 text-[15px] leading-relaxed text-ink-2">
              <span className="mt-[0.62em] h-1.5 w-1.5 shrink-0 rounded-full bg-accent" aria-hidden />
              <span>{ob.text}</span>
            </li>
          ))}
        </ul>
      </section>

      {a.sections.map((s, si) => (
        <section key={s.key} className="mt-12">
          <div className="flex items-center gap-2 text-[11.5px] font-semibold uppercase tracking-wider text-muted">
            <span className="tabular text-ink">{String(si + 1).padStart(2, "0")}</span>
            <span className="h-px w-6 bg-line" />
            {s.heading}
          </div>
          <p className="mt-2 text-[13.5px] text-ink-2 max-w-[80ch]">{s.blurb}</p>
          <div className="mt-5 grid gap-4 grid-cols-1 lg:grid-cols-2">
            {s.panels.map((pid, pi) => {
              const p = a.panels[pid];
              const wide = s.panels.length === 1 || (s.panels.length % 2 === 1 && pi === 0);
              return (
                <div key={pid} className={`flex ${wide ? "lg:col-span-2" : ""}`}>
                  <PanelCard panel={p} wide={wide} actions={NO_ACTIONS} isStatic />
                </div>
              );
            })}
          </div>
        </section>
      ))}

      {a.relationships.length > 0 && <Relationships a={a} />}
      <ColumnsTable columns={a.columns} />
      <p className="mt-10 text-[11.5px] text-muted flex items-start gap-1.5">
        <IconInfo className="mt-0.5" />
        Relationships show that two columns move together, not that one causes the other. Missing values are left out of every figure, never treated as zero.
      </p>
    </main>
  );
}

function Stat({ label, value, note, tone }: { label: string; value: string; note?: string; tone?: "good" | "warn" | "bad" }) {
  const c = tone === "good" ? "text-good" : tone === "warn" ? "text-warn" : tone === "bad" ? "text-bad" : "text-ink";
  return (
    <div className="card p-4 sm:p-5">
      <div className="text-[13px] text-ink-2 font-medium">{label}</div>
      <div className={`mt-1 text-3xl sm:text-[34px] leading-none font-semibold tracking-tight ${c}`}>{value}</div>
      {note && <div className="mt-2 text-[12px] leading-snug text-muted">{note}</div>}
    </div>
  );
}

function Relationships({ a }: { a: Analysis }) {
  return (
    <section className="mt-12">
      <h2 className="text-[15px] font-semibold">All the relationships found</h2>
      <p className="mt-1 text-[13px] text-ink-2">Every pair of numeric columns with a correlation of at least 0.3 either way. The charts above show the strongest.</p>
      <div className="mt-3 card overflow-hidden">
        {a.relationships.map((r, i) => (
          <div key={i} className="flex items-center gap-4 px-4 py-2.5 border-t first:border-t-0 border-hair text-[13.5px]">
            <span className="flex-1 min-w-0 truncate">
              {r.x} <span className="text-muted">and</span> {r.y}
            </span>
            <span className="text-[12px] text-muted w-20">{r.strength}</span>
            <span className="relative h-1.5 w-28 rounded-full bg-sunken" aria-hidden>
              <span className="absolute top-0 h-full rounded-full" style={{ background: r.r >= 0 ? "#2a78d6" : "#eb6834", width: `${Math.abs(r.r) * 50}%`, left: r.r >= 0 ? "50%" : `${50 - Math.abs(r.r) * 50}%` }} />
              <span className="absolute left-1/2 top-[-2px] h-[10px] w-px bg-line" />
            </span>
            <span className="tabular w-12 text-right font-medium">{r.r > 0 ? "+" : ""}{r.r.toFixed(2)}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

function ColumnsTable({ columns }: { columns: AnalysisColumn[] }) {
  const [open, setOpen] = useState(true);
  const rows = useMemo(() => columns, [columns]);
  return (
    <section className="mt-12">
      <button onClick={() => setOpen((v) => !v)} className="text-[15px] font-semibold inline-flex items-center gap-2">
        Every column <span className="text-[12px] font-normal text-muted">{open ? "hide" : "show"}</span>
      </button>
      {open && (
        <div className="mt-3 card overflow-auto">
          <table className="w-full text-[13px]">
            <thead>
              <tr className="text-left text-muted bg-sunken">
                <th className="px-4 py-2 font-medium">Column</th>
                <th className="px-4 py-2 font-medium">Used as</th>
                <th className="px-4 py-2 font-medium text-right">Missing</th>
                <th className="px-4 py-2 font-medium text-right">Distinct</th>
                <th className="px-4 py-2 font-medium">Typical values</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((c) => (
                <tr key={c.name} className="border-t border-hair align-top">
                  <td className="px-4 py-2 font-medium text-ink">{c.label}</td>
                  <td className="px-4 py-2 whitespace-nowrap">
                    <span className="inline-flex items-center gap-1.5">
                      <span className={`h-2 w-2 rounded-full ${roleDot(c.role)}`} />
                      {ROLE_LABEL[c.role] ?? c.role}
                    </span>
                  </td>
                  <td className={`px-4 py-2 text-right tabular ${c.missing_pct >= 0.2 ? "text-warn font-medium" : "text-ink-2"}`}>{fmtPct(c.missing_pct, c.missing_pct > 0 && c.missing_pct < 0.01 ? 1 : 0)}</td>
                  <td className="px-4 py-2 text-right tabular text-ink-2">{isNum(c.distinct) ? fmtValue(c.distinct) : "—"}</td>
                  <td className="px-4 py-2 text-ink-2">{typical(c)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function typical(c: AnalysisColumn): string {
  const s = c.stats ?? {};
  if (c.role === "measure" && isNum(s.min) && isNum(s.max)) {
    const mid = isNum(s.median) ? `median ${fmtValue(s.median, c.unit)}, ` : "";
    return `${mid}range ${fmtValue(s.min, c.unit)} to ${fmtValue(s.max, c.unit)}`;
  }
  if (c.role === "time" && s.min && s.max) return `${String(s.min).slice(0, 10)} to ${String(s.max).slice(0, 10)}`;
  if (c.top?.length) return c.top.map(([v, share]) => `${v} (${fmtPct(share)})`).join(", ");
  return "";
}
