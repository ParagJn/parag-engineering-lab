import { Calendar, Cloud, HardDrive, Loader2, Search } from "lucide-react";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Segmented } from "@/components/ui/segmented";
import { DriveConnect } from "@/components/DriveConnect";
import type { DriveState, Mode } from "@/lib/types";

interface Props {
  date: string; onDate: (v: string) => void;
  mode: Mode; onMode: (m: Mode) => void;
  dest: string; onDest: (v: string) => void;
  driveDest: string; onDriveDest: (v: string) => void;
  workers: number; maxWorkers: number; onWorkers: (n: number) => void;
  volumes: string[];
  drive: DriveState | null; onDrive: (d: DriveState) => void;
  searching: boolean; onSearch: () => void; locked: boolean;
}

export function DestinationCard(p: Props) {
  return (
    <Card aria-labelledby="h-dest">
      <CardHeader id="h-dest" step={2} icon={<Calendar className="size-4" />} title="Date and destination" />
      <CardBody className="space-y-5">
        <div className="grid gap-4 sm:grid-cols-[minmax(0,14rem)_1fr] sm:items-end">
          <div>
            <Label htmlFor="date">Date captured</Label>
            <Input id="date" type="date" value={p.date} onChange={(e) => p.onDate(e.target.value)} disabled={p.locked} />
          </div>
          <div>
            <span className="mb-1.5 block text-[13px] font-semibold">Destination</span>
            <Segmented<Mode>
              name="mode" label="Destination" value={p.mode} onChange={p.onMode}
              options={[
                { value: "local", label: "Local folder / drive", icon: <HardDrive className="size-4" aria-hidden="true" /> },
                { value: "gdrive", label: "Google Drive", icon: <Cloud className="size-4" aria-hidden="true" /> },
              ]}
            />
          </div>
        </div>

        {p.mode === "local" ? (
          <div>
            <Label htmlFor="dest">Target folder</Label>
            <Input id="dest" value={p.dest} onChange={(e) => p.onDest(e.target.value)} spellCheck={false} autoComplete="off" placeholder="/Volumes/MyDrive/GoPro" disabled={p.locked} />
            {p.volumes.length > 0 && (
              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                <span className="text-xs text-muted-foreground">Drives:</span>
                {p.volumes.map((v) => (
                  <button
                    key={v} type="button" onClick={() => p.onDest(`/Volumes/${v}/GoPro-Videos`)} disabled={p.locked}
                    className="inline-flex items-center gap-1 rounded-full border border-border bg-background px-2.5 py-0.5 text-xs text-muted-foreground transition hover:border-primary hover:text-primary focus-visible:outline-2 focus-visible:outline-ring disabled:opacity-50"
                  >
                    <HardDrive className="size-3" aria-hidden="true" />{v}
                  </button>
                ))}
              </div>
            )}
            <p className="mt-2 text-xs text-muted-foreground">
              Videos go into a sub-folder named by date, e.g. <code className="rounded bg-muted px-1.5 py-0.5 font-mono">{"<target>/2026-06-01/"}</code>. The date uses this Mac's timezone.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            <div>
              <Label htmlFor="driveDest">Google Drive folder</Label>
              <Input id="driveDest" value={p.driveDest} onChange={(e) => p.onDriveDest(e.target.value)} spellCheck={false} autoComplete="off" placeholder="GoPro-Videos" disabled={p.locked} />
              <p className="mt-2 text-xs text-muted-foreground">
                Videos stream straight to <code className="rounded bg-muted px-1.5 py-0.5 font-mono">{"<folder>/2026-06-01/"}</code> with no local copy. This app can only see files it creates.
              </p>
            </div>
            <DriveConnect drive={p.drive} onChange={p.onDrive} />
          </div>
        )}

        <div className="flex flex-wrap items-end justify-between gap-4 border-t border-border pt-4">
          <div>
            <Label htmlFor="workers">Parallel transfers</Label>
            <Select id="workers" value={p.workers} onChange={(e) => p.onWorkers(Number(e.target.value))} disabled={p.locked}>
              {Array.from({ length: p.maxWorkers }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n}</option>)}
            </Select>
          </div>
          <Button size="lg" onClick={p.onSearch} disabled={p.searching || p.locked}>
            {p.searching ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : <Search className="size-4" aria-hidden="true" />}
            {p.searching ? "Searching…" : "Find videos"}
          </Button>
        </div>
      </CardBody>
    </Card>
  );
}
