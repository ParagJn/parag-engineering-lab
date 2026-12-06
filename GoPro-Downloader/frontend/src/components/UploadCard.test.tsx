import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { UploadCard } from "./UploadCard";
import type { UploadPicker } from "@/hooks/useUploadPicker";
import type { ScanResult } from "@/lib/types";

const SCAN: ScanResult = {
  roots: [{ path: "/Users/me/Trip", name: "Trip", dir: true, files: 3, bytes: 5_000_000 }],
  skipped: { hidden: 2, links: 1, protected: 1, junk: 4, special: 0, unreadable: 0 },
  folders: 2, bytes: 5_000_000, count: 3, truncated: false, sample: [],
};

function picker(over: Partial<UploadPicker> = {}): UploadPicker {
  return {
    paths: [], add: vi.fn(), remove: vi.fn(), clear: vi.fn(), pick: vi.fn(), picking: false, scan: null, scanning: false,
    error: "", includeHidden: false, setIncludeHidden: vi.fn(), ...over,
  } as UploadPicker;
}

const base = (p: UploadPicker, extra: Partial<Parameters<typeof UploadCard>[0]> = {}) => (
  <UploadCard
    picker={p} canPick home="/Users/me" driveDest="Uploads" onDriveDest={vi.fn()} policy="skip" onPolicy={vi.fn()}
    workers={3} maxWorkers={8} onWorkers={vi.fn()} drive={{ hasClient: true, connected: true }} onDrive={vi.fn()}
    starting={false} onStart={vi.fn()} locked={false} {...extra}
  />
);

describe("UploadCard", () => {
  it("offers folder and file choosers and keeps Upload disabled until something is chosen", () => {
    const p = picker();
    render(base(p));
    fireEvent.click(screen.getByRole("button", { name: /choose folders/i }));
    expect(p.pick).toHaveBeenCalledWith("folders");
    fireEvent.click(screen.getByRole("button", { name: /choose files/i }));
    expect(p.pick).toHaveBeenCalledWith("files");
    expect(screen.getByRole("button", { name: /upload to drive/i })).toBeDisabled();
  });

  it("shows what was chosen, the totals and what is left out automatically", () => {
    render(base(picker({ paths: ["/Users/me/Trip"], scan: SCAN })));
    expect(screen.getByText("Trip", { selector: "span.font-semibold" })).toBeInTheDocument();
    expect(screen.getAllByText(/3 files · 4\.8 MB/).length).toBeGreaterThanOrEqual(2);   // folder row, summary, footer
    expect(screen.getByText(/Left out automatically/)).toHaveTextContent(/2 hidden, 1 shortcuts\/links, 1 credential or key files, 4 system junk/);
    expect(screen.getByText(/never uploaded/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /upload 3 files to drive/i })).toBeEnabled();
  });

  it("removes one selected item", () => {
    const p = picker({ paths: ["/Users/me/Trip"], scan: SCAN });
    render(base(p));
    fireEvent.click(screen.getByRole("button", { name: /remove trip/i }));
    expect(p.remove).toHaveBeenCalledWith("/Users/me/Trip");
  });

  it("adds a typed path (expanding ~) on Enter", () => {
    const p = picker();
    render(base(p));
    const box = screen.getByLabelText(/type \/ paste a path/i);
    fireEvent.change(box, { target: { value: "~/Movies/Trip" } });
    fireEvent.keyDown(box, { key: "Enter" });
    expect(p.add).toHaveBeenCalledWith(["/Users/me/Movies/Trip"]);
  });

  it("blocks upload and explains when Google Drive is not connected", () => {
    render(base(picker({ paths: ["/Users/me/Trip"], scan: SCAN }), { drive: { hasClient: true, connected: false } }));
    expect(screen.getByText(/Connect Google Drive to continue/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /upload 3 files to drive/i })).toBeDisabled();
  });

  it("shows scan errors and an empty-result message", () => {
    const { rerender } = render(base(picker({ paths: ["/nope"], error: "Not found: nope" })));
    expect(screen.getByRole("alert")).toHaveTextContent("Not found: nope");
    rerender(base(picker({ paths: ["/Users/me/Empty"], scan: { ...SCAN, count: 0, bytes: 0, folders: 1 } })));
    expect(screen.getByText(/Nothing to upload in this selection/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /upload to drive/i })).toBeDisabled();
  });

  it("tells the user the chooser needs macOS when it is unavailable", () => {
    render(base(picker(), { canPick: false }));
    expect(screen.getByRole("button", { name: /choose folders/i })).toBeDisabled();
    expect(screen.getByText(/needs macOS/)).toBeInTheDocument();
  });

  it("locks everything while a transfer is running", () => {
    render(base(picker({ paths: ["/Users/me/Trip"], scan: SCAN }), { locked: true }));
    expect(screen.getByRole("button", { name: /choose folders/i })).toBeDisabled();
    expect(screen.queryByRole("button", { name: /remove trip/i })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /upload 3 files to drive/i })).toBeDisabled();
  });

  it("explains how existing Drive files are handled", () => {
    render(base(picker()));
    expect(screen.getByText(/Identical files \(same content\) are always skipped/)).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /keep the drive copy/i })).toBeChecked();
  });
});
