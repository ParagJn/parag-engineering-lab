import { AlertCircle, Ban, CheckCircle2, Clock, Cloud, Film, ListChecks, Loader2, RefreshCw, RotateCw } from "lucide-react";
import type { ComponentType } from "react";
import { Card, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress, type Tone } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import { fmtBytes, fmtEta, fmtSpeed, plural, summarize } from "@/lib/format";
import type { FileState, FileStatus, TransferProgress } from "@/lib/types";

interface Props {
  progress: TransferProgress;
  onCancel: () => void;
  onRerun: () => void;
  onBack: () => void;
  canGoBack: boolean;
  cancelling: boolean;
}

const STATUS: Record<FileStatus, { label: string; tone: Tone; pill: string; Icon: ComponentType<{ className?: string }> }> = {
  pending: { label: "Waiting", tone: "primary", pill: "bg-muted text-muted-foreground", Icon: Clock },
  downloading: { label: "Transferring", tone: "primary", pill: "bg-primary/10 text-primary", Icon: Loader2 },
  retrying: { label: "Retrying", tone: "warning", pill: "bg-warning/15 text-warning", Icon: RefreshCw },
  done: { label: "Verified", tone: "success", pill: "bg-success/15 text-success", Icon: CheckCircle2 },
  skipped: { label: "Already there", tone: "success", pill: "bg-success/15 text-success", Icon: CheckCircle2 },
  failed: { label: "Failed", tone: "danger", pill: "bg-danger/15 text-danger", Icon: AlertCircle },
  cancelled: { label: "Cancelled", tone: "warning", pill: "bg-warning/15 text-warning", Icon: Ban },
};

function FileRow({ f, gdrive }: { f: FileState; gdrive: boolean }) {
  const s = STATUS[f.status];
  const pct = f.total ? (Math.min(f.bytes, f.total) / f.total) * 100 : f.status === "done" ? 100 : 0;
  const Lead = gdrive ? Cloud : Film;
  return (
    <li className="px-5 py-3">
      <div className="flex items-center justify-between gap-3">
        <span className="flex min-w-0 items-center gap-2.5 text-sm font-semibold">
          <Lead className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          <span className="truncate">{f.name}</span>
        </span>
        <span className={cn("inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold", s.pill)}>
          <s.Icon className={cn("size-3.5", f.status === "downloading" && "animate-spin motion-reduce:animate-none")} aria-hidden="true" />
          {s.label}
        </span>
      </div>
      <Progress value={pct} tone={s.tone} className="mt-2" label={`${f.name} progress`} />
      <div className="mt-1.5 flex flex-wrap justify-between gap-x-4 text-xs text-muted-foreground">
        <span>
          {f.status === "downloading" || f.status === "retrying" || f.status === "cancelled"
            ? `${pct.toFixed(1)}% · ${fmtBytes(f.bytes)} of ${fmtBytes(f.total)}`
            : f.total ? fmtBytes(f.total) : ""}
        </span>
        {f.status === "downloading" && <span>{fmtSpeed(f.speed)}</span>}
      </div>
      {f.error && (f.status === "failed" || f.status === "retrying") && (
        <p className="mt-1 break-words text-xs font-medium text-danger">{f.error}</p>
      )}
    </li>
  );
}

export function TransferView({ progress: p, onCancel, onRerun, onBack, canGoBack, cancelling }: Props) {
  const sum = summarize(p.files);
  const gdrive = p.mode === "gdrive";
  const over = !p.running && p.finished;
  const allGood = over && sum.failed === 0 && !p.cancel;
  const eta = p.running ? fmtEta(sum.eta) : "";

  return (
    <Card aria-labelledby="h-run">
      <CardHeader
        id="h-run" step={3} icon={gdrive ? <Cloud className="size-4" /> : <Film className="size-4" />}
        title={p.running ? `${gdrive ? "Uploading" : "Downloading"} to ${p.folder}` : `Transfer ${p.cancel ? "cancelled" : "finished"} · ${p.folder}`}
      />

      <div className="border-b border-border px-5 py-4" aria-live="polite">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <p className="text-sm font-semibold">
            {sum.done} of {plural(sum.count, "file")} · {fmtBytes(sum.got)} <span className="font-normal text-muted-foreground">of {fmtBytes(sum.total)}</span>
          </p>
          {p.running && (
            <p className="text-xs text-muted-foreground">
              {sum.speed > 0 && <>{fmtSpeed(sum.speed)}</>}{eta && <> · about {eta} left</>}
            </p>
          )}
        </div>
        <Progress value={sum.pct} tone={allGood ? "success" : sum.failed ? "danger" : "primary"} className="mt-2 h-2.5" label="Overall progress" />
      </div>

      {over && (
        <div className={cn("mx-5 mt-4 flex items-start gap-3 rounded-xl border px-4 py-3 text-sm", allGood ? "border-success/40 bg-success/10" : "border-warning/40 bg-warning/10")} role="status">
          {allGood ? <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-success" aria-hidden="true" /> : <AlertCircle className="mt-0.5 size-5 shrink-0 text-warning" aria-hidden="true" />}
          <div>
            <p className="font-semibold">
              {allGood
                ? `All ${plural(sum.count, "file")} transferred and size-verified (${fmtBytes(sum.total)}).`
                : `${sum.done} of ${sum.count} done${sum.failed ? `, ${sum.failed} failed` : ""}${p.cancel ? ", cancelled early" : ""}.`}
            </p>
            {!allGood && sum.failed > 0 && <p className="mt-0.5 text-muted-foreground">Run again to retry just the missing files. Paste a fresh token first if yours expired.</p>}
            {allGood && <p className="mt-0.5 text-muted-foreground">Spot-check a clip before deleting anything from GoPro cloud.</p>}
          </div>
        </div>
      )}

      <ul className="mt-2 divide-y divide-border">
        {p.files.map((f, i) => <FileRow key={`${f.id}-${i}`} f={f} gdrive={gdrive} />)}
      </ul>

      <div className="flex flex-wrap items-center gap-2.5 border-t border-border px-5 py-3.5">
        {p.running ? (
          <Button variant="danger" onClick={onCancel} disabled={cancelling}>
            <Ban className="size-4" aria-hidden="true" />{cancelling ? "Cancelling…" : "Cancel"}
          </Button>
        ) : (
          <>
            <Button onClick={onRerun}><RotateCw className="size-4" aria-hidden="true" />Run again (resumes anything missing)</Button>
            {canGoBack && <Button variant="outline" onClick={onBack}><ListChecks className="size-4" aria-hidden="true" />Change selection</Button>}
          </>
        )}
      </div>
    </Card>
  );
}
