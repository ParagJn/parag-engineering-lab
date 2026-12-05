import { useRef, useState } from "react";
import { CheckCircle2, ExternalLink, KeyRound, Loader2, ShieldCheck, TriangleAlert } from "lucide-react";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import type { TokenStatus } from "@/hooks/useToken";

interface Props {
  raw: string;
  onChange: (v: string) => void;
  status: TokenStatus;
  onTest: (value: string) => void;
}

const STEPS = [
  <>Open <a className="font-medium text-primary underline-offset-2 hover:underline" href="https://gopro.com/media-library" target="_blank" rel="noopener noreferrer">gopro.com/media-library<ExternalLink className="ml-1 inline size-3" aria-hidden="true" /></a> in Chrome and log in.</>,
  <>Open DevTools: <kbd className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">⌥⌘I</kbd> (Mac) or <kbd className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">F12</kbd>.</>,
  <>Go to <b>Application</b> → <b>Cookies</b> → <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">https://gopro.com</code>.</>,
  <>Find <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">gp_access_token</code>, double-click its <b>Value</b> and copy it.</>,
];

export function TokenCard({ raw, onChange, status, onTest }: Props) {
  const [editing, setEditing] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const verified = status.state === "valid" && !editing;

  if (verified) {
    return (
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5">
          <div className="flex min-w-0 items-center gap-2.5">
            <span className="grid size-6 shrink-0 place-items-center rounded-full bg-success text-primary-foreground" aria-hidden="true"><CheckCircle2 className="size-4" /></span>
            <p className="text-sm font-semibold">
              GoPro token verified
              <span className="ml-2 font-normal text-muted-foreground">
                {status.state === "valid" && status.items ? `${status.items.toLocaleString()} items in your library` : "library is empty"}
              </span>
            </p>
          </div>
          <Button variant="ghost" size="sm" onClick={() => setEditing(true)}>Change token</Button>
        </div>
      </Card>
    );
  }

  return (
    <Card aria-labelledby="h-token">
      <CardHeader id="h-token" step={1} icon={<KeyRound className="size-4" />} title="Get your GoPro access token" />
      <CardBody>
        <ol className="mb-4 space-y-1.5 text-sm">
          {STEPS.map((s, i) => (
            <li key={i} className="flex gap-2.5">
              <span className="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-muted text-[11px] font-bold text-muted-foreground" aria-hidden="true">{i + 1}</span>
              <span>{s}</span>
            </li>
          ))}
        </ol>

        <Label htmlFor="token">Access token</Label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <Input
            id="token" ref={inputRef} type="password" autoComplete="off" autoCapitalize="off" spellCheck={false}
            placeholder="Paste the gp_access_token value here" value={raw}
            onChange={(e) => onChange(e.target.value)}
            onPaste={() => window.setTimeout(() => { if (inputRef.current) { onTest(inputRef.current.value); setEditing(false); } }, 0)}
            onKeyDown={(e) => { if (e.key === "Enter") { onTest(e.currentTarget.value); setEditing(false); } }}
            aria-describedby="token-status"
          />
          <Button variant="outline" onClick={() => { onTest(raw); setEditing(false); }} disabled={status.state === "testing"} className="sm:w-36">
            {status.state === "testing" ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : <ShieldCheck className="size-4" aria-hidden="true" />}
            Test token
          </Button>
        </div>

        <div id="token-status" role="status" aria-live="polite" className="min-h-6">
          {status.state === "testing" && <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" aria-hidden="true" />Checking with GoPro…</p>}
          {status.state === "invalid" && <p className="mt-2 flex items-start gap-2 text-sm font-semibold text-danger"><TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" /><span>{status.message}</span></p>}
        </div>

        <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
          Kept in this page's memory only and sent to the app on your computer. It is never saved to disk, so paste it again after a reload.
          Tokens expire. It also works as a login for your GoPro account, so log out of gopro.com when you're finished.
        </p>
      </CardBody>
    </Card>
  );
}
