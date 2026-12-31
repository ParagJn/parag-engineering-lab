import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Card({ className, ...props }: HTMLAttributes<HTMLElement>) {
  return <section className={cn("rounded-2xl border border-border bg-card shadow-sm", className)} {...props} />;
}

export function CardHeader({
  step, icon, title, aside, id,
}: { step: number | ReactNode; icon?: ReactNode; title: ReactNode; aside?: ReactNode; id?: string }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-border px-5 py-3.5">
      <h2 id={id} className="flex min-w-0 items-center gap-2.5 text-[15px] font-semibold">
        <span className="grid size-6 shrink-0 place-items-center rounded-full bg-primary text-xs font-bold text-primary-foreground">{step}</span>
        {icon ? <span className="text-muted-foreground" aria-hidden="true">{icon}</span> : null}
        <span className="truncate">{title}</span>
      </h2>
      {aside}
    </div>
  );
}

export const CardBody = ({ className, ...props }: HTMLAttributes<HTMLDivElement>) => (
  <div className={cn("px-5 py-4", className)} {...props} />
);
