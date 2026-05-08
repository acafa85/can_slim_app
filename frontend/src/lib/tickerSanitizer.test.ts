import { describe, it, expect } from "vitest";
import { sanitizeTicker } from "./tickerSanitizer";

describe("sanitizeTicker", () => {
  it("uppercases lowercase input", () => {
    expect(sanitizeTicker("aapl")).toBe("AAPL");
  });

  it("preserves already uppercase input", () => {
    expect(sanitizeTicker("MSFT")).toBe("MSFT");
  });

  it("removes special characters", () => {
    expect(sanitizeTicker("AA!@#$PL")).toBe("AAPL");
  });

  it("preserves dots and hyphens", () => {
    expect(sanitizeTicker("BRK.B")).toBe("BRK.B");
    expect(sanitizeTicker("X-TEST")).toBe("X-TEST");
  });

  it("limits output to 10 characters", () => {
    expect(sanitizeTicker("ABCDEFGHIJKLM")).toBe("ABCDEFGHIJ");
  });

  it("strips spaces (non-alphanumeric)", () => {
    expect(sanitizeTicker("  AAPL  ")).toBe("AAPL");
  });

  it("handles empty string", () => {
    expect(sanitizeTicker("")).toBe("");
  });

  it("handles string of only invalid characters", () => {
    expect(sanitizeTicker("!@#$%^&*()")).toBe("");
  });

  it("handles mixed valid and invalid with length over 10", () => {
    expect(sanitizeTicker("a!b@c#d$e%f^g&h")).toBe("ABCDEFGH");
  });

  it("preserves digits", () => {
    expect(sanitizeTicker("SPY500")).toBe("SPY500");
  });
});
