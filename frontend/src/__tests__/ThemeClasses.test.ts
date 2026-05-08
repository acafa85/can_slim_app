import { describe, it, expect } from "vitest";
import { readFileSync } from "fs";
import { resolve } from "path";

/**
 * Feature: stock-summary-redesign
 * These tests verify that the redesigned components use the correct
 * theme-aware CSS classes instead of hardcoded or buggy values.
 */

// Task 6.1: Active tab renders with correct theme classes
describe("AssetAnalysis — active tab theme classes", () => {
  const source = readFileSync(
    resolve(__dirname, "../components/AssetAnalysis.tsx"),
    "utf-8"
  );

  it("active tab uses bg-mango-accent instead of bg-mango-primary", () => {
    // The active tab conditional should contain bg-mango-accent
    expect(source).toContain("bg-mango-accent");

    // The old buggy class bg-mango-primary should NOT appear as an active-tab background.
    // We check that the pattern `? "bg-mango-primary` (active branch) is absent.
    const activeTabPattern = /\?\s*["']bg-mango-primary\b/;
    expect(activeTabPattern.test(source)).toBe(false);
  });

  it("active tab uses text-mango-text-inverse instead of text-[#2D1B06]", () => {
    // The active tab should use the theme-aware inverse text token
    expect(source).toContain("text-mango-text-inverse");

    // The hardcoded brown text color should no longer be present anywhere
    expect(source).not.toContain("text-[#2D1B06]");
  });

  it("active tab includes shadow-sm for visual depth", () => {
    // The active tab branch should include shadow-sm
    // Find the ternary for analysisTab active state
    const activeClassMatch = source.match(
      /analysisTab\s*===\s*tab\.id[\s\S]*?\?\s*["']([^"']+)["']/
    );
    expect(activeClassMatch).not.toBeNull();
    expect(activeClassMatch![1]).toContain("shadow-sm");
  });
});

// Task 6.2: Main containers use bg-mango-card instead of bg-white
describe("AssetOverview — container theme classes", () => {
  const source = readFileSync(
    resolve(__dirname, "../components/AssetOverview.tsx"),
    "utf-8"
  );

  it("uses bg-mango-card for card containers", () => {
    expect(source).toContain("bg-mango-card");
  });

  it("does not use hardcoded bg-white for any container", () => {
    // bg-white should not appear as a class in AssetOverview
    expect(source).not.toContain("bg-white");
  });
});
