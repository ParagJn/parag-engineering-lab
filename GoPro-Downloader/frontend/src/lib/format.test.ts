import { describe, expect, it } from "vitest";
import { fmtBytes, fmtEta, plural, summarize, yesterday } from "./format";
import type { FileState } from "./types";

const file = (o: Partial<FileState>): FileState => ({
  id: "x", name: "a.mp4", status: "pending", bytes: 0, total: 0, speed: 0, error: "", verified: false, ...o,
});

describe("format", () => {
  it("formats bytes", () => {
    expect(fmtBytes(0)).toBe("0 B");
    expect(fmtBytes(1536)).toBe("1.5 KB");
    expect(fmtBytes(5 * 1024 ** 3)).toBe("5.0 GB");
    expect(fmtBytes(-1)).toBe("0 B");
    expect(fmtBytes(Number.NaN)).toBe("0 B");
  });

  it("formats ETA", () => {
    expect(fmtEta(null)).toBe("");
    expect(fmtEta(42)).toBe("42s");
    expect(fmtEta(185)).toBe("3m 05s");
    expect(fmtEta(4320)).toBe("1h 12m");
  });

  it("pluralises", () => {
    expect(plural(1, "file")).toBe("1 file");
    expect(plural(3, "file")).toBe("3 files");
  });

  it("computes yesterday across a month boundary", () => {
    expect(yesterday(new Date(2026, 5, 1, 9, 0))).toBe("2026-05-31");
    expect(yesterday(new Date(2026, 0, 1, 9, 0))).toBe("2025-12-31");
  });
});

describe("summarize", () => {
  it("totals progress, speed and ETA", () => {
    const s = summarize([
      file({ status: "done", bytes: 100, total: 100, verified: true }),
      file({ status: "downloading", bytes: 50, total: 200, speed: 10 }),
      file({ status: "failed", bytes: 0, total: 100 }),
    ]);
    expect(s).toMatchObject({ count: 3, total: 400, got: 150, done: 1, verified: 1, failed: 1, active: 1, speed: 10 });
    expect(s.pct).toBeCloseTo(37.5);
    expect(s.eta).toBe(25);
  });

  it("has no ETA when nothing is moving and handles an empty list", () => {
    expect(summarize([file({ status: "pending", total: 10 })]).eta).toBeNull();
    expect(summarize([]).pct).toBe(0);
  });

  it("never reports more than the file size", () => {
    expect(summarize([file({ status: "downloading", bytes: 500, total: 100, speed: 1 })]).got).toBe(100);
  });
});
