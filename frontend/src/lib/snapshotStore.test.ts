import { describe, it, expect, beforeEach, vi, afterEach } from "vitest";
import { saveSnapshot, loadSnapshot, clearExpiredSnapshots } from "./snapshotStore";

const TTL_MS = 24 * 60 * 60 * 1000;

describe("snapshotStore", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  describe("saveSnapshot", () => {
    it("stores data with timestamp under prefixed key", () => {
      vi.useFakeTimers();
      vi.setSystemTime(1000000);

      saveSnapshot("dashboard", { tickers: ["AAPL"] });

      const raw = localStorage.getItem("mango_snapshot_dashboard");
      expect(raw).not.toBeNull();
      const parsed = JSON.parse(raw!);
      expect(parsed.data).toEqual({ tickers: ["AAPL"] });
      expect(parsed.timestamp).toBe(1000000);
    });

    it("overwrites existing snapshot for the same key", () => {
      saveSnapshot("watchlist", [1, 2, 3]);
      saveSnapshot("watchlist", [4, 5, 6]);

      const raw = localStorage.getItem("mango_snapshot_watchlist");
      const parsed = JSON.parse(raw!);
      expect(parsed.data).toEqual([4, 5, 6]);
    });

    it("handles localStorage errors gracefully", () => {
      vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
        throw new Error("QuotaExceededError");
      });

      expect(() => saveSnapshot("test", "data")).not.toThrow();
    });
  });

  describe("loadSnapshot", () => {
    it("returns data when snapshot is fresh (< 24h)", () => {
      vi.useFakeTimers();
      vi.setSystemTime(1000000);
      saveSnapshot("dashboard", { price: 150 });

      // Advance 1 hour
      vi.setSystemTime(1000000 + 60 * 60 * 1000);
      const result = loadSnapshot<{ price: number }>("dashboard");
      expect(result).toEqual({ price: 150 });
    });

    it("returns null and removes entry when expired (>= 24h)", () => {
      vi.useFakeTimers();
      vi.setSystemTime(1000000);
      saveSnapshot("dashboard", { price: 150 });

      // Advance exactly 24 hours
      vi.setSystemTime(1000000 + TTL_MS);
      const result = loadSnapshot("dashboard");
      expect(result).toBeNull();
      expect(localStorage.getItem("mango_snapshot_dashboard")).toBeNull();
    });

    it("returns null for non-existent key", () => {
      expect(loadSnapshot("nonexistent")).toBeNull();
    });

    it("returns null for malformed JSON", () => {
      localStorage.setItem("mango_snapshot_bad", "not-json{{{");
      expect(loadSnapshot("bad")).toBeNull();
    });

    it("returns data at 23h59m (just before expiry)", () => {
      vi.useFakeTimers();
      vi.setSystemTime(0);
      saveSnapshot("watchlist", [1, 2]);

      vi.setSystemTime(TTL_MS - 1);
      expect(loadSnapshot("watchlist")).toEqual([1, 2]);
    });
  });

  describe("clearExpiredSnapshots", () => {
    it("removes expired snapshots and keeps fresh ones", () => {
      vi.useFakeTimers();
      vi.setSystemTime(0);
      saveSnapshot("old", "old-data");

      vi.setSystemTime(TTL_MS - 1000);
      saveSnapshot("fresh", "fresh-data");

      // Advance past the first snapshot's TTL
      vi.setSystemTime(TTL_MS);
      clearExpiredSnapshots();

      expect(localStorage.getItem("mango_snapshot_old")).toBeNull();
      expect(localStorage.getItem("mango_snapshot_fresh")).not.toBeNull();
    });

    it("removes malformed entries", () => {
      localStorage.setItem("mango_snapshot_corrupt", "not-json");
      clearExpiredSnapshots();
      expect(localStorage.getItem("mango_snapshot_corrupt")).toBeNull();
    });

    it("ignores non-snapshot keys", () => {
      localStorage.setItem("other_key", "value");
      vi.useFakeTimers();
      vi.setSystemTime(0);
      saveSnapshot("test", "data");

      vi.setSystemTime(TTL_MS + 1);
      clearExpiredSnapshots();

      expect(localStorage.getItem("other_key")).toBe("value");
      expect(localStorage.getItem("mango_snapshot_test")).toBeNull();
    });

    it("handles empty localStorage", () => {
      expect(() => clearExpiredSnapshots()).not.toThrow();
    });
  });
});
