import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TokenCard } from "./TokenCard";
import type { TokenStatus } from "@/hooks/useToken";

const setup = (status: TokenStatus, raw = "") => {
  const onChange = vi.fn();
  const onTest = vi.fn();
  render(<TokenCard raw={raw} onChange={onChange} status={status} onTest={onTest} />);
  return { onChange, onTest };
};

describe("TokenCard", () => {
  it("shows the how-to steps and a password field when idle", () => {
    setup({ state: "idle" });
    expect(screen.getByText(/gp_access_token/, { selector: "code" })).toBeInTheDocument();
    expect(screen.getByLabelText("Access token")).toHaveAttribute("type", "password");
  });

  it("runs the test from the button", () => {
    const { onTest } = setup({ state: "idle" }, "abc");
    fireEvent.click(screen.getByRole("button", { name: /test token/i }));
    expect(onTest).toHaveBeenCalledWith("abc");
  });

  it("shows GoPro's reason when the token is rejected", () => {
    setup({ state: "invalid", message: "GoPro rejected this token - it has expired or is wrong. Copy a fresh one." });
    expect(screen.getByText(/rejected this token/)).toBeInTheDocument();
  });

  it("disables the button while testing", () => {
    setup({ state: "testing" });
    expect(screen.getByRole("button", { name: /test token/i })).toBeDisabled();
    expect(screen.getByText(/Checking with GoPro/)).toBeInTheDocument();
  });

  it("collapses to a compact verified row, and can be reopened", () => {
    setup({ state: "valid", items: 983 });
    expect(screen.getByText(/GoPro token verified/)).toBeInTheDocument();
    expect(screen.getByText(/983 items in your library/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Access token")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /change token/i }));
    expect(screen.getByLabelText("Access token")).toBeInTheDocument();
  });
});
