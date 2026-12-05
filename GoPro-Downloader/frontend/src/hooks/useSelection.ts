import { useCallback, useEffect, useMemo, useState } from "react";
import type { Video } from "@/lib/types";

/** Which found videos are ticked. Everything is ticked by default (we track what is UNticked). */
export function useSelection(videos: Video[]) {
  const [unchecked, setUnchecked] = useState<Set<string>>(() => new Set());

  useEffect(() => setUnchecked(new Set()), [videos]);   // a new search ticks everything again

  const isSelected = useCallback((id: string) => !unchecked.has(id), [unchecked]);
  const toggle = useCallback((id: string) => {
    setUnchecked((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }, []);
  const selectAll = useCallback(() => setUnchecked(new Set()), []);
  const selectNone = useCallback(() => setUnchecked(new Set(videos.map((v) => v.id))), [videos]);

  const picked = useMemo(() => videos.filter((v) => !unchecked.has(v.id)), [videos, unchecked]);
  const size = useMemo(() => picked.reduce((s, v) => s + v.size, 0), [picked]);

  return { isSelected, toggle, selectAll, selectNone, picked, count: picked.length, size };
}
