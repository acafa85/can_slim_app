import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, act, fireEvent } from "@testing-library/react";
import React from "react";
import { ToastProvider, useToast } from "@/context/ToastContext";

// Helper component that exposes toast actions
function ToastTrigger({ type = "error" as const, message = "Test message" }) {
  const { showToast, dismissToast, toasts } = useToast();
  return (
    <div>
      <button onClick={() => showToast(type, message)}>show</button>
      {toasts.map((t) => (
        <div key={t.id}>
          <span data-testid="toast-message">{t.message}</span>
          <button data-testid={`dismiss-${t.id}`} onClick={() => dismissToast(t.id)}>
            dismiss
          </button>
        </div>
      ))}
    </div>
  );
}

function renderWithProvider(ui: React.ReactElement) {
  return render(<ToastProvider>{ui}</ToastProvider>);
}

describe("ToastContext", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.runOnlyPendingTimers();
    vi.useRealTimers();
  });

  it("showToast adds a toast to the list", () => {
    renderWithProvider(<ToastTrigger message="Hello toast" />);

    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "show" }));
    });

    expect(screen.getByTestId("toast-message")).toHaveTextContent("Hello toast");
  });

  it("Toast auto-dismisses after 5 seconds", () => {
    renderWithProvider(<ToastTrigger message="Auto dismiss" />);

    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "show" }));
    });

    expect(screen.getByTestId("toast-message")).toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(5000);
    });

    expect(screen.queryByTestId("toast-message")).not.toBeInTheDocument();
  });

  it("dismissToast removes the toast immediately", () => {
    renderWithProvider(<ToastTrigger message="Dismiss me" />);

    act(() => {
      fireEvent.click(screen.getByRole("button", { name: "show" }));
    });

    expect(screen.getByTestId("toast-message")).toBeInTheDocument();

    const dismissBtn = screen.getByTestId(/^dismiss-/);
    act(() => {
      fireEvent.click(dismissBtn);
    });

    expect(screen.queryByTestId("toast-message")).not.toBeInTheDocument();
  });

  it("useToast throws if used outside ToastProvider", () => {
    function BadComponent() {
      useToast();
      return null;
    }

    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    expect(() => render(<BadComponent />)).toThrow(
      "useToast must be used within a ToastProvider"
    );
    consoleSpy.mockRestore();
  });
});
