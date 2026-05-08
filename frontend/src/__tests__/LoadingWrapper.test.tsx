import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import React from "react";

// Mock context hooks
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "en",
    t: (key: string) => {
      const map: Record<string, string> = {
        loading: "Loading...",
        loading_longer: "Loading is taking longer than expected...",
        loading_timeout: "Loading timed out. Please retry.",
        retry: "Retry",
        error_loading_failed: "Loading failed",
      };
      return map[key] || key;
    },
  }),
}));

vi.mock("@/context/ThemeContext", () => ({
  useTheme: () => ({ isDark: true, resolvedTheme: "dark", setTheme: vi.fn() }),
}));

import { LoadingWrapper } from "@/components/LoadingWrapper";

describe("LoadingWrapper", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders children with fade-in when not loading", () => {
    const { container } = render(
      <LoadingWrapper isLoading={false}>
        <div data-testid="content">Hello</div>
      </LoadingWrapper>
    );
    expect(screen.getByTestId("content")).toBeInTheDocument();
    // Wrapper should have fade-in classes
    const wrapper = container.firstChild as HTMLElement;
    expect(wrapper.className).toContain("animate-in");
    expect(wrapper.className).toContain("fade-in");
  });

  it("shows skeleton when loading", () => {
    const { container } = render(
      <LoadingWrapper isLoading={true} variant="default">
        <div>Content</div>
      </LoadingWrapper>
    );
    // Should not show children
    expect(screen.queryByText("Content")).not.toBeInTheDocument();
    // Should show skeleton elements
    expect(container.querySelector(".rounded-md, .rounded-2xl")).toBeTruthy();
  });

  it("shows table skeleton variant", () => {
    const { container } = render(
      <LoadingWrapper isLoading={true} variant="table">
        <div>Table</div>
      </LoadingWrapper>
    );
    expect(screen.queryByText("Table")).not.toBeInTheDocument();
    // Table variant renders multiple skeleton rows
    expect(container.querySelectorAll("[class*='rounded']").length).toBeGreaterThan(0);
  });

  it("shows chart skeleton variant", () => {
    const { container } = render(
      <LoadingWrapper isLoading={true} variant="chart">
        <div>Chart</div>
      </LoadingWrapper>
    );
    expect(screen.queryByText("Chart")).not.toBeInTheDocument();
    expect(container.querySelectorAll("[class*='rounded']").length).toBeGreaterThan(0);
  });

  it("shows card skeleton variant", () => {
    const { container } = render(
      <LoadingWrapper isLoading={true} variant="card">
        <div>Cards</div>
      </LoadingWrapper>
    );
    expect(screen.queryByText("Cards")).not.toBeInTheDocument();
    expect(container.querySelectorAll("[class*='rounded']").length).toBeGreaterThan(0);
  });

  it("shows 'loading longer' message after 10 seconds", () => {
    render(
      <LoadingWrapper isLoading={true} onRetry={() => {}}>
        <div>Content</div>
      </LoadingWrapper>
    );

    // Initially no slow message
    expect(screen.queryByText("Loading is taking longer than expected...")).not.toBeInTheDocument();

    // Advance 10 seconds
    act(() => {
      vi.advanceTimersByTime(10_000);
    });

    expect(screen.getByText("Loading is taking longer than expected...")).toBeInTheDocument();
    // Retry button should be visible
    expect(screen.getByText("Retry")).toBeInTheDocument();
  });

  it("shows timeout error state after 30 seconds", () => {
    render(
      <LoadingWrapper isLoading={true} onRetry={() => {}}>
        <div>Content</div>
      </LoadingWrapper>
    );

    // Advance 30 seconds
    act(() => {
      vi.advanceTimersByTime(30_000);
    });

    expect(screen.getByText("Loading timed out. Please retry.")).toBeInTheDocument();
    expect(screen.getByText("Retry")).toBeInTheDocument();
  });

  it("shows error state with retry button", () => {
    const onRetry = vi.fn();
    render(
      <LoadingWrapper isLoading={false} error="Something went wrong" onRetry={onRetry}>
        <div>Content</div>
      </LoadingWrapper>
    );

    expect(screen.getByText("Something went wrong")).toBeInTheDocument();
    expect(screen.getByText("Retry")).toBeInTheDocument();
    expect(screen.queryByText("Content")).not.toBeInTheDocument();
  });

  it("calls onRetry when retry button is clicked in error state", async () => {
    const onRetry = vi.fn();
    vi.useRealTimers(); // Need real timers for user events
    
    render(
      <LoadingWrapper isLoading={false} error="Failed" onRetry={onRetry}>
        <div>Content</div>
      </LoadingWrapper>
    );

    const retryBtn = screen.getByText("Retry");
    await userEvent.click(retryBtn);
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("resets phase timers when isLoading changes", () => {
    const { rerender } = render(
      <LoadingWrapper isLoading={true} onRetry={() => {}}>
        <div>Content</div>
      </LoadingWrapper>
    );

    // Advance 9 seconds (just before slow threshold)
    act(() => {
      vi.advanceTimersByTime(9_000);
    });
    expect(screen.queryByText("Loading is taking longer than expected...")).not.toBeInTheDocument();

    // Stop loading
    rerender(
      <LoadingWrapper isLoading={false} onRetry={() => {}}>
        <div data-testid="content">Content</div>
      </LoadingWrapper>
    );
    expect(screen.getByTestId("content")).toBeInTheDocument();

    // Start loading again
    rerender(
      <LoadingWrapper isLoading={true} onRetry={() => {}}>
        <div>Content</div>
      </LoadingWrapper>
    );

    // Advance 9 seconds again — should NOT show slow message (timer reset)
    act(() => {
      vi.advanceTimersByTime(9_000);
    });
    expect(screen.queryByText("Loading is taking longer than expected...")).not.toBeInTheDocument();

    // Advance 1 more second (total 10s from restart) — should show slow message
    act(() => {
      vi.advanceTimersByTime(1_000);
    });
    expect(screen.getByText("Loading is taking longer than expected...")).toBeInTheDocument();
  });

  it("does not show retry button when onRetry is not provided", () => {
    render(
      <LoadingWrapper isLoading={false} error="Error occurred">
        <div>Content</div>
      </LoadingWrapper>
    );

    expect(screen.getByText("Error occurred")).toBeInTheDocument();
    expect(screen.queryByText("Retry")).not.toBeInTheDocument();
  });
});
