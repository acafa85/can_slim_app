import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { CalendarActions } from "../CalendarActions";
import type { EarningsEntry } from "@/types/earnings";

// Mock the LanguageContext
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "es" as const,
    setLanguage: vi.fn(),
    t: (key: string) => {
      const map: Record<string, string> = {
        cal_refresh: "Refrescar",
        cal_download: "Descargar CSV",
        cal_filters: "Filtros",
      };
      return map[key] ?? key;
    },
  }),
}));

const sampleEarnings: EarningsEntry[] = [
  {
    symbol: "AAPL",
    name: "Apple Inc.",
    estimated_date: "2025-04-25",
    hour: "BMO",
    marketCap: 2800000000000,
    sector: "Technology",
    industry: "Consumer Electronics",
    eps: 1.52,
    price: 175.5,
    change_pct: 1.2,
  },
  {
    symbol: "MSFT",
    name: "Microsoft Corporation",
    estimated_date: "2025-04-25",
    hour: "AMC",
    marketCap: 2500000000000,
    sector: "Technology",
    industry: "Software",
    eps: 2.45,
    price: 420.0,
    change_pct: -0.5,
  },
];

describe("CalendarActions", () => {
  const onRefresh = vi.fn();
  const onToggleFilters = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders all three action buttons", () => {
    render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={false}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );
    expect(screen.getByLabelText("Refrescar")).toBeInTheDocument();
    expect(screen.getByLabelText("Descargar CSV")).toBeInTheDocument();
    expect(screen.getByLabelText("Filtros")).toBeInTheDocument();
  });

  it("calls onRefresh when refresh button is clicked", () => {
    render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={false}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );
    fireEvent.click(screen.getByLabelText("Refrescar"));
    expect(onRefresh).toHaveBeenCalledTimes(1);
  });

  it("disables refresh button when loading is true", () => {
    render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={true}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );
    expect(screen.getByLabelText("Refrescar")).toBeDisabled();
  });

  it("shows spinning animation on refresh icon when loading", () => {
    const { container } = render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={true}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );
    const svg = container.querySelector("svg.animate-spin");
    expect(svg).toBeInTheDocument();
  });

  it("does not show spinning animation when not loading", () => {
    const { container } = render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={false}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );
    const svg = container.querySelector("svg.animate-spin");
    expect(svg).not.toBeInTheDocument();
  });

  it("calls onToggleFilters when filters button is clicked", () => {
    render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={false}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );
    fireEvent.click(screen.getByLabelText("Filtros"));
    expect(onToggleFilters).toHaveBeenCalledTimes(1);
  });

  it("triggers CSV download when download button is clicked", () => {
    // Polyfill URL methods for jsdom
    URL.createObjectURL = URL.createObjectURL ?? vi.fn();
    URL.revokeObjectURL = URL.revokeObjectURL ?? vi.fn();
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:test");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});

    // Track the anchor element that gets created for the download
    let clickCalled = false;
    const origCreateElement = document.createElement.bind(document);
    vi.spyOn(document, "createElement").mockImplementation((tag: string) => {
      const el = origCreateElement(tag);
      if (tag === "a") {
        el.click = () => { clickCalled = true; };
      }
      return el;
    });

    render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={false}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );

    fireEvent.click(screen.getByLabelText("Descargar CSV"));

    expect(URL.createObjectURL).toHaveBeenCalled();
    expect(clickCalled).toBe(true);

    vi.restoreAllMocks();
  });

  it("generates CSV with correct columns", () => {
    // Polyfill URL methods for jsdom
    URL.createObjectURL = URL.createObjectURL ?? vi.fn();
    URL.revokeObjectURL = URL.revokeObjectURL ?? vi.fn();
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:test");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});

    let blobContent = "";
    const origBlob = globalThis.Blob;
    globalThis.Blob = class MockBlob extends origBlob {
      constructor(parts: BlobPart[], options?: BlobPropertyBag) {
        super(parts, options);
        blobContent = parts.map(String).join("");
      }
    } as typeof Blob;

    render(
      <CalendarActions
        earnings={sampleEarnings}
        loading={false}
        onRefresh={onRefresh}
        onToggleFilters={onToggleFilters}
      />,
    );

    fireEvent.click(screen.getByLabelText("Descargar CSV"));

    // Verify header
    const lines = blobContent.split("\n");
    expect(lines[0]).toBe("símbolo,nombre,fecha,hora,sector,marketCap,EPS");
    // Verify data rows
    expect(lines[1]).toContain("AAPL");
    expect(lines[1]).toContain("Apple Inc.");
    expect(lines[1]).toContain("2025-04-25");
    expect(lines[1]).toContain("BMO");
    expect(lines[2]).toContain("MSFT");
    expect(lines[2]).toContain("AMC");
    expect(lines.length).toBe(3); // header + 2 data rows

    globalThis.Blob = origBlob;
    vi.restoreAllMocks();
  });
});
