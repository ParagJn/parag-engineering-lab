import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TransferView } from "./TransferView";
import type { FileState, TransferProgress } from "@/lib/types";

const f = (o: Partial<FileState>): FileState => ({
  id: "i", name: "GX010001.MP4", status: "pending", bytes: 0, total: 1000, speed: 0, error: "", verified: false, ...o,
});
const prog = (o: Partial<TransferProgress>): TransferProgress => ({
  running: false, finished: true, folder: "/tmp/x/2026-06-01", message: "", cancel: false, mode: "local", files: [], ...o,
});
const noop = () => undefined;
const view = (p: TransferProgress, extra: Partial<Parameters<typeof TransferView>[0]> = {}) =>
  render(<TransferView progress={p} onCancel={noop} onRerun={noop} onBack={noop} canGoBack cancelling={false} {...extra} />);

describe("TransferView", () => {
  it("shows live progress, speed, ETA and a Cancel button while running", () => {
    const onCancel = vi.fn();
    view(prog({ running: true, finished: false, files: [f({ status: "downloading", bytes: 500, total: 1000, speed: 100 })] }), { onCancel });
    expect(screen.getByText("Transferring")).toBeInTheDocument();
    expect(screen.getByText(/about 5s left/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onCancel).toHaveBeenCalled();
    expect(screen.queryByRole("button", { name: /run again/i })).not.toBeInTheDocument();
  });

  it("celebrates a fully verified run", () => {
    view(prog({ files: [f({ status: "done", bytes: 1000, verified: true }), f({ id: "j", name: "b.mp4", status: "skipped", bytes: 1000, verified: true })] }));
    expect(screen.getByText(/All 2 files transferred and size-verified/)).toBeInTheDocument();
    expect(screen.getAllByText(/Verified|Already there/).length).toBeGreaterThan(0);
  });

  it("reports failures and offers to retry just the missing files", () => {
    const onRerun = vi.fn();
    view(prog({ files: [f({ status: "done", bytes: 1000, verified: true }), f({ id: "j", name: "b.mp4", status: "failed", error: "Timed out" })] }), { onRerun });
    expect(screen.getByText(/1 of 2 done, 1 failed/)).toBeInTheDocument();
    expect(screen.getByText("Timed out")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /run again/i }));
    expect(onRerun).toHaveBeenCalled();
  });

  it("labels the destination for Google Drive uploads", () => {
    view(prog({ mode: "gdrive", running: true, finished: false, folder: "Google Drive: GoPro-Videos/2026-06-01", files: [f({ status: "pending" })] }));
    expect(screen.getByText(/Uploading to Google Drive/)).toBeInTheDocument();
  });

  it("hides Change selection when there is no list to go back to", () => {
    view(prog({ files: [f({ status: "done", verified: true, bytes: 1000 })] }), { canGoBack: false });
    expect(screen.queryByRole("button", { name: /change selection/i })).not.toBeInTheDocument();
  });
});
