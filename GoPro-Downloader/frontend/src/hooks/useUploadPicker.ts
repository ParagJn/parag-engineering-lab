import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage, pickLocal, scanLocal } from "@/lib/api";
import type { ScanResult } from "@/lib/types";

/** The files/folders chosen for upload, plus a scan summary (counts, size, what will be skipped). */
export function useUploadPicker() {
  const [paths, setPaths] = useState<string[]>([]);
  const [includeHidden, setIncludeHidden] = useState(false);
  const [scan, setScan] = useState<ScanResult | null>(null);
  const [scanning, setScanning] = useState(false);
  const [picking, setPicking] = useState(false);
  const [error, setError] = useState("");
  const seq = useRef(0);

  useEffect(() => {                                     // rescan whenever the choice changes
    if (paths.length === 0) { setScan(null); setError(""); return; }
    const mine = ++seq.current;
    setScanning(true);
    setError("");
    scanLocal(paths, includeHidden)
      .then((r) => { if (mine === seq.current) setScan(r); })
      .catch((e) => { if (mine === seq.current) { setScan(null); setError(errorMessage(e)); } })
      .finally(() => { if (mine === seq.current) setScanning(false); });
  }, [paths, includeHidden]);

  const add = useCallback((more: string[]) => {
    setPaths((cur) => {
      const next = [...cur];
      for (const p of more) if (p && !next.includes(p)) next.push(p);
      return next.slice(0, 200);
    });
  }, []);

  const pick = useCallback(async (kind: "files" | "folders") => {
    setPicking(true);
    setError("");
    try {
      add((await pickLocal(kind)).paths);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setPicking(false);
    }
  }, [add]);

  const remove = useCallback((p: string) => setPaths((cur) => cur.filter((x) => x !== p)), []);
  const clear = useCallback(() => setPaths([]), []);

  return { paths, add, remove, clear, pick, picking, scan, scanning, error, includeHidden, setIncludeHidden };
}

export type UploadPicker = ReturnType<typeof useUploadPicker>;
