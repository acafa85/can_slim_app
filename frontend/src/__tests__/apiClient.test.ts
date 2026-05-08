import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import * as fc from "fast-check";
import { ApiClient, ApiError, isStaleResponse, getDataAge, runBacktest, getBacktestStatus, getBacktestResults, apiClient } from "@/lib/apiClient";

// Helper to create a mock Response
function mockResponse(status: number, body: unknown, ok?: boolean): Response {
  return {
    ok: ok ?? (status >= 200 && status < 300),
    status,
    statusText: `Status ${status}`,
    json: () => Promise.resolve(body),
  } as unknown as Response;
}

describe("ApiClient", () => {
  let client: ApiClient;

  beforeEach(() => {
    client = new ApiClient("http://localhost:8000/api/v1");
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  // 13.1 — Unit tests

  it("200 response → returns parsed JSON", async () => {
    const data = [{ ticker: "AAPL", price: 150 }];
    vi.mocked(fetch).mockResolvedValueOnce(mockResponse(200, data));

    const result = await client.get("/market/screener");
    expect(result).toEqual(data);
  });

  it("400 response → throws ApiError with status 400", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      mockResponse(400, { detail: "Bad request" }, false)
    );

    await expect(client.get("/market/quotes")).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as ApiError).status).toBe(400);
      return true;
    });
  });

  it("500 response → throws ApiError with status 500", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      mockResponse(500, { detail: "Internal server error" }, false)
    );

    await expect(client.get("/market/screener")).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as ApiError).status).toBe(500);
      return true;
    });
  });

  it("Timeout (AbortController) → throws ApiError with status 408 and correct message", async () => {
    vi.mocked(fetch).mockImplementationOnce(() => {
      const err = new DOMException("The operation was aborted.", "AbortError");
      return Promise.reject(err);
    });

    await expect(client.get("/market/screener")).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as ApiError).status).toBe(408);
      expect((err as ApiError).message).toBe("Tiempo de espera agotado. Reintentando...");
      return true;
    });
  });

  it("Network error (fetch throws) → throws ApiError with status 0 and message 'Error de red'", async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("Failed to fetch"));

    await expect(client.get("/market/screener")).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as ApiError).status).toBe(0);
      expect((err as ApiError).message).toBe("Error de red");
      return true;
    });
  });

  it("ApiError has correct status, message, endpoint fields", async () => {
    const endpoint = "/market/quotes";
    vi.mocked(fetch).mockResolvedValueOnce(
      mockResponse(404, { detail: "Not found" }, false)
    );

    try {
      await client.get(endpoint);
      expect.fail("Should have thrown");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.status).toBe(404);
      expect(typeof apiErr.message).toBe("string");
      expect(apiErr.endpoint).toBe(endpoint);
    }
  });

  // 13.6 — Property test: Property 16
  // Feature: mango-plus-enterprise-upgrade, Property 16: ApiClient lanza ApiError tipado para cualquier status >= 400
  it("Property 16: throws typed ApiError for any HTTP status >= 400", async () => {
    await fc.assert(
      fc.asyncProperty(
        fc.integer({ min: 400, max: 599 }),
        fc.string({ minLength: 1, maxLength: 50 }),
        async (status, endpoint) => {
          vi.mocked(fetch).mockResolvedValueOnce(
            mockResponse(status, { detail: `Error ${status}` }, false)
          );

          try {
            await client.get(endpoint);
            return false; // should have thrown
          } catch (err) {
            if (!(err instanceof ApiError)) return false;
            if (err.status !== status) return false;
            if (typeof err.message !== "string") return false;
            if (err.endpoint !== endpoint) return false;
            return true;
          }
        }
      ),
      { numRuns: 100 }
    );
  });

  // ── Stale detection & getWithMeta (Task 12.1) ──────────────────────────────

  describe("isStaleResponse", () => {
    it("returns true when body has stale: true", () => {
      expect(isStaleResponse({ data: [], stale: true, data_age_seconds: 120 })).toBe(true);
    });

    it("returns false when body has stale: false", () => {
      expect(isStaleResponse({ data: [], stale: false })).toBe(false);
    });

    it("returns false for plain arrays", () => {
      expect(isStaleResponse([1, 2, 3])).toBe(false);
    });

    it("returns false for null", () => {
      expect(isStaleResponse(null)).toBe(false);
    });

    it("returns false for objects without stale key", () => {
      expect(isStaleResponse({ ticker: "AAPL", price: 150 })).toBe(false);
    });
  });

  describe("getDataAge", () => {
    it("returns age when present", () => {
      expect(getDataAge({ data_age_seconds: 300 })).toBe(300);
    });

    it("returns null when missing", () => {
      expect(getDataAge({ ticker: "AAPL" })).toBeNull();
    });

    it("returns null for non-numeric data_age_seconds", () => {
      expect(getDataAge({ data_age_seconds: "old" })).toBeNull();
    });

    it("returns null for null input", () => {
      expect(getDataAge(null)).toBeNull();
    });
  });

  describe("getWithMeta", () => {
    it("returns stale: true and dataAgeSeconds for stale responses", async () => {
      const body = { data: [{ ticker: "AAPL" }], stale: true, data_age_seconds: 600 };
      vi.mocked(fetch).mockResolvedValueOnce(mockResponse(200, body));

      const result = await client.getWithMeta("/market/screener");
      expect(result.stale).toBe(true);
      expect(result.dataAgeSeconds).toBe(600);
      expect(result.data).toEqual(body);
    });

    it("returns stale: false for fresh responses", async () => {
      const body = [{ ticker: "AAPL", price: 150 }];
      vi.mocked(fetch).mockResolvedValueOnce(mockResponse(200, body));

      const result = await client.getWithMeta("/market/screener");
      expect(result.stale).toBe(false);
      expect(result.dataAgeSeconds).toBeNull();
      expect(result.data).toEqual(body);
    });

    it("throws ApiError on non-ok response", async () => {
      vi.mocked(fetch).mockResolvedValueOnce(
        mockResponse(503, { detail: "Datos temporalmente no disponibles" }, false)
      );

      await expect(client.getWithMeta("/market/screener")).rejects.toSatisfy((err: unknown) => {
        expect(err).toBeInstanceOf(ApiError);
        expect((err as ApiError).status).toBe(503);
        return true;
      });
    });
  });

  // ── POST method (Task 13.1) ──────────────────────────────

  describe("post", () => {
    it("sends POST with JSON body and returns parsed response", async () => {
      const responseBody = { job_id: "abc-123", status: "queued" };
      vi.mocked(fetch).mockResolvedValueOnce(mockResponse(202, responseBody));

      const result = await client.post("/backtesting/run", { tickers: ["AAPL"] });
      expect(result).toEqual(responseBody);

      const call = vi.mocked(fetch).mock.calls[0];
      expect(call[0]).toBe("http://localhost:8000/api/v1/backtesting/run");
      const init = call[1] as RequestInit;
      expect(init.method).toBe("POST");
      expect(init.headers).toEqual({ "Content-Type": "application/json" });
      expect(init.body).toBe(JSON.stringify({ tickers: ["AAPL"] }));
    });

    it("throws ApiError with detail on non-ok response", async () => {
      vi.mocked(fetch).mockResolvedValueOnce(
        mockResponse(422, { detail: "El capital inicial debe ser un número positivo" }, false)
      );

      await expect(client.post("/backtesting/run", {})).rejects.toSatisfy((err: unknown) => {
        expect(err).toBeInstanceOf(ApiError);
        expect((err as ApiError).status).toBe(422);
        expect((err as ApiError).message).toBe("El capital inicial debe ser un número positivo");
        return true;
      });
    });

    it("falls back to statusText when response body is not JSON", async () => {
      const response = {
        ok: false,
        status: 500,
        statusText: "Internal Server Error",
        json: () => Promise.reject(new Error("not json")),
      } as unknown as Response;
      vi.mocked(fetch).mockResolvedValueOnce(response);

      await expect(client.post("/backtesting/run", {})).rejects.toSatisfy((err: unknown) => {
        expect(err).toBeInstanceOf(ApiError);
        expect((err as ApiError).message).toBe("Internal Server Error");
        return true;
      });
    });
  });

  // ── Backtesting API functions (Task 13.1) ──────────────────────────────

  describe("backtesting API functions", () => {
    it("runBacktest sends POST to /backtesting/run", async () => {
      const responseBody = { job_id: "job-1", status: "queued" };
      vi.mocked(fetch).mockResolvedValueOnce(mockResponse(200, responseBody));

      const result = await runBacktest({
        tickers: ["AAPL", "MSFT"],
        start_date: "2023-01-01",
        end_date: "2023-12-31",
        initial_capital: 100000,
        benchmark: "SPY",
      });

      expect(result).toEqual(responseBody);
      const call = vi.mocked(fetch).mock.calls[0];
      expect(call[0]).toContain("/backtesting/run");
      expect((call[1] as RequestInit).method).toBe("POST");
    });

    it("getBacktestStatus sends GET to /backtesting/status/{jobId}", async () => {
      const responseBody = { job_id: "job-1", status: "running", error: null };
      vi.mocked(fetch).mockResolvedValueOnce(mockResponse(200, responseBody));

      const result = await getBacktestStatus("job-1");
      expect(result).toEqual(responseBody);
      const call = vi.mocked(fetch).mock.calls[0];
      expect(call[0]).toContain("/backtesting/status/job-1");
    });

    it("getBacktestResults sends GET to /backtesting/results/{jobId}", async () => {
      const responseBody = {
        job_id: "job-1",
        status: "completed",
        equity_curve: [{ date: "2023-01-01", value: 100000 }],
        benchmark_curve: [{ date: "2023-01-01", value: 100000 }],
        metrics: { sharpe_ratio: 1.5, sortino_ratio: 2.0, max_drawdown: 0.1, win_rate: 0.6 },
        summary: { initial_capital: 100000, final_value: 120000, total_return: 0.2, total_trades: 50 },
      };
      vi.mocked(fetch).mockResolvedValueOnce(mockResponse(200, responseBody));

      const result = await getBacktestResults("job-1");
      expect(result).toEqual(responseBody);
      const call = vi.mocked(fetch).mock.calls[0];
      expect(call[0]).toContain("/backtesting/results/job-1");
    });
  });
});

// ── LivePriceSocket (Task 13.2) ──────────────────────────────────────────────

import { LivePriceSocket } from "@/lib/apiClient";

describe("LivePriceSocket", () => {
  describe("backoff (static)", () => {
    it("returns 1000ms for attempt 0", () => {
      expect(LivePriceSocket.backoff(0)).toBe(1000);
    });

    it("returns 2000ms for attempt 1", () => {
      expect(LivePriceSocket.backoff(1)).toBe(2000);
    });

    it("returns 4000ms for attempt 2", () => {
      expect(LivePriceSocket.backoff(2)).toBe(4000);
    });

    it("returns 8000ms for attempt 3", () => {
      expect(LivePriceSocket.backoff(3)).toBe(8000);
    });

    it("returns 16000ms for attempt 4", () => {
      expect(LivePriceSocket.backoff(4)).toBe(16000);
    });

    it("returns 32000ms for attempt 5", () => {
      expect(LivePriceSocket.backoff(5)).toBe(32000);
    });

    it("caps at 60000ms for attempt 6+", () => {
      expect(LivePriceSocket.backoff(6)).toBe(60000);
      expect(LivePriceSocket.backoff(7)).toBe(60000);
      expect(LivePriceSocket.backoff(10)).toBe(60000);
      expect(LivePriceSocket.backoff(20)).toBe(60000);
    });
  });

  describe("connect / disconnect lifecycle", () => {
    let mockWs: {
      onopen: (() => void) | null;
      onclose: (() => void) | null;
      onerror: (() => void) | null;
      onmessage: ((event: { data: string }) => void) | null;
      send: ReturnType<typeof vi.fn>;
      close: ReturnType<typeof vi.fn>;
    };

    beforeEach(() => {
      vi.useFakeTimers();
      mockWs = {
        onopen: null,
        onclose: null,
        onerror: null,
        onmessage: null,
        send: vi.fn(),
        close: vi.fn(),
      };
      vi.stubGlobal("WebSocket", vi.fn(() => mockWs));
    });

    afterEach(() => {
      vi.useRealTimers();
      vi.restoreAllMocks();
    });

    it("opens a WebSocket and sends tickers on connect", () => {
      const socket = new LivePriceSocket();
      socket.connect(["AAPL", "MSFT"]);

      expect(WebSocket).toHaveBeenCalledTimes(1);
      const url = vi.mocked(WebSocket).mock.calls[0][0] as string;
      expect(url).toContain("/data/ws/live-prices");

      // Simulate open
      mockWs.onopen?.();
      expect(mockWs.send).toHaveBeenCalledWith(
        JSON.stringify({ tickers: ["AAPL", "MSFT"] })
      );

      socket.disconnect();
    });

    it("calls onStatusChange('connected') when socket opens", () => {
      const socket = new LivePriceSocket();
      const statusCb = vi.fn();
      socket.setOnStatusChange(statusCb);
      socket.connect(["AAPL"]);

      mockWs.onopen?.();
      expect(statusCb).toHaveBeenCalledWith("connected");

      socket.disconnect();
    });

    it("calls onTick when a message is received", () => {
      const socket = new LivePriceSocket();
      const tickCb = vi.fn();
      socket.setOnTick(tickCb);
      socket.connect(["AAPL"]);

      mockWs.onopen?.();
      const tick = { ticker: "AAPL", price: 150.5, timestamp: "2024-01-15T14:30:00Z", volume: 1234567 };
      mockWs.onmessage?.({ data: JSON.stringify(tick) });

      expect(tickCb).toHaveBeenCalledWith(tick);

      socket.disconnect();
    });

    it("attempts reconnection with backoff on close", () => {
      const socket = new LivePriceSocket();
      const statusCb = vi.fn();
      socket.setOnStatusChange(statusCb);
      socket.connect(["AAPL"]);

      mockWs.onopen?.();
      statusCb.mockClear();

      // Simulate close
      mockWs.onclose?.();
      expect(statusCb).toHaveBeenCalledWith("reconnecting");

      // After 1s backoff, a new WebSocket should be created
      vi.advanceTimersByTime(1000);
      expect(WebSocket).toHaveBeenCalledTimes(2);

      socket.disconnect();
    });

    it("re-subscribes to active tickers after reconnection", () => {
      const socket = new LivePriceSocket();
      socket.connect(["AAPL", "GOOG"]);

      mockWs.onopen?.();
      mockWs.send.mockClear();

      // Simulate close and reconnect
      mockWs.onclose?.();
      vi.advanceTimersByTime(1000);

      // New WebSocket created, simulate open
      mockWs.onopen?.();
      expect(mockWs.send).toHaveBeenCalledWith(
        JSON.stringify({ tickers: ["AAPL", "GOOG"] })
      );

      socket.disconnect();
    });

    it("calls onStatusChange('disconnected') after 10 failed attempts", () => {
      const socket = new LivePriceSocket();
      const statusCb = vi.fn();
      socket.setOnStatusChange(statusCb);
      socket.connect(["AAPL"]);

      // Simulate 10 close events with advancing timers
      for (let i = 0; i < 10; i++) {
        mockWs.onclose?.();
        const delay = LivePriceSocket.backoff(i);
        vi.advanceTimersByTime(delay);
      }

      // 11th close — should trigger disconnected
      mockWs.onclose?.();
      expect(statusCb).toHaveBeenCalledWith("disconnected");

      socket.disconnect();
    });

    it("disconnect clears reconnect timer and closes socket", () => {
      const socket = new LivePriceSocket();
      socket.connect(["AAPL"]);

      mockWs.onopen?.();
      mockWs.onclose?.();

      // Disconnect before reconnect timer fires
      socket.disconnect();

      // Advancing time should NOT create a new WebSocket
      vi.advanceTimersByTime(60000);
      // Only 2 calls: initial connect + first reconnect attempt setup
      // But since we disconnected, the timer was cleared
      expect(WebSocket).toHaveBeenCalledTimes(1);
    });
  });
});
