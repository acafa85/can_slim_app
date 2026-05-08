import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, act, screen } from "@testing-library/react";
import React from "react";
import { ThemeProvider, useTheme } from "@/context/ThemeContext";

// Helper component to expose theme context values
function ThemeConsumer() {
  const { theme, resolvedTheme, isDark, setTheme } = useTheme();
  return (
    <div>
      <span data-testid="theme">{theme}</span>
      <span data-testid="resolved">{resolvedTheme}</span>
      <span data-testid="isDark">{String(isDark)}</span>
      <button data-testid="set-light" onClick={() => setTheme("light")}>Light</button>
      <button data-testid="set-dark" onClick={() => setTheme("dark")}>Dark</button>
      <button data-testid="set-system" onClick={() => setTheme("system")}>System</button>
    </div>
  );
}

describe("ThemeContext", () => {
  let matchMediaListeners: Array<() => void>;
  let matchMediaMatches: boolean;

  beforeEach(() => {
    matchMediaListeners = [];
    matchMediaMatches = false;
    localStorage.clear();
    document.documentElement.classList.remove("dark");

    // Mock matchMedia
    Object.defineProperty(window, "matchMedia", {
      writable: true,
      value: vi.fn().mockImplementation((query: string) => ({
        matches: matchMediaMatches,
        media: query,
        addEventListener: (_event: string, handler: () => void) => {
          matchMediaListeners.push(handler);
        },
        removeEventListener: (_event: string, handler: () => void) => {
          matchMediaListeners = matchMediaListeners.filter((h) => h !== handler);
        },
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    });
  });

  afterEach(() => {
    matchMediaListeners = [];
  });

  it("adds .dark class to <html> when dark mode is active", () => {
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "dark" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(screen.getByTestId("resolved").textContent).toBe("dark");
    expect(screen.getByTestId("isDark").textContent).toBe("true");
  });

  it("removes .dark class when light mode is active", () => {
    // Start with dark class present
    document.documentElement.classList.add("dark");
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "light" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(screen.getByTestId("resolved").textContent).toBe("light");
    expect(screen.getByTestId("isDark").textContent).toBe("false");
  });

  it("applies system theme based on matchMedia preference (dark)", () => {
    matchMediaMatches = true;
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "system" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(screen.getByTestId("theme").textContent).toBe("system");
    expect(screen.getByTestId("resolved").textContent).toBe("dark");
  });

  it("applies system theme based on matchMedia preference (light)", () => {
    matchMediaMatches = false;
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "system" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(screen.getByTestId("theme").textContent).toBe("system");
    expect(screen.getByTestId("resolved").textContent).toBe("light");
  });

  it("updates theme when system preference changes (system mode)", () => {
    matchMediaMatches = false;
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "system" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains("dark")).toBe(false);

    // Simulate system preference changing to dark
    matchMediaMatches = true;
    act(() => {
      matchMediaListeners.forEach((listener) => listener());
    });

    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(screen.getByTestId("resolved").textContent).toBe("dark");
  });

  it("ignores system preference changes when not in system mode", () => {
    matchMediaMatches = false;
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "light" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains("dark")).toBe(false);

    // Simulate system preference changing to dark — should be ignored
    matchMediaMatches = true;
    act(() => {
      matchMediaListeners.forEach((listener) => listener());
    });

    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(screen.getByTestId("resolved").textContent).toBe("light");
  });

  it("persists theme choice in localStorage under mango_settings key", () => {
    localStorage.setItem("mango_settings", JSON.stringify({ language: "es" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    act(() => {
      screen.getByTestId("set-dark").click();
    });

    const saved = JSON.parse(localStorage.getItem("mango_settings") || "{}");
    expect(saved.theme).toBe("dark");
    // Verify it doesn't overwrite other settings
    expect(saved.language).toBe("es");
  });

  it("restores theme from localStorage on mount", () => {
    localStorage.setItem("mango_settings", JSON.stringify({ theme: "dark" }));

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(screen.getByTestId("theme").textContent).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  it("defaults to system theme when no localStorage value exists", () => {
    matchMediaMatches = false;

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    expect(screen.getByTestId("theme").textContent).toBe("system");
    expect(screen.getByTestId("resolved").textContent).toBe("light");
  });

  it("handles corrupted localStorage gracefully", () => {
    localStorage.setItem("mango_settings", "not-valid-json");

    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    // Should fall back to system theme
    expect(screen.getByTestId("theme").textContent).toBe("system");
  });

  it("switches theme dynamically via setTheme", () => {
    render(
      <ThemeProvider>
        <ThemeConsumer />
      </ThemeProvider>
    );

    // Switch to dark
    act(() => {
      screen.getByTestId("set-dark").click();
    });
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(screen.getByTestId("resolved").textContent).toBe("dark");

    // Switch to light
    act(() => {
      screen.getByTestId("set-light").click();
    });
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(screen.getByTestId("resolved").textContent).toBe("light");
  });
});
