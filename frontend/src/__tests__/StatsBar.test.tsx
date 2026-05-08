import { describe, it, expect, vi } from "vitest";
import { render } from "@testing-library/react";
import React from "react";
import { StatsBar } from "@/components/StatsBar";
import type { StatsBarData } from "@/types/earnings";

// Mock useLanguage to return translation keys as-is
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "es",
    t: (key: string) => {
      const map: Record<string, string> = {
        cal_events: "EVENTOS",
        cal_bmo: "BMO",
        cal_amc: "AMC",
        cal_beats: "BEATS",
        cal_misses: "MISSES",
      };
      return map[key] ?? key;
    },
    setLanguage: () => {},
  }),
}));

const baseStats: StatsBarData = {
  totalEvents: 42,
  bmoCount: 18,
  amcCount: 24,
  beatsCount: 10,
  missesCount: 5,
};

describe("StatsBar", () => {
  it("renders all stat labels and values", () => {
    const { getByText } = render(<StatsBar stats={baseStats} />);
    expect(getByText("EVENTOS")).toBeInTheDocument();
    expect(getByText("42")).toBeInTheDocument();
    expect(getByText("BMO")).toBeInTheDocument();
    expect(getByText("18")).toBeInTheDocument();
    expect(getByText("AMC")).toBeInTheDocument();
    expect(getByText("24")).toBeInTheDocument();
    expect(getByText("BEATS")).toBeInTheDocument();
    expect(getByText("10")).toBeInTheDocument();
    expect(getByText("MISSES")).toBeInTheDocument();
    expect(getByText("5")).toBeInTheDocument();
  });

  it("updates when stats change", () => {
    const { getByText, getAllByText, rerender } = render(<StatsBar stats={baseStats} />);
    expect(getByText("42")).toBeInTheDocument();

    const updatedStats: StatsBarData = {
      totalEvents: 100,
      bmoCount: 50,
      amcCount: 50,
      beatsCount: 30,
      missesCount: 20,
    };
    rerender(<StatsBar stats={updatedStats} />);
    expect(getByText("100")).toBeInTheDocument();
    expect(getAllByText("50")).toHaveLength(2); // BMO and AMC both 50
    expect(getByText("30")).toBeInTheDocument();
    expect(getByText("20")).toBeInTheDocument();
  });

  it("renders zero counts correctly", () => {
    const zeroStats: StatsBarData = {
      totalEvents: 0,
      bmoCount: 0,
      amcCount: 0,
      beatsCount: 0,
      missesCount: 0,
    };
    const { getAllByText } = render(<StatsBar stats={zeroStats} />);
    // All five values should be 0
    expect(getAllByText("0")).toHaveLength(5);
  });

  it("applies amber color to BMO value", () => {
    const { getByText } = render(<StatsBar stats={baseStats} />);
    expect(getByText("18").className).toContain("text-amber-600");
  });

  it("applies indigo color to AMC value", () => {
    const { getByText } = render(<StatsBar stats={baseStats} />);
    expect(getByText("24").className).toContain("text-indigo-600");
  });

  it("applies success color to BEATS value", () => {
    const { getByText } = render(<StatsBar stats={baseStats} />);
    expect(getByText("10").className).toContain("text-mango-success");
  });

  it("applies error color to MISSES value", () => {
    const { getByText } = render(<StatsBar stats={baseStats} />);
    expect(getByText("5").className).toContain("text-mango-error");
  });
});
