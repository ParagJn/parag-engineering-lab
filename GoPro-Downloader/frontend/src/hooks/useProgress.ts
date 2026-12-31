import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage, getProgress } from "@/lib/api";
import type { TransferProgress } from "@/lib/types";

/** Polls the transfer progress while a transfer is running. */
export function useProgress() {
  const [progress, setProgress] = useState<TransferProgress | null>(null);
  const [error, setError] = useState("");
  const inflight = useRef(false);

  const refresh = useCallback(async (): Promise<TransferProgress | null> => {
    if (inflight.current) return null;
    inflight.current = true;
    try {
      const p = await getProgress();
      setError("");
      setProgress(p.files.length ? p : null);
      return p;
    } catch (e) {
      setError(errorMessage(e));
      return null;
    } finally {
      inflight.current = false;
    }
  }, []);

  const running = progress?.running ?? false;
  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => void refresh(), 800);
    return () => window.clearInterval(id);
  }, [running, refresh]);

  return { progress, error, refresh };
}
