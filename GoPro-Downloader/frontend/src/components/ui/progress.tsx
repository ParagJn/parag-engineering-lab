import { cn } from "@/lib/utils";

export type Tone = "primary" | "success" | "warning" | "danger";
const tones: Record<Tone, string> = {
  primary: "bg-primary", success: "bg-success", warning: "bg-warning", danger: "bg-danger",
};

export function Progress({
  value, tone = "primary", className, label,
}: { value: number; tone?: Tone; className?: string; label?: string }) {
  const pct = Math.max(0, Math.min(100, Number.isFinite(value) ? value : 0));
  return (
    <div
      role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(pct)}
      className={cn("h-2 w-full overflow-hidden rounded-full bg-muted", className)}
    >
      <div
        className={cn("h-full rounded-full transition-[width] duration-300 ease-out motion-reduce:transition-none", tones[tone])}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
