import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export interface SegOption<T extends string> { value: T; label: string; icon?: ReactNode }

/** Accessible radio-group styled as a segmented control. */
export function Segmented<T extends string>({
  name, label, value, options, onChange,
}: { name: string; label: string; value: T; options: SegOption<T>[]; onChange: (v: T) => void }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex rounded-xl bg-muted p-1">
      {options.map((o) => (
        <label
          key={o.value}
          className={cn(
            "relative inline-flex cursor-pointer select-none items-center gap-2 rounded-lg px-3.5 py-1.5 text-[13px] font-semibold transition",
            "has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring",
            value === o.value ? "bg-card text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground",
          )}
        >
          <input
            type="radio" name={name} value={o.value} checked={value === o.value}
            onChange={() => onChange(o.value)} className="absolute size-px opacity-0"
          />
          {o.icon}
          {o.label}
        </label>
      ))}
    </div>
  );
}
