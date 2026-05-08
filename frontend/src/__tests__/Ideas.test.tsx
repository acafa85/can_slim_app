import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { ViewProvider } from "@/context/ViewContext";
import { ToastProvider } from "@/context/ToastContext";

vi.mock("axios", () => ({
  default: {
    get: vi.fn(),
    isAxiosError: vi.fn((err) => err && typeof err === "object" && err.name === "AxiosError"),
  },
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

import axios from "axios";
import { Ideas } from "@/components/Ideas";

const MOCK_THEMES_RESPONSE = {
  status: "success",
  generated_at: Date.now(),
  themes: [
    {
      id: "ai_revolution",
      icon: "🤖",
      title: "AI & Data Centers",
      subtitle: "The generational shift in compute",
      description: "AI is redefining the technology landscape.",
      change_ytd: 0.35,
      stocks: [
        {
          ticker: "NVDA",
          name: "NVIDIA Corporation",
          price: 875.5,
          change_pct: 0.025,
          ytd_pct: 0.65,
          marketCap: 2.1e12,
          peRatio: 65.5,
          image: "",
          reason: "Dominates AI GPU market with >80% share",
          badge: "TOP PICK"
        },
        {
          ticker: "MSFT",
          name: "Microsoft Corporation",
          price: 415.2,
          change_pct: -0.01,
          ytd_pct: 0.15,
          marketCap: 3.0e12,
          peRatio: 35.2,
          image: "",
          reason: "Azure AI and OpenAI partnership leadership",
          badge: ""
        }
      ]
    },
    {
      id: "trending_now",
      icon: "🔥",
      title: "Trending Now",
      subtitle: "Highest relative volume today",
      description: "Stocks exhibiting massive unusual volume today.",
      change_ytd: 0.12,
      stocks: [
        {
          ticker: "AAPL",
          name: "Apple Inc.",
          price: 178.5,
          change_pct: 0.015,
          ytd_pct: 0.08,
          marketCap: 2.8e12,
          peRatio: 28.5,
          image: "",
          reason: "High momentum with unusual trading volume.",
          badge: "TRENDING"
        }
      ]
    }
  ]
};

function renderIdeas() {
  return render(
    <ViewProvider>
      <ToastProvider>
        <Ideas />
      </ToastProvider>
    </ViewProvider>
  );
}

describe("Ideas", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  afterEach(() => {
    localStorage.clear();
  });

  it("renders the main title", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /Thematic Ideas/i })).toBeInTheDocument();
    });
  });

  it("renders stock tickers", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText("MSFT")).toBeInTheDocument();
  });

  it("renders stock prices with dollar sign", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText(/\$875\.50/)).toBeInTheDocument();
    expect(screen.getByText(/\$415\.20/)).toBeInTheDocument();
  });

  it("renders TOP PICK badge for NVDA", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText("TOP PICK")).toBeInTheDocument();
  });

  it("renders stock company names", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText("NVIDIA Corporation")).toBeInTheDocument();
    expect(screen.getByText("Microsoft Corporation")).toBeInTheDocument();
  });

  it("renders market cap in billions format", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText(/2100\.0B/)).toBeInTheDocument();
  });

  it("renders P/E ratio with x suffix", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText(/65\.5x/)).toBeInTheDocument();
  });

  it("renders theme description text", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText(/AI is redefining the technology landscape/i)).toBeInTheDocument();
  });

  it("shows empty state when no themes returned", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: { status: "success", themes: [] } });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText(/No Ideas Available/i)).toBeInTheDocument();
    });
  });

  it("refresh button is clickable", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    const refreshBtn = screen.getByRole("button", { name: /Refresh/i });
    expect(refreshBtn).toBeInTheDocument();
    expect(refreshBtn).not.toBeDisabled();
  });

  it("shows theme selector with subtitle", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText(/The generational shift in compute/i)).toBeInTheDocument();
  });

  it("shows theme momentum percentage", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    expect(screen.getByText(/Theme Momentum/)).toBeInTheDocument();
  });
});

describe("Ideas Add to Watchlist", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it("shows add to watchlist button for stocks not in watchlist", async () => {
    vi.mocked(axios.get).mockResolvedValueOnce({ data: MOCK_THEMES_RESPONSE });
    renderIdeas();
    await waitFor(() => {
      expect(screen.getByText("NVDA")).toBeInTheDocument();
    });
    const addBtns = screen.getAllByTitle(/Add to watchlist/i);
    expect(addBtns.length).toBeGreaterThan(0);
  });
});