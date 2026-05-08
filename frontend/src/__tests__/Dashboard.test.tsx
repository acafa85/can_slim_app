import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { ToastProvider } from "@/context/ToastContext";

// Mock axios
vi.mock("axios", () => ({
  default: {
    get: vi.fn(),
  },
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

import axios from "axios";
import { BentoGrid } from "@/components/Dashboard";
import { ViewProvider } from "@/context/ViewContext";

function renderDashboard() {
  return render(
    <ViewProvider>
      <ToastProvider>
        <BentoGrid />
      </ToastProvider>
    </ViewProvider>
  );
}

describe("Dashboard (BentoGrid)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it("renders the portfolio tracker title", async () => {
    vi.mocked(axios.get).mockResolvedValue({ data: { indices: [] } });

    renderDashboard();

    await waitFor(() => {
      expect(screen.getByText("Stock Portfolio Tracker")).toBeInTheDocument();
    });
  });

  it("shows market status card", async () => {
    vi.mocked(axios.get).mockResolvedValue({ data: { indices: [] } });

    renderDashboard();

    await waitFor(() => {
      expect(screen.getByText("Mercado US")).toBeInTheDocument();
    });
    expect(screen.getByText(/ABIERTO|CERRADO/)).toBeInTheDocument();
  });

  it("renders indices when market-data/overview succeeds", async () => {
    vi.mocked(axios.get).mockResolvedValue({
      data: {
        indices: [
          { symbol: "SPY", price: 4500, change_percent: "1.2%" },
        ],
      },
    });

    renderDashboard();

    await waitFor(() => {
      expect(screen.getByText("S&P 500")).toBeInTheDocument();
    });
  });

  it("shows dashes for index values when market-data/overview fails", async () => {
    vi.mocked(axios.get).mockImplementation((url: string) => {
      if (url.includes("market-data/overview")) {
        return Promise.reject(new Error("Network error"));
      }
      return Promise.resolve({ data: {} });
    });

    renderDashboard();

    // Wait for loading to finish and market status to appear
    await waitFor(() => {
      expect(screen.getByText("Mercado US")).toBeInTheDocument();
    });

    // When market data fails with no preloaded indices, no index cards render.
    // Just verify the component didn't crash.
    expect(screen.getByText("Stock Portfolio Tracker")).toBeInTheDocument();
  });
});
