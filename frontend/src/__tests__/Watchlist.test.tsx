import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import React from "react";
import { ToastProvider } from "@/context/ToastContext";
import type { QuotesResponse } from "@/types/market";

// Mock apiClient
vi.mock("@/lib/apiClient", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/apiClient")>();
  return {
    ...actual,
    apiClient: { get: vi.fn() },
  };
});

// Mock ViewContext
vi.mock("@/context/ViewContext", () => ({
  useView: () => ({ handleSearch: vi.fn() }),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

import { apiClient } from "@/lib/apiClient";
import { Watchlist } from "@/components/Watchlist";

const VALID_QUOTE: QuotesResponse = {
  TSLA: { price: 200.0, change_percent: 1.5, volume: 80000000, name: "Tesla Inc", sector: "Technology", exchange: "NASDAQ", source: "tiingo", pe_ratio: 50, market_cap: 6e11 },
};

const INVALID_QUOTE: QuotesResponse = {
  FAKE: { error: "not_found" },
};

function renderWatchlist() {
  return render(
    <ToastProvider>
      <Watchlist />
    </ToastProvider>
  );
}

describe("Watchlist", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    // Default: initial mount fetch for DEFAULT_TICKERS returns empty-ish data
    vi.mocked(apiClient.get).mockResolvedValue({} as QuotesResponse);
  });

  it("Invalid ticker does NOT persist in localStorage", async () => {
    const user = userEvent.setup();
    vi.mocked(apiClient.get)
      .mockResolvedValueOnce(INVALID_QUOTE)   // quotes call
      .mockResolvedValueOnce({ data: {} });   // sparklines call

    renderWatchlist();

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Añadir tickers/i)).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/Añadir tickers/i);
    const addBtn = screen.getByRole("button", { name: /^Agregar$/i });

    await user.type(input, "FAKE");
    await user.click(addBtn);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });

    // FAKE should NOT be in localStorage
    const saved = localStorage.getItem("mango_watchlist");
    if (saved) {
      const parsed = JSON.parse(saved);
      expect(parsed.find((i: { ticker: string }) => i.ticker === "FAKE")).toBeUndefined();
    }
  });

  it("Valid ticker DOES persist in localStorage after successful API call", async () => {
    const user = userEvent.setup();
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url.includes("/market/quotes")) return VALID_QUOTE;
      if (url.includes("/market/watchlist-sparklines")) return { data: {} };
      return {};
    });

    renderWatchlist();

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Añadir tickers/i)).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/Añadir tickers/i);
    const addBtn = screen.getByRole("button", { name: /^Agregar$/i });

    await user.type(input, "TSLA");
    await user.click(addBtn);

    await waitFor(() => {
      const saved = localStorage.getItem("mango_watchlist");
      expect(saved).not.toBeNull();
      const parsed = JSON.parse(saved!);
      expect(parsed.find((i: { ticker: string }) => i.ticker === "TSLA")).toBeDefined();
    });
  });

  it("Error toast is shown for invalid ticker", async () => {
    const user = userEvent.setup();
    vi.mocked(apiClient.get)
      .mockResolvedValueOnce(INVALID_QUOTE)   // quotes call
      .mockResolvedValueOnce({ data: {} });   // sparklines call

    renderWatchlist();

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Añadir tickers/i)).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/Añadir tickers/i);
    const addBtn = screen.getByRole("button", { name: /^Agregar$/i });

    await user.type(input, "FAKE");
    await user.click(addBtn);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });
    expect(screen.getByRole("alert")).toHaveTextContent(/FAKE/i);
  });
});
