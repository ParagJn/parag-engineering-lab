import { useEffect, useRef } from "react";
import { Cloud, CloudOff, FileJson, Link2, Unplug } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { DriveState } from "@/lib/types";
import { disconnectDrive, driveAuthUrl, errorMessage, getInfo, saveDriveClient } from "@/lib/api";
import { useToast } from "@/components/ui/toast";

interface Props {
  drive: DriveState | null;
  onChange: (d: DriveState) => void;
}

export function DriveConnect({ drive, onChange }: Props) {
  const { toast } = useToast();
  const fileRef = useRef<HTMLInputElement>(null);
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => () => window.clearInterval(timer.current), []);
  useEffect(() => {                                  // re-check when returning from the Google sign-in tab
    const onFocus = () => void getInfo().then((i) => onChange(i.gdrive)).catch(() => undefined);
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [onChange]);

  const loadJson = async (file: File | undefined) => {
    if (!file) return;
    try {
      const r = await saveDriveClient(JSON.parse(await file.text()));
      onChange(r.gdrive);
      toast("success", "OAuth client loaded.");
    } catch (e) {
      toast("error", e instanceof SyntaxError ? "That file isn't valid JSON." : errorMessage(e));
    }
    if (fileRef.current) fileRef.current.value = "";
  };

  const connect = async () => {
    try {
      const { url } = await driveAuthUrl();
      window.open(url, "_blank", "noopener");
      let tries = 0;                                  // poll while the sign-in tab is open
      window.clearInterval(timer.current);
      timer.current = window.setInterval(async () => {
        try {
          const info = await getInfo();
          onChange(info.gdrive);
          if (info.gdrive.connected || ++tries > 90) window.clearInterval(timer.current);
        } catch { /* keep trying */ }
      }, 2000);
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  const disconnect = async () => {
    try {
      onChange((await disconnectDrive()).gdrive);
      toast("info", "Disconnected from Google Drive.");
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-background px-4 py-3">
      <div className="flex items-center gap-2.5 text-sm">
        {drive?.connected ? <Cloud className="size-4 text-success" aria-hidden="true" /> : <CloudOff className="size-4 text-muted-foreground" aria-hidden="true" />}
        <span className={drive?.connected ? "font-semibold text-success" : "text-muted-foreground"}>
          {drive?.connected ? "Connected to Google Drive" : drive?.hasClient ? "OAuth client loaded - sign in to connect" : "Load your Google OAuth client JSON to connect"}
        </span>
      </div>
      <div className="flex flex-wrap gap-2">
        <input ref={fileRef} type="file" accept=".json,application/json" className="hidden" onChange={(e) => void loadJson(e.target.files?.[0])} />
        {!drive?.connected && (
          <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()}>
            <FileJson className="size-3.5" aria-hidden="true" />{drive?.hasClient ? "Replace JSON" : "Load OAuth JSON"}
          </Button>
        )}
        {!drive?.connected && drive?.hasClient && (
          <Button size="sm" onClick={() => void connect()}><Link2 className="size-3.5" aria-hidden="true" />Connect Google Drive</Button>
        )}
        {drive?.connected && (
          <Button variant="ghost" size="sm" onClick={() => void disconnect()}><Unplug className="size-3.5" aria-hidden="true" />Disconnect</Button>
        )}
      </div>
    </div>
  );
}
