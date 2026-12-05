import { useCallback, useRef, useState } from "react";
import { errorMessage, testToken } from "@/lib/api";

export type TokenStatus =
  | { state: "idle" }
  | { state: "testing" }
  | { state: "valid"; items: number }
  | { state: "invalid"; message: string };

/** Holds the GoPro token in memory only (never persisted) and tests it against GoPro. */
export function useToken() {
  const [raw, setRaw] = useState("");
  const [status, setStatus] = useState<TokenStatus>({ state: "idle" });
  const seq = useRef(0);          // discards results of superseded tests
  const testedFor = useRef("");   // the exact value the latest test ran for

  const setToken = useCallback((value: string) => {
    if (value.trim() !== testedFor.current) {   // editing invalidates; echoing a tested value does not
      seq.current++;
      setStatus({ state: "idle" });
    }
    setRaw(value);
  }, []);

  const test = useCallback(async (value: string): Promise<boolean> => {
    const t = value.trim();
    if (!t) {
      setStatus({ state: "invalid", message: "Paste your access token first." });
      return false;
    }
    const mine = ++seq.current;
    testedFor.current = t;
    setStatus({ state: "testing" });
    try {
      const r = await testToken(t);
      if (mine !== seq.current) return false;
      setStatus({ state: "valid", items: r.items });
      return true;
    } catch (e) {
      if (mine !== seq.current) return false;
      setStatus({ state: "invalid", message: errorMessage(e) });
      return false;
    }
  }, []);

  /** Another call (search / download) learned the token was rejected. */
  const reject = useCallback((message: string) => setStatus({ state: "invalid", message }), []);

  return { token: raw.trim(), raw, setToken, status, test, reject };
}
