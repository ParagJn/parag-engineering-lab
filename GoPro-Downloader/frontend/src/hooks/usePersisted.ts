import { useCallback, useState } from "react";

/** useState that remembers harmless preferences (paths, counts) in localStorage. Never used for tokens. */
export function usePersisted<T extends string | number>(key: string, initial: T): [T, (v: T) => void] {
  const [value, setValue] = useState<T>(() => {
    try {
      const s = localStorage.getItem("gp:" + key);
      if (s === null) return initial;
      if (typeof initial === "number") {
        const n = Number(s);
        return (Number.isFinite(n) ? n : initial) as T;
      }
      return s as T;
    } catch {
      return initial;
    }
  });
  const set = useCallback((v: T) => {
    setValue(v);
    try {
      localStorage.setItem("gp:" + key, String(v));
    } catch { /* storage unavailable */ }
  }, [key]);
  return [value, set];
}
