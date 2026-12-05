import { useCallback, useEffect, useState } from "react";
import { Download, Monitor, Moon, Sun } from "lucide-react";
import { TokenCard } from "@/components/TokenCard";
import { DestinationCard } from "@/components/DestinationCard";
import { VideoList } from "@/components/VideoList";
import { TransferView } from "@/components/TransferView";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { useToken } from "@/hooks/useToken";
import { useSelection } from "@/hooks/useSelection";
import { useProgress } from "@/hooks/useProgress";
import { usePersisted } from "@/hooks/usePersisted";
import { useTheme } from "@/hooks/useTheme";
import { ApiError, cancelTransfer, errorMessage, getInfo, rerunTransfer, searchVideos, startTransfer } from "@/lib/api";
import { yesterday } from "@/lib/format";
import type { DriveState, Info, Mode, Video } from "@/lib/types";

export default function App() {
  const { toast } = useToast();
  const { theme, cycle } = useTheme();
  const tok = useToken();
  const { progress, error: progressError, refresh } = useProgress();

  const [info, setInfo] = useState<Info | null>(null);
  const [drive, setDrive] = useState<DriveState | null>(null);
  const [date, setDate] = useState(yesterday());
  const [mode, setMode] = usePersisted<Mode>("mode", "local");
  // "" / 0 mean "not chosen yet": fall back to the server's defaults without persisting them.
  const [destPref, setDest] = usePersisted<string>("dest", "");
  const [driveDestPref, setDriveDest] = usePersisted<string>("driveDest", "");
  const [workersPref, setWorkers] = usePersisted<number>("workers", 0);
  const dest = destPref || info?.defaultDest || "";
  const driveDest = driveDestPref || info?.defaultDriveDest || "GoPro-Videos";
  const workers = workersPref || info?.defaultWorkers || 3;

  const [videos, setVideos] = useState<Video[]>([]);
  const [searching, setSearching] = useState(false);
  const [starting, setStarting] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [showList, setShowList] = useState(true);   // false = show the transfer view instead
  const sel = useSelection(videos);

  // First load: server defaults + pick up a transfer that is already running or finished.
  useEffect(() => {
    void (async () => {
      try {
        const i = await getInfo();
        setInfo(i);
        setDrive(i.gdrive);
      } catch (e) {
        toast("error", errorMessage(e));
      }
      const p = await refresh();
      if (p?.files.length) setShowList(false);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => { if (progressError) toast("error", progressError); }, [progressError, toast]);
  useEffect(() => { if (!progress?.running) setCancelling(false); }, [progress?.running]);

  const onDrive = useCallback((d: DriveState) => setDrive(d), []);

  /** A call told us GoPro rejected the token: reflect it in the token card. */
  const handleError = useCallback((e: unknown) => {
    const msg = errorMessage(e);
    if (e instanceof ApiError && e.code === "rejected") tok.reject(msg);
    toast("error", msg);
  }, [tok, toast]);

  const search = async () => {
    if (!tok.token) { toast("error", "Paste your GoPro access token first."); return; }
    setSearching(true);
    try {
      const r = await searchVideos(tok.token, date);
      if (!r.items.length) { toast("info", `No videos found on ${date}.`); setVideos([]); return; }
      setVideos(r.items);
      setShowList(true);
    } catch (e) { handleError(e); } finally { setSearching(false); }
  };

  const start = async () => {
    if (!tok.token) { toast("error", "Paste your GoPro access token first (it isn't stored, so it's needed after a reload)."); return; }
    setStarting(true);
    try {
      await startTransfer({
        token: tok.token, date, mode, items: sel.picked, workers,
        dest: mode === "gdrive" ? driveDest : dest,
      });
      await refresh();
      setShowList(false);
    } catch (e) { handleError(e); } finally { setStarting(false); }
  };

  const rerun = async () => {
    if (!tok.token) { toast("error", "Paste a (fresh) GoPro access token in step 1, then click Run again."); return; }
    try {
      await rerunTransfer(tok.token);
      await refresh();
    } catch (e) { handleError(e); }
  };

  const cancel = async () => {
    setCancelling(true);
    try { await cancelTransfer(); } catch (e) { setCancelling(false); toast("error", errorMessage(e)); }
  };

  const running = progress?.running ?? false;
  const showTransfer = !!progress && (!showList || running);
  const ThemeIcon = theme === "dark" ? Moon : theme === "light" ? Sun : Monitor;

  return (
    <div className="mx-auto max-w-3xl px-4 pb-16 pt-8">
      <header className="mb-6 flex items-center gap-4">
        <div className="grid size-12 shrink-0 place-items-center rounded-2xl bg-primary text-primary-foreground shadow-sm" aria-hidden="true">
          <Download className="size-6" />
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold tracking-tight">GoPro Downloader</h1>
          <p className="text-sm text-muted-foreground">Copy one day of your GoPro cloud videos to a drive or straight to Google Drive. Resumable and size-verified.</p>
        </div>
        <Button variant="ghost" size="sm" onClick={cycle} aria-label={`Theme: ${theme}. Click to change.`} title={`Theme: ${theme}`}>
          <ThemeIcon className="size-4" aria-hidden="true" />
        </Button>
      </header>

      <main className="space-y-4">
        <TokenCard raw={tok.raw} onChange={tok.setToken} status={tok.status} onTest={(v) => void tok.test(v)} />

        <DestinationCard
          date={date} onDate={setDate}
          mode={mode} onMode={setMode}
          dest={dest} onDest={setDest}
          driveDest={driveDest} onDriveDest={setDriveDest}
          workers={workers} maxWorkers={info?.maxWorkers ?? 8} onWorkers={setWorkers}
          volumes={info?.volumes ?? []}
          drive={drive} onDrive={onDrive}
          searching={searching} onSearch={() => void search()} locked={running}
        />

        {showTransfer && progress ? (
          <TransferView
            progress={progress} onCancel={() => void cancel()} onRerun={() => void rerun()}
            onBack={() => setShowList(true)} canGoBack={videos.length > 0} cancelling={cancelling}
          />
        ) : videos.length > 0 ? (
          <VideoList
            videos={videos} mode={mode}
            isSelected={sel.isSelected} onToggle={sel.toggle} onAll={sel.selectAll} onNone={sel.selectNone}
            count={sel.count} size={sel.size} onStart={() => void start()} starting={starting}
          />
        ) : null}
      </main>

      <footer className="mt-8 text-center text-xs text-muted-foreground">
        Runs only on this computer (127.0.0.1) · Uses GoPro's unofficial web API, which may change without notice.
      </footer>
    </div>
  );
}
