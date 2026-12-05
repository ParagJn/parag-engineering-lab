import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import { cn } from "@/lib/utils";

type Kind = "success" | "error" | "info";
interface ToastItem { id: number; kind: Kind; message: string }
interface Ctx { toast: (kind: Kind, message: string) => void }

const ToastCtx = createContext<Ctx>({ toast: () => undefined });
export const useToast = () => useContext(ToastCtx);

const icons = { success: CheckCircle2, error: AlertCircle, info: Info } as const;
const tone: Record<Kind, string> = { success: "text-success", error: "text-danger", info: "text-primary" };

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const next = useRef(1);
  const timers = useRef(new Map<number, number>());

  const dismiss = useCallback((id: number) => {
    window.clearTimeout(timers.current.get(id));
    timers.current.delete(id);
    setItems((l) => l.filter((t) => t.id !== id));
  }, []);

  const toast = useCallback((kind: Kind, message: string) => {
    const id = next.current++;
    setItems((l) => [...l.slice(-3), { id, kind, message }]);
    timers.current.set(id, window.setTimeout(() => dismiss(id), kind === "error" ? 9000 : 5000));
  }, [dismiss]);

  useEffect(() => () => timers.current.forEach((t) => window.clearTimeout(t)), []);
  const value = useMemo(() => ({ toast }), [toast]);

  return (
    <ToastCtx.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-4" aria-live="polite">
        {items.map((t) => {
          const Icon = icons[t.kind];
          return (
            <div
              key={t.id} role={t.kind === "error" ? "alert" : "status"}
              className="pointer-events-auto flex w-full max-w-md items-start gap-3 rounded-xl border border-border bg-card px-4 py-3 text-sm shadow-lg"
            >
              <Icon className={cn("mt-0.5 size-4 shrink-0", tone[t.kind])} aria-hidden="true" />
              <p className="min-w-0 flex-1 break-words">{t.message}</p>
              <button type="button" onClick={() => dismiss(t.id)} aria-label="Dismiss" className="text-muted-foreground hover:text-foreground">
                <X className="size-4" aria-hidden="true" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastCtx.Provider>
  );
}
