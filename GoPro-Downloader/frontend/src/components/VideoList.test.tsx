import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { VideoList } from "./VideoList";
import { useSelection } from "@/hooks/useSelection";
import type { Mode, Video } from "@/lib/types";

const VIDEOS: Video[] = [
  { id: "a", filename: "GX010001.MP4", size: 1_000_000_000, time: "10:00:00" },
  { id: "b", filename: "GX010002.MP4", size: 2_000_000_000, time: "10:05:00" },
  { id: "c", filename: "GX010003.MP4", size: 3_000_000_000, time: "10:10:00" },
];

function Harness({ mode = "local", onStart = () => undefined }: { mode?: Mode; onStart?: () => void }) {
  const sel = useSelection(VIDEOS);
  return (
    <VideoList
      videos={VIDEOS} mode={mode} isSelected={sel.isSelected} onToggle={sel.toggle}
      onAll={sel.selectAll} onNone={sel.selectNone} count={sel.count} size={sel.size} onStart={onStart} starting={false}
    />
  );
}

describe("VideoList", () => {
  it("has every file ticked by default", () => {
    render(<Harness />);
    const boxes = screen.getAllByRole("checkbox");
    expect(boxes).toHaveLength(3);
    boxes.forEach((b) => expect(b).toBeChecked());
    expect(screen.getByRole("button", { name: /download 3 files/i })).toBeEnabled();
    expect(screen.getByText(/of 3 selected/)).toBeInTheDocument();
  });

  it("unticking a file updates the count, size and button", () => {
    render(<Harness />);
    fireEvent.click(screen.getByRole("checkbox", { name: /GX010002/ }));
    expect(screen.getByRole("checkbox", { name: /GX010002/ })).not.toBeChecked();
    expect(screen.getByRole("button", { name: /download 2 files/i })).toBeInTheDocument();
    expect(screen.getByText(/2/, { selector: "b" })).toBeInTheDocument();
    expect(screen.getByText(/3\.7 GB/)).toBeInTheDocument();   // 1 GB + 3 GB (decimal) = 4.0e9 bytes = 3.7 GiB
  });

  it("None disables the action, Select all restores it", () => {
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: "None" }));
    expect(screen.getByRole("button", { name: /select at least one file/i })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: /select all/i }));
    expect(screen.getByRole("button", { name: /download 3 files/i })).toBeEnabled();
  });

  it("says Upload in Google Drive mode and calls onStart", () => {
    const onStart = vi.fn();
    render(<Harness mode="gdrive" onStart={onStart} />);
    fireEvent.click(screen.getByRole("button", { name: /upload 3 files to drive/i }));
    expect(onStart).toHaveBeenCalledTimes(1);
  });

  it("uses the singular for one file", () => {
    render(<Harness />);
    fireEvent.click(screen.getByRole("checkbox", { name: /GX010001/ }));
    fireEvent.click(screen.getByRole("checkbox", { name: /GX010002/ }));
    expect(screen.getByRole("button", { name: /download 1 file$/i })).toBeInTheDocument();
  });
});
