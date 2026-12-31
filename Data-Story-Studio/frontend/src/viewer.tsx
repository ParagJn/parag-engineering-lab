// Entry point for exported reports: renders the embedded dashboard JSON offline.
import { useEffect } from "react";
import { createRoot } from "react-dom/client";
import { seedMaps } from "./charts/geo";
import { BookView } from "./dashboard/Book";
import { StoryView } from "./dashboard/Story";
import "./index.css";
import { fmtDateTime } from "./lib/format";
import { MotionProvider } from "./lib/motion";
import type { Dashboard } from "./lib/types";

declare global {
  interface Window {
    __DASHBOARD_READY__?: boolean;
    __BOOK_OVERFLOW__?: number;
  }
}

function Viewer({ dash }: { dash: Dashboard }) {
  if (dash.book) return <BookViewer dash={dash} />;
  useEffect(() => {
    // charts render synchronously with animation off; give layout one frame to settle
    const t = setTimeout(() => (window.__DASHBOARD_READY__ = true), dash.print ? 800 : 0);
    return () => clearTimeout(t);
  }, [dash.print]);
  return (
    <>
      <StoryView dash={dash} panels={dash.panels} actions={{}} filters={dash.filters ?? []} isStatic />
      <div className="mx-auto max-w-[1240px] px-4 sm:px-6 -mt-16 pb-12 text-[11.5px] text-muted no-print">
        Exported report · {fmtDateTime(dash.exported ?? dash.generated)} · interactive offline (hover, data tables, queries). Open the live app to ask new questions or change
        filters.
      </div>
    </>
  );
}

function BookViewer({ dash }: { dash: Dashboard }) {
  useEffect(() => {
    // charts draw as SVG with animation off; wait for the book fonts, then one frame for layout
    // a page whose text runs past its margins is scaled down (never below 78%) until it fits, so no dataset's longer
    // commentary can collide with the page number
    const fit = () => {
      document.querySelectorAll<HTMLElement>(".bk-inner").forEach((el) => {
        let z = 1;
        while (el.scrollHeight > el.clientHeight + 1 && z > 0.78) {
          z = Math.round((z - 0.03) * 100) / 100;
          (el.style as any).zoom = String(z);
        }
        if (el.scrollHeight > el.clientHeight + 1) el.dataset.overflow = "1";
      });
      window.__BOOK_OVERFLOW__ = document.querySelectorAll("[data-overflow]").length;
    };
    const ready = () => setTimeout(() => {
      fit();
      window.__DASHBOARD_READY__ = true;
    }, 600);
    (document.fonts?.ready ?? Promise.resolve()).then(ready, ready);
  }, []);
  return <BookView dash={dash} />;
}

const el = document.getElementById("dashboard-data");
const root = document.getElementById("root")!;
const dash = JSON.parse(el?.textContent ?? "{}") as Dashboard;
seedMaps(dash.geo);
const print = root.dataset.print === "1" || !!dash.print;
createRoot(root).render(
  <MotionProvider print={print}>
    <Viewer dash={{ ...dash, print }} />
  </MotionProvider>,
);
