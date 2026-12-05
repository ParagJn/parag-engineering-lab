import { CloudUpload, Download, Film } from "lucide-react";
import { Card, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { fmtBytes, plural } from "@/lib/format";
import type { Mode, Video } from "@/lib/types";

interface Props {
  videos: Video[];
  mode: Mode;
  isSelected: (id: string) => boolean;
  onToggle: (id: string) => void;
  onAll: () => void;
  onNone: () => void;
  count: number;
  size: number;
  onStart: () => void;
  starting: boolean;
}

export function VideoList({ videos, mode, isSelected, onToggle, onAll, onNone, count, size, onStart, starting }: Props) {
  const total = videos.reduce((s, v) => s + v.size, 0);
  const up = mode === "gdrive";
  return (
    <Card aria-labelledby="h-videos">
      <CardHeader
        id="h-videos" step={3} icon={<Film className="size-4" />}
        title={`${plural(videos.length, "video")} found · ${fmtBytes(total)}`}
        aside={
          <div className="flex shrink-0 gap-1">
            <Button variant="ghost" size="sm" onClick={onAll} disabled={count === videos.length}>Select all</Button>
            <Button variant="ghost" size="sm" onClick={onNone} disabled={count === 0}>None</Button>
          </div>
        }
      />
      <ul className="divide-y divide-border">
        {videos.map((v) => {
          const on = isSelected(v.id);
          return (
            <li key={v.id}>
              <label className={cn("flex cursor-pointer items-center gap-3 px-5 py-3 transition hover:bg-muted/60", !on && "opacity-55")}>
                <input
                  type="checkbox" checked={on} onChange={() => onToggle(v.id)}
                  aria-label={`Include ${v.filename}`}
                  className="size-[18px] shrink-0 cursor-pointer accent-[var(--primary)]"
                />
                <Film className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                <span className="min-w-0 flex-1 truncate text-sm font-semibold">{v.filename}</span>
                <span className="shrink-0 font-mono text-xs text-muted-foreground">{v.time}</span>
                <span className="w-20 shrink-0 text-right text-sm text-muted-foreground">{fmtBytes(v.size)}</span>
              </label>
            </li>
          );
        })}
      </ul>

      <div className="sticky bottom-0 flex flex-wrap items-center justify-between gap-3 rounded-b-2xl border-t border-border bg-card/95 px-5 py-3.5 backdrop-blur">
        <p className="text-sm text-muted-foreground" aria-live="polite">
          <b className="text-foreground">{count}</b> of {videos.length} selected · {fmtBytes(size)}
        </p>
        <Button size="lg" onClick={onStart} disabled={count === 0 || starting}>
          {up ? <CloudUpload className="size-4" aria-hidden="true" /> : <Download className="size-4" aria-hidden="true" />}
          {count === 0 ? "Select at least one file" : up ? `Upload ${plural(count, "file")} to Drive` : `Download ${plural(count, "file")}`}
        </Button>
      </div>
    </Card>
  );
}
