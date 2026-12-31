import { useState } from "react";
import { CloudUpload, File, Folder, FolderOpen, FolderPlus, Info, Loader2, Plus, ShieldAlert, X } from "lucide-react";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Segmented } from "@/components/ui/segmented";
import { DriveConnect } from "@/components/DriveConnect";
import { fmtBytes, plural } from "@/lib/format";
import type { DriveState, Policy, ScanResult } from "@/lib/types";
import type { UploadPicker } from "@/hooks/useUploadPicker";

interface Props {
  picker: UploadPicker;
  canPick: boolean;
  home?: string;
  driveDest: string; onDriveDest: (v: string) => void;
  policy: Policy; onPolicy: (p: Policy) => void;
  workers: number; maxWorkers: number; onWorkers: (n: number) => void;
  drive: DriveState | null; onDrive: (d: DriveState) => void;
  starting: boolean; onStart: () => void; locked: boolean;
}

const SKIP_LABELS: Record<string, string> = {
  hidden: "hidden", links: "shortcuts/links", protected: "credential or key files", junk: "system junk (.DS_Store…)",
  special: "special files", unreadable: "unreadable",
};

function skippedText(s: Record<string, number>): string {
  return Object.entries(s).filter(([, n]) => n > 0).map(([k, n]) => `${n.toLocaleString()} ${SKIP_LABELS[k] ?? k}`).join(", ");
}

function Summary({ scan, scanning }: { scan: ScanResult | null; scanning: boolean }) {
  if (scanning && !scan) {
    return <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" aria-hidden="true" />Looking through your selection…</p>;
  }
  if (!scan) return null;
  const skipped = skippedText(scan.skipped);
  return (
    <div className="space-y-1.5 text-sm" aria-live="polite">
      <p className="font-semibold">
        {scan.count === 0 ? "Nothing to upload in this selection" : `${plural(scan.count, "file")} · ${fmtBytes(scan.bytes)}`}
        {scan.folders > 0 && <span className="font-normal text-muted-foreground"> in {plural(scan.folders, "folder")}</span>}
        {scanning && <Loader2 className="ml-2 inline size-3.5 animate-spin text-muted-foreground" aria-hidden="true" />}
      </p>
      {skipped && (
        <p className="flex items-start gap-2 text-xs text-muted-foreground">
          <Info className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
          <span>Left out automatically: {skipped}.</span>
        </p>
      )}
      {scan.skipped.protected > 0 && (
        <p className="flex items-start gap-2 text-xs text-warning">
          <ShieldAlert className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
          <span>Files that look like passwords or keys (<code className="font-mono">.env</code>, <code className="font-mono">.pem</code>, SSH keys…) are never uploaded.</span>
        </p>
      )}
    </div>
  );
}

export function UploadCard(p: Props) {
  const { picker } = p;
  const [manual, setManual] = useState("");
  const ready = !!picker.scan && picker.scan.count > 0 && !!p.drive?.connected;

  const addManual = () => {
    const v = manual.trim();
    if (!v) return;
    picker.add([v.startsWith("~") && p.home ? p.home + v.slice(1) : v]);
    setManual("");
  };

  return (
    <Card aria-labelledby="h-upload">
      <CardHeader id="h-upload" step={1} icon={<CloudUpload className="size-4" />} title="Choose what to upload" />
      <CardBody className="space-y-5">
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => void picker.pick("folders")} disabled={!p.canPick || picker.picking || p.locked}>
            {picker.picking ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : <FolderPlus className="size-4" aria-hidden="true" />}
            Choose folders…
          </Button>
          <Button variant="outline" onClick={() => void picker.pick("files")} disabled={!p.canPick || picker.picking || p.locked}>
            <File className="size-4" aria-hidden="true" />Choose files…
          </Button>
          {picker.paths.length > 0 && !p.locked && (
            <Button variant="ghost" onClick={picker.clear}><X className="size-4" aria-hidden="true" />Clear</Button>
          )}
        </div>
        {!p.canPick && <p className="text-xs text-muted-foreground">The Finder chooser needs macOS. Type or paste a path below instead.</p>}

        <div>
          <Label htmlFor="manual-path">Or type / paste a path</Label>
          <div className="flex gap-2">
            <Input
              id="manual-path" value={manual} onChange={(e) => setManual(e.target.value)} spellCheck={false} autoComplete="off"
              placeholder="/Users/you/Movies/Trip   (drag a folder here from Finder)" disabled={p.locked}
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addManual(); } }}
            />
            <Button variant="outline" onClick={addManual} disabled={!manual.trim() || p.locked}><Plus className="size-4" aria-hidden="true" />Add</Button>
          </div>
        </div>

        {picker.paths.length > 0 && (
          <ul className="divide-y divide-border rounded-xl border border-border" aria-label="Selected items">
            {picker.paths.map((path) => {
              const root = picker.scan?.roots.find((r) => r.path === path);
              const name = path.split("/").filter(Boolean).pop() ?? path;
              const Icon = root ? (root.dir ? FolderOpen : File) : Folder;
              return (
                <li key={path} className="flex items-center gap-3 px-3.5 py-2.5">
                  <Icon className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-semibold">{name}</span>
                    <span className="block truncate text-xs text-muted-foreground" title={path}>{path}</span>
                  </span>
                  {root && <span className="shrink-0 text-xs text-muted-foreground">{root.dir ? `${plural(root.files, "file")} · ` : ""}{fmtBytes(root.bytes)}</span>}
                  {!p.locked && (
                    <button type="button" onClick={() => picker.remove(path)} aria-label={`Remove ${name}`}
                      className="shrink-0 rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring">
                      <X className="size-4" aria-hidden="true" />
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        )}

        {picker.error && <p role="alert" className="text-sm font-semibold text-danger">{picker.error}</p>}
        <Summary scan={picker.scan} scanning={picker.scanning} />

        <label className="flex cursor-pointer items-center gap-2.5 text-sm">
          <input type="checkbox" checked={picker.includeHidden} onChange={(e) => picker.setIncludeHidden(e.target.checked)}
            disabled={p.locked} className="size-4 accent-[var(--primary)]" />
          Include hidden files (names starting with a dot)
        </label>

        <div className="space-y-3 border-t border-border pt-4">
          <div>
            <Label htmlFor="uploadDest">Google Drive folder</Label>
            <Input id="uploadDest" value={p.driveDest} onChange={(e) => p.onDriveDest(e.target.value)} spellCheck={false} autoComplete="off" placeholder="Uploads" disabled={p.locked} />
            <p className="mt-2 text-xs text-muted-foreground">
              Your folder structure is kept: picking <code className="rounded bg-muted px-1.5 py-0.5 font-mono">Trip</code> creates <code className="rounded bg-muted px-1.5 py-0.5 font-mono">{p.driveDest || "Uploads"}/Trip/…</code> in Drive.
              This app can only see files it creates.
            </p>
          </div>
          <DriveConnect drive={p.drive} onChange={p.onDrive} />
        </div>

        <div className="grid gap-4 sm:grid-cols-[auto_1fr] sm:items-end">
          <div>
            <Label htmlFor="upload-workers">Parallel uploads</Label>
            <Select id="upload-workers" value={p.workers} onChange={(e) => p.onWorkers(Number(e.target.value))} disabled={p.locked}>
              {Array.from({ length: p.maxWorkers }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n}</option>)}
            </Select>
          </div>
          <div>
            <span className="mb-1.5 block text-[13px] font-semibold">If a file is already in Drive but differs</span>
            <Segmented<Policy>
              name="policy" label="If a file already exists and differs" value={p.policy} onChange={p.onPolicy}
              options={[{ value: "skip", label: "Keep the Drive copy" }, { value: "replace", label: "Replace changed files" }]}
            />
          </div>
        </div>
        <p className="-mt-2 text-xs text-muted-foreground">
          Identical files (same content) are always skipped, so re-running an upload only sends what's new or changed.
        </p>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
          <p className="text-sm text-muted-foreground" aria-live="polite">
            {!p.drive?.connected ? "Connect Google Drive to continue." : picker.scan && picker.scan.count > 0
              ? <><b className="text-foreground">{plural(picker.scan.count, "file")}</b> · {fmtBytes(picker.scan.bytes)} ready</> : "Choose something to upload."}
          </p>
          <Button size="lg" onClick={p.onStart} disabled={!ready || p.starting || p.locked || picker.scanning}>
            {p.starting ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : <CloudUpload className="size-4" aria-hidden="true" />}
            {picker.scan && picker.scan.count > 0 ? `Upload ${plural(picker.scan.count, "file")} to Drive` : "Upload to Drive"}
          </Button>
        </div>
      </CardBody>
    </Card>
  );
}
