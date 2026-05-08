import { describe, it, expect } from "vitest";
import {
  formatPrice,
  formatPercent,
  formatMarketCap,
  formatVolume,
  sanitizeNaN,
} from "./formatters";

describe("formatPrice", () => {
  it("formats with ES locale (dot thousands, comma decimal)", () => {
    expect(formatPrice(1234.56, "es")).toBe("1.234,56");
  });

  it("formats with EN locale (comma thousands, dot decimal)", () => {
    expect(formatPrice(1234.56, "en")).toBe("1,234.56");
  });

  it("formats zero correctly", () => {
    expect(formatPrice(0, "en")).toBe("0.00");
    expect(formatPrice(0, "es")).toBe("0,00");
  });

  it("formats negative values", () => {
    expect(formatPrice(-500.1, "en")).toBe("-500.10");
  });

  it("respects custom decimals", () => {
    expect(formatPrice(99.999, "en", 4)).toBe("99.9990");
  });

  it("returns dash for NaN", () => {
    expect(formatPrice(NaN, "en")).toBe("—");
  });

  it("returns dash for Infinity", () => {
    expect(formatPrice(Infinity, "es")).toBe("—");
  });
});

describe("formatPercent", () => {
  it("formats with 2 decimals and % symbol (EN)", () => {
    expect(formatPercent(12.345, "en")).toBe("12.35%");
  });

  it("formats with 2 decimals and % symbol (ES)", () => {
    expect(formatPercent(12.345, "es")).toBe("12,35%");
  });

  it("formats negative percent", () => {
    expect(formatPercent(-3.5, "en")).toBe("-3.50%");
  });

  it("returns dash for NaN", () => {
    expect(formatPercent(NaN, "en")).toBe("—");
  });
});

describe("formatMarketCap", () => {
  it("formats trillions", () => {
    expect(formatMarketCap(2.5e12, "en")).toBe("2.50T");
  });

  it("formats billions", () => {
    expect(formatMarketCap(1.23e9, "en")).toBe("1.23B");
  });

  it("formats millions", () => {
    expect(formatMarketCap(45.6e6, "en")).toBe("45.60M");
  });

  it("formats thousands", () => {
    expect(formatMarketCap(7800, "en")).toBe("7.80K");
  });

  it("formats below 1K as regular number", () => {
    expect(formatMarketCap(999, "en")).toBe("999.00");
  });

  it("uses ES locale separators", () => {
    expect(formatMarketCap(1.23e9, "es")).toBe("1,23B");
  });

  it("handles negative market cap", () => {
    expect(formatMarketCap(-5e6, "en")).toBe("-5.00M");
  });

  it("returns dash for NaN", () => {
    expect(formatMarketCap(NaN, "en")).toBe("—");
  });
});

describe("formatVolume", () => {
  it("formats with EN thousands separators", () => {
    expect(formatVolume(1234567, "en")).toBe("1,234,567");
  });

  it("formats with ES thousands separators", () => {
    expect(formatVolume(1234567, "es")).toBe("1.234.567");
  });

  it("formats zero", () => {
    expect(formatVolume(0, "en")).toBe("0");
  });

  it("returns dash for NaN", () => {
    expect(formatVolume(NaN, "en")).toBe("—");
  });
});

describe("sanitizeNaN", () => {
  it("returns null for null", () => {
    expect(sanitizeNaN(null)).toBeNull();
  });

  it("returns null for undefined", () => {
    expect(sanitizeNaN(undefined)).toBeNull();
  });

  it("returns null for NaN", () => {
    expect(sanitizeNaN(NaN)).toBeNull();
  });

  it("returns the value for a valid number", () => {
    expect(sanitizeNaN(42)).toBe(42);
  });

  it("returns the value for zero", () => {
    expect(sanitizeNaN(0)).toBe(0);
  });

  it("returns the value for negative numbers", () => {
    expect(sanitizeNaN(-10.5)).toBe(-10.5);
  });
});
