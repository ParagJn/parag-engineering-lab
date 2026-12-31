import { Chart } from "../charts/Chart";
import { fmtDateTime, fmtPeriod } from "../lib/format";
import type { Dashboard, Panel } from "../lib/types";
import "./book.css";

export type BookData = {
  plan: {
    takeaway?: string;
    glance_headline?: string;
    slides?: { panel: string; headline: string; points: string[]; so_what?: string }[];
    decisions?: { decision: string; why?: string; panel?: string | null }[];
    next_steps?: string[];
    gaps?: string[];
  };
  summary: {
    bottom_line?: string;
    highlights?: { heading?: string; text: string }[];
    risks?: string[];
    opportunities?: string[];
    metrics?: { label: string; value: string; change?: string; basis?: string }[];
    notes?: string[];
  };
};

type PageDef = { key: string; title: string };

const NOT_DRAWN = new Set(["kpi", "table"]);

/** A printed "story book" of the dashboard: cover, contents, one page per finding, decisions, notes. A4 pages, light paper. */
export function BookView({ dash }: { dash: Dashboard }) {
  const { story, meta } = dash;
  const book = dash.book as BookData;
  const plan = book.plan ?? {};
  const sum = book.summary ?? {};
  const panels = dash.panels;
  const usable = (id?: string | null) => (id ? panels[id] : undefined);
  const drawable = (p?: Panel) => !!p && !p.error && !!p.data?.rows?.length && !NOT_DRAWN.has(p.chart);

  const findings = (plan.slides ?? []).filter((s) => drawable(usable(s.panel)));
  const used = new Set(findings.map((s) => s.panel));
  const more = story.sections
    .flatMap((s) => s.panels)
    .filter((id, i, a) => a.indexOf(id) === i && !used.has(id) && drawable(usable(id)))
    .slice(0, 4)
    .map((id) => panels[id]);
  const morePages: Panel[][] = [];
  for (let i = 0; i < more.length; i += 2) morePages.push(more.slice(i, i + 2));
  const decisions = plan.decisions ?? [];
  const steps = plan.next_steps ?? [];
  const gaps = plan.gaps ?? [];
  const metrics = (sum.metrics ?? []).slice(0, 4);
  const hasSummary = !!(sum.bottom_line || sum.highlights?.length);
  const period = meta.time ? `${fmtPeriod(meta.time.min, "day")} – ${fmtPeriod(meta.time.max, "day")}` : null;
  const issue = new Date((dash.exported ?? dash.generated) * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

  const pages: PageDef[] = [];
  pages.push({ key: "cover", title: "Cover" });
  pages.push({ key: "contents", title: "At a glance" });
  if (hasSummary) pages.push({ key: "summary", title: "The summary" });
  findings.forEach((f, i) => pages.push({ key: `f${i}`, title: f.headline }));
  morePages.forEach((_, i) => pages.push({ key: `m${i}`, title: i === 0 ? "More from the data" : "More from the data, continued" }));
  if (decisions.length) pages.push({ key: "decisions", title: "What to decide" });
  if (steps.length || gaps.length) pages.push({ key: "steps", title: "Next steps and limits" });
  pages.push({ key: "notes", title: "About this book" });
  const pageOf = (key: string) => pages.findIndex((p) => p.key === key) + 1;
  const total = pages.length;

  const Folio = ({ n, label }: { n: number; label: string }) => (
    <footer className="bk-folio">
      <span>{label}</span>
      <span>
        {n} / {total}
      </span>
    </footer>
  );
  const Head = ({ kicker, title }: { kicker: string; title: string }) => (
    <header className="bk-head">
      <div className="bk-kicker">{kicker}</div>
      <h2>{title}</h2>
    </header>
  );

  const mast = meta.scope_label;
  const mastSize = Math.max(56, Math.min(150, 1650 / Math.max(mast.length, 6)));
  const lead = metrics[0];
  const teaser = findings[0];

  return (
    <div className="bk">
      <style>{"@page{size:210mm 297mm;margin:0}"}</style>

      {/* 1 · cover */}
      <section className="bk-page bk-cover" data-page="1">
        <div className="bk-cover-mast" style={{ fontSize: `${mastSize}px` }} aria-label={mast}>
          {mast}
        </div>
        <div className="bk-cover-main">
          <div className="bk-cover-meta">
            <span>Data story · {issue}</span>
            <span>
              {meta.rows.toLocaleString("en-US")} records{period ? ` · ${period}` : ""}
            </span>
          </div>
          <h1>{story.headline.title}</h1>
          {(story.headline.finding || plan.takeaway) && <p className="bk-cover-lede">{story.headline.finding || plan.takeaway}</p>}
          {lead && (
            <div className="bk-cover-figure">
              <div className="bk-cover-dot" />
              <div className="bk-cover-num">{lead.value}</div>
              <div className="bk-cover-cap">{lead.label}</div>
            </div>
          )}
          <ul className="bk-cover-tease">
            {teaser && (
              <li>
                <span>{teaser.headline}</span>
                <b>Page {pageOf("f0")} →</b>
              </li>
            )}
            {decisions.length > 0 && (
              <li>
                <span>What this group needs to decide</span>
                <b>Page {pageOf("decisions")} →</b>
              </li>
            )}
          </ul>
        </div>
      </section>

      {/* 2 · contents and key numbers */}
      <section className="bk-page" data-page="2">
        <div className="bk-inner">
          <Head kicker="At a glance" title={plan.glance_headline || story.headline.finding || story.headline.title} />
          {metrics.length > 0 && (
            <div className="bk-metrics">
              {metrics.map((m, i) => (
                <div key={i} className="bk-metric">
                  <div className="bk-metric-num">{m.value}</div>
                  <div className="bk-metric-lab">{m.label}</div>
                  {m.change && <div className="bk-metric-chg">{m.change}</div>}
                </div>
              ))}
            </div>
          )}
          <h3 className="bk-sub">In this book</h3>
          <ol className="bk-toc">
            {pages.slice(1).map((p) => (
              <li key={p.key}>
                <span className="bk-toc-t">{p.title}</span>
                <span className="bk-toc-dots" />
                <span className="bk-toc-n">{pageOf(p.key)}</span>
              </li>
            ))}
          </ol>
          {plan.takeaway && (
            <blockquote className="bk-pull">
              <span>The one message</span>
              {plan.takeaway}
            </blockquote>
          )}
        </div>
        <Folio n={2} label={mast} />
      </section>

      {/* summary */}
      {hasSummary && (
        <section className="bk-page" data-page={pageOf("summary")}>
          <div className="bk-inner">
            <Head kicker="The summary" title="What the data says" />
            {sum.bottom_line && <p className="bk-lede">{sum.bottom_line}</p>}
            {!!sum.highlights?.length && (
              <div className="bk-cols">
                {sum.highlights.slice(0, 6).map((h, i) => (
                  <div key={i} className="bk-note">
                    {h.heading && <h4>{h.heading}</h4>}
                    <p>{h.text}</p>
                  </div>
                ))}
              </div>
            )}
            {(!!sum.risks?.length || !!sum.opportunities?.length) && (
              <div className="bk-two">
                {!!sum.risks?.length && (
                  <div>
                    <h3 className="bk-sub">Risks to watch</h3>
                    <ul className="bk-list">
                      {sum.risks.slice(0, 4).map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {!!sum.opportunities?.length && (
                  <div>
                    <h3 className="bk-sub">Opportunities</h3>
                    <ul className="bk-list">
                      {sum.opportunities.slice(0, 4).map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
          <Folio n={pageOf("summary")} label={mast} />
        </section>
      )}

      {/* one page per finding */}
      {findings.map((f, i) => {
        const p = panels[f.panel];
        const n = pageOf(`f${i}`);
        return (
          <section key={f.panel} className="bk-page" data-page={n}>
            <div className="bk-inner">
              <Head kicker={`Finding ${String(i + 1).padStart(2, "0")}`} title={f.headline} />
              <figure className="bk-fig">
                <figcaption>{p.subtitle || p.title}</figcaption>
                <Chart panel={p} wide />
              </figure>
              {f.points?.length > 0 && (
                <ul className="bk-points">
                  {f.points.slice(0, 3).map((t, k) => (
                    <li key={k}>{t}</li>
                  ))}
                </ul>
              )}
              {f.so_what && (
                <blockquote className="bk-pull">
                  <span>So what</span>
                  {f.so_what}
                </blockquote>
              )}
            </div>
            <Folio n={n} label={mast} />
          </section>
        );
      })}

      {/* the rest of the dashboard's views, two to a page */}
      {morePages.map((group, i) => {
        const n = pageOf(`m${i}`);
        return (
          <section key={`m${i}`} className="bk-page" data-page={n}>
            <div className="bk-inner">
              <Head kicker="More from the data" title={i === 0 ? "Other views worth a look" : "Other views, continued"} />
              {group.map((p) => (
                <figure key={p.id} className="bk-fig bk-fig-sm">
                  <h3>{p.title}</h3>
                  {p.subtitle && <figcaption>{p.subtitle}</figcaption>}
                  <Chart panel={p} wide />
                </figure>
              ))}
            </div>
            <Folio n={n} label={mast} />
          </section>
        );
      })}

      {/* decisions */}
      {decisions.length > 0 && (
        <section className="bk-page" data-page={pageOf("decisions")}>
          <div className="bk-inner">
            <Head kicker="What to decide" title="The decisions this data puts on the table" />
            <ol className="bk-decisions">
              {decisions.slice(0, 4).map((d, i) => (
                <li key={i}>
                  <span className="bk-dn">{i + 1}</span>
                  <div>
                    <h4>{d.decision}</h4>
                    {d.why && <p>{d.why}</p>}
                  </div>
                </li>
              ))}
            </ol>
          </div>
          <Folio n={pageOf("decisions")} label={mast} />
        </section>
      )}

      {/* next steps and limits */}
      {(steps.length > 0 || gaps.length > 0) && (
        <section className="bk-page" data-page={pageOf("steps")}>
          <div className="bk-inner">
            <Head kicker="Next steps" title="What to do next, and what this data can't tell us" />
            {steps.length > 0 && (
              <>
                <h3 className="bk-sub">Next steps</h3>
                <ol className="bk-steps">
                  {steps.slice(0, 4).map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ol>
              </>
            )}
            {gaps.length > 0 && (
              <>
                <h3 className="bk-sub">Limits of the data</h3>
                <ul className="bk-list">
                  {gaps.slice(0, 5).map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </>
            )}
          </div>
          <Folio n={pageOf("steps")} label={mast} />
        </section>
      )}

      {/* colophon */}
      <section className="bk-page" data-page={total}>
        <div className="bk-inner">
          <Head kicker="About this book" title="How these figures were made" />
          <ul className="bk-list">
            <li>
              Source: {meta.files.map((f) => f.name).join(", ")}. {meta.rows.toLocaleString("en-US")} records
              {period ? `, ${period}` : ""}.
            </li>
            {(sum.notes ?? []).filter((x) => !x.startsWith("Source:")).slice(0, 6).map((n, i) => (
              <li key={i}>{n}</li>
            ))}
            <li>Figures are computed directly from the uploaded data. Missing values are excluded, never treated as zero. Explanations marked as possible are hypotheses, not established causes.</li>
          </ul>
          {dash.low_confidence && <p className="bk-warn">This dataset is below the recommended size, so treat differences as indicative, not conclusive.</p>}
          <p className="bk-gen">Generated {fmtDateTime(dash.exported ?? dash.generated)}{story.source === "ai" ? " · commentary written by AI from the computed facts" : " · computed commentary"}</p>
        </div>
        <Folio n={total} label={mast} />
      </section>
    </div>
  );
}
