import { useCallback, useEffect, useState } from "react";
import { Camera, Download, Laptop, Monitor, Moon, Sun } from "lucide-react";
import { TokenCard } from "@/components/TokenCard";
import { DestinationCard } from "@/components/DestinationCard";
import { VideoList } from "@/components/VideoList";
import { UploadCard } from "@/components/UploadCard";
import { TransferView } from "@/components/TransferView";
import { Segmented } from "@/components/ui/segmented";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { useToken } from "@/hooks/useToken";
import { useSelection } from "@/hooks/useSelection";
import { useProgress } from "@/hooks/useProgress";
import { usePersisted } from "@/hooks/usePersisted";
import { useTheme } from "@/hooks/useTheme";
import { useUploadPicker } from "@/hooks/useUploadPicker";
import {
  ApiError, cancelTransfer, errorMessage, getInfo, rerunTransfer, rerunUpload, searchVideos, startTransfer, startUpload,
} from "@/lib/api";
import { yesterday } from "@/lib/format";
import type { DriveState, Info, Mode, Policy, Source, Video } from "@/lib/types";

export default function App() {
  const { toast } = useToast();
  const { theme, cycle } = useTheme();
  const tok = useToken();
  const picker = useUploadPicker();
  const { progress, error: progressError, refresh } = useProgress();

  const [info, setInfo] = useState<Info | null>(null);
  const [drive, setDrive] = useState<DriveState | null>(null);
  const [source, setSource] = usePersisted<Source>("source", "gopro");
  const [date, setDate] = useState(yesterday());
  const [mode, setMode] = usePersisted<Mode>("mode", "local");
  // "" / 0 mean "not chosen yet": fall back to the server's defaults without persisting them.
  const [destPref, setDest] = usePersisted<string>("dest", "");
  const [driveDestPref, setDriveDest] = usePersisted<string>("driveDest", "");
  const [uploadDestPref, setUploadDest] = usePersisted<string>("uploadDest", "");
  const [workersPref, setWorkers] = usePersisted<number>("workers", 0);
  const [policy, setPolicy] = usePersisted<Policy>("policy", "skip");
  const dest = destPref || info?.defaultDest || "";
  const driveDest = driveDestPref || info?.defaultDriveDest || "GoPro-Videos";
  const uploadDest = uploadDestPref || info?.defaultUploadDest || "Uploads";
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
      if (p?.files.length) {
        setSource(p.kind === "upload" ? "upload" : "gopro");
        setShowList(false);
      }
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

  // ---- GoPro source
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

  // ---- Upload-from-this-computer source
  const upload = async () => {
    setStarting(true);
    try {
      await startUpload({ paths: picker.paths, dest: uploadDest, policy, workers, includeHidden: picker.includeHidden });
      await refresh();
      setShowList(false);
    } catch (e) { handleError(e); } finally { setStarting(false); }
  };

  const running = progress?.running ?? false;
  const kind: Source = progress?.kind === "upload" ? "upload" : "gopro";

  const rerun = async () => {
    try {
      if (kind === "upload") {
        await rerunUpload();
      } else {
        if (!tok.token) { toast("error", "Paste a (fresh) GoPro access token in step 1, then click Run again."); return; }
        await rerunTransfer(tok.token);
      }
      await refresh();
    } catch (e) { handleError(e); }
  };

  const cancel = async () => {
    setCancelling(true);
    try { await cancelTransfer(); } catch (e) { setCancelling(false); toast("error", errorMessage(e)); }
  };

  const showTransfer = !!progress && kind === source && (!showList || running);
  const otherRunning = running && !!progress && kind !== source;
  const ThemeIcon = theme === "dark" ? Moon : theme === "light" ? Sun : Monitor;

  return (
    <div className="mx-auto max-w-3xl px-4 pb-16 pt-8">
      <header className="mb-5 flex items-center gap-4">
        <div className="grid size-12 shrink-0 place-items-center rounded-2xl bg-primary text-primary-foreground shadow-sm" aria-hidden="true">
          <Download className="size-6" />
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold tracking-tight">GoPro Downloader</h1>
          <p className="text-sm text-muted-foreground">
            {source === "gopro"
              ? "Copy one day of your GoPro cloud videos to a drive or straight to Google Drive. Resumable and size-verified."
              : "Upload files and folders from this computer to Google Drive. Folder structure kept, every file verified."}
          </p>
        </div>
        <Button variant="ghost" size="sm" onClick={cycle} aria-label={`Theme: ${theme}. Click to change.`} title={`Theme: ${theme}`}>
          <ThemeIcon className="size-4" aria-hidden="true" />
        </Button>
      </header>

      <div className="mb-4">
        <Segmented<Source>
          name="source" label="Where are the files coming from?" value={source}
          onChange={(s) => { setSource(s); setShowList(true); }}
          options={[
            { value: "gopro", label: "From GoPro cloud", icon: <Camera className="size-4" aria-hidden="true" /> },
            { value: "upload", label: "From this computer", icon: <Laptop className="size-4" aria-hidden="true" /> },
          ]}
        />
      </div>

      {otherRunning && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-primary/40 bg-primary/10 px-4 py-3 text-sm" role="status">
          <span>A {kind === "upload" ? "computer upload" : "GoPro transfer"} is in progress. Only one transfer runs at a time.</span>
          <Button size="sm" variant="outline" onClick={() => { setSource(kind); setShowList(false); }}>View it</Button>
        </div>
      )}

      <main className="space-y-4">
        {source === "gopro" ? (
          <>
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
          </>
        ) : showTransfer && progress ? (
          <TransferView
            step={2} progress={progress} onCancel={() => void cancel()} onRerun={() => void rerun()}
            onBack={() => setShowList(true)} canGoBack={picker.paths.length > 0} cancelling={cancelling}
          />
        ) : (
          <UploadCard
            picker={picker} canPick={info?.canPick ?? false} home={info?.home}
            driveDest={uploadDest} onDriveDest={setUploadDest}
            policy={policy} onPolicy={setPolicy}
            workers={workers} maxWorkers={info?.maxWorkers ?? 8} onWorkers={setWorkers}
            drive={drive} onDrive={onDrive}
            starting={starting} onStart={() => void upload()} locked={running}
          />
        )}
      </main>

      <footer className="mt-8 text-center text-xs text-muted-foreground">
        Runs only on this computer (127.0.0.1){source === "gopro" ? " · Uses GoPro's unofficial web API, which may change without notice." : " · Files are read from disk and sent straight to Google Drive."}
      </footer>
    </div>
  );
}
