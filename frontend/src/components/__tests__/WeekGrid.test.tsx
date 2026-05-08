import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { WeekGrid } from "../WeekGrid";
import type { EarningsEntry } from "@/types/earnings";

// Mock LanguageContext
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "es" as const,
    setLanguage: vi.fn(),
    t: (key: string) => {
      const map: Record<string, string> = {
        cal_mon: "LUN", cal_tue: "MAR", cal_wed: "MIÉ", cal_thu: "JUE", cal_fri: "VIE",
        cal_jan: "ENE", cal_feb: "FEB", cal_mar: "MAR", cal_apr: "ABR",
        cal_may: "MAY", cal_jun: "JUN", cal_jul: "JUL", cal_aug: "AGO",
        cal_sep: "SEP", cal_oct: "OCT", cal_nov: "NOV", cal_dec: "DIC",
        cal_no_reports: "SIN REPORTES",
      };
      return map[key] ?? key;
    },
  }),
}));

function makeEntry(overrides: Partial<EarningsEntry> = {}): EarningsEntry {
  return {
    symbol: "AAPL",
    name: "Apple Inc",
    estimated_date: "2025-04-21",
    hour: "BMO",
    marketCap: 3e12,
    sector: "Technology",
    industry: "Consumer Electronics",
    eps: 1.52,
    price: 175.5,
    change_pct: 1.2,
    ...overrides,
  };
}

// Week of April 21-25, 2025 (Mon-Fri)
const days = [
  new Date(2025, 3, 21),
  new Date(2025, 3, 22),
  new Date(2025, 3, 23),
  new Date(2025, 3, 24),
  new Date(2025, 3, 25),
];

describe("WeekGrid", () => {
  it("renders 5 day column headers in LUN DD MMM format", () => {
    render(<WeekGrid days={days} earnings={[]} onSelectEarning={vi.fn()} />);
    expect(screen.getByText("LUN 21 ABR")).toBeInTheDocument();
    expect(screen.getByText("MAR 22 ABR")).toBeInTheDocument();
    expect(screen.getByText("MIÉ 23 ABR")).toBeInTheDocument();
    expect(screen.getByText("JUE 24 ABR")).toBeInTheDocument();
    expect(screen.getByText("VIE 25 ABR")).toBeInTheDocument();
  });

  it("shows SIN REPORTES in empty sections", () => {
    render(<WeekGrid days={days} earnings={[]} onSelectEarning={vi.fn()} />);
    // 5 days × 2 sections (BMO + AMC) = 10 "SIN REPORTES"
    const noReports = screen.getAllByText("SIN REPORTES");
    expect(noReports).toHaveLength(10);
  });

  it("renders BMO earnings in the correct day column", () => {
    const entry = makeEntry({ symbol: "AAPL", estimated_date: "2025-04-21", hour: "BMO" });
    render(<WeekGrid days={days} earnings={[entry]} onSelectEarning={vi.fn()} />);
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    // AMC section for Monday still shows SIN REPORTES, plus 4 other days × 2 = 9 total
    const noReports = screen.getAllByText("SIN REPORTES");
    expect(noReports).toHaveLength(9);
  });

  it("places TBD entries into the AMC section", () => {
    const entry = makeEntry({ symbol: "MSFT", estimated_date: "2025-04-22", hour: "TBD" });
    render(<WeekGrid days={days} earnings={[entry]} onSelectEarning={vi.fn()} />);
    expect(screen.getByText("MSFT")).toBeInTheDocument();
    // 9 empty sections remain (BMO for Tue still empty + 4 other days × 2)
    expect(screen.getAllByText("SIN REPORTES")).toHaveLength(9);
  });

  it("sorts entries within a section by marketCap descending", () => {
    const entries = [
      makeEntry({ symbol: "SMALL", estimated_date: "2025-04-21", hour: "BMO", marketCap: 1e9 }),
      makeEntry({ symbol: "BIG", estimated_date: "2025-04-21", hour: "BMO", marketCap: 3e12 }),
      makeEntry({ symbol: "MID", estimated_date: "2025-04-21", hour: "BMO", marketCap: 50e9 }),
    ];
    render(<WeekGrid days={days} earnings={entries} onSelectEarning={vi.fn()} />);

    const symbols = screen.getAllByText(/^(BIG|MID|SMALL)$/);
    expect(symbols[0].textContent).toBe("BIG");
    expect(symbols[1].textContent).toBe("MID");
    expect(symbols[2].textContent).toBe("SMALL");
  });

  it("calls onSelectEarning when an EarningCard is clicked", () => {
    const onSelect = vi.fn();
    const entry = makeEntry({ symbol: "TSLA", estimated_date: "2025-04-23", hour: "AMC" });
    render(<WeekGrid days={days} earnings={[entry]} onSelectEarning={onSelect} />);

    fireEvent.click(screen.getByText("TSLA").closest("button")!);
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect).toHaveBeenCalledWith(entry);
  });

  it("distributes earnings across multiple days correctly", () => {
    const entries = [
      makeEntry({ symbol: "MON", estimated_date: "2025-04-21", hour: "BMO" }),
      makeEntry({ symbol: "WED", estimated_date: "2025-04-23", hour: "AMC" }),
      makeEntry({ symbol: "FRI", estimated_date: "2025-04-25", hour: "BMO" }),
    ];
    render(<WeekGrid days={days} earnings={entries} onSelectEarning={vi.fn()} />);

    expect(screen.getByText("MON")).toBeInTheDocument();
    expect(screen.getByText("WED")).toBeInTheDocument();
    expect(screen.getByText("FRI")).toBeInTheDocument();
    // 3 entries placed → 10 - 3 = 7 empty sections
    expect(screen.getAllByText("SIN REPORTES")).toHaveLength(7);
  });
});
