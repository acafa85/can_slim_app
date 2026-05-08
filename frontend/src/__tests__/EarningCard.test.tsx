import { describe, it, expect, vi } from "vitest";
import { render, fireEvent } from "@testing-library/react";
import React from "react";
import { EarningCard } from "@/components/EarningCard";
import type { EarningsEntry } from "@/types/earnings";

const baseEntry: EarningsEntry = {
  symbol: "AAPL",
  name: "Apple Inc",
  estimated_date: "2025-01-30",
  hour: "AMC",
  marketCap: 3_500_000_000_000,
  sector: "Technology",
  industry: "Consumer Electronics",
  eps: 1.46,
  price: 232.5,
  change_pct: 1.25,
};

describe("EarningCard", () => {
  it("renders ticker, name, and metrics", () => {
    const { getByText, container } = render(
      <EarningCard entry={baseEntry} onClick={() => {}} />
    );
    expect(getByText("AAPL")).toBeInTheDocument();
    expect(getByText("Apple Inc")).toBeInTheDocument();
    expect(getByText("3.5T")).toBeInTheDocument();
    // EPS and price text are split across elements, use container query
    expect(container.textContent).toContain("EPS");
    expect(container.textContent).toContain("1.46");
    expect(container.textContent).toContain("232.50");
    expect(container.textContent).toContain("1.25");
  });

  it("calls onClick with the entry when clicked", () => {
    const handleClick = vi.fn();
    const { getByRole } = render(
      <EarningCard entry={baseEntry} onClick={handleClick} />
    );
    fireEvent.click(getByRole("button"));
    expect(handleClick).toHaveBeenCalledOnce();
    expect(handleClick).toHaveBeenCalledWith(baseEntry);
  });

  it("shows green color for positive change_pct", () => {
    const { getByText } = render(
      <EarningCard entry={{ ...baseEntry, change_pct: 2.5 }} onClick={() => {}} />
    );
    expect(getByText("+2.50%").className).toContain("text-mango-success");
  });

  it("shows red color for negative change_pct", () => {
    const { getByText } = render(
      <EarningCard entry={{ ...baseEntry, change_pct: -3.1 }} onClick={() => {}} />
    );
    expect(getByText("-3.10%").className).toContain("text-mango-error");
  });

  it("formats trillion market cap correctly", () => {
    const { getByText } = render(
      <EarningCard entry={{ ...baseEntry, marketCap: 1_500_000_000_000 }} onClick={() => {}} />
    );
    expect(getByText("1.5T")).toBeInTheDocument();
  });

  it("formats billion market cap correctly", () => {
    const { getByText } = render(
      <EarningCard entry={{ ...baseEntry, marketCap: 250_000_000_000 }} onClick={() => {}} />
    );
    expect(getByText("250.0B")).toBeInTheDocument();
  });

  it("formats million market cap correctly", () => {
    const { getByText } = render(
      <EarningCard entry={{ ...baseEntry, marketCap: 800_000_000 }} onClick={() => {}} />
    );
    expect(getByText("800M")).toBeInTheDocument();
  });
});
