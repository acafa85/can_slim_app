import type { BacktestRequest, BacktestResult, BacktestStatus } from '@/types/backtest';

export class ApiError extends Error {
  status: number;
  message: string;
  endpoint: string;

  constructor(status: number, message: string, endpoint: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.message = message;
    this.endpoint = endpoint;
  }
}

/**
 * Wraps a successful API response with stale metadata.
 * Components use this to decide whether to show a "stale data" badge.
 */
export interface ApiResponse<T> {
  data: T;
  stale: boolean;
  dataAgeSeconds: number | null;
}

/**
 * Detects whether a parsed response body carries the `stale: true` flag
 * set by the backend when serving cached data.
 */
export function isStaleResponse(body: unknown): boolean {
  if (body !== null && typeof body === "object" && "stale" in body) {
    return (body as Record<string, unknown>).stale === true;
  }
  return false;
}

/**
 * Extracts `data_age_seconds` from a stale-wrapped response, or null.
 */
export function getDataAge(body: unknown): number | null {
  if (
    body !== null &&
    typeof body === "object" &&
    "data_age_seconds" in body
  ) {
    const age = (body as Record<string, unknown>).data_age_seconds;
    return typeof age === "number" ? age : null;
  }
  return null;
}

export class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  /**
   * Performs a GET request and returns an `ApiResponse<T>` that includes
   * stale metadata so components can render a "stale data" badge when needed.
   */
  async getWithMeta<T>(endpoint: string, options?: RequestInit): Promise<ApiResponse<T>> {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 30_000);

    const url = `${this.baseUrl}${endpoint}`;

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        let message: string;
        try {
          const body = await response.json();
          message = body?.detail ?? response.statusText;
        } catch {
          message = response.statusText;
        }
        throw new ApiError(response.status, message, endpoint);
      }

      const body = await response.json();
      const stale = isStaleResponse(body);
      const dataAgeSeconds = getDataAge(body);

      return {
        data: body as T,
        stale,
        dataAgeSeconds,
      };
    } catch (err) {
      clearTimeout(timeoutId);

      if (err instanceof ApiError) {
        throw err;
      }

      if (err instanceof DOMException && err.name === "AbortError") {
        throw new ApiError(408, "Tiempo de espera agotado. Reintentando...", endpoint);
      }

      throw new ApiError(0, "Error de red", endpoint);
    }
  }

  /**
   * Original GET that returns raw data (backwards-compatible).
   * Components that don't need stale detection can keep using this.
   */
  async get<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const { data } = await this.getWithMeta<T>(endpoint, options);
    return data;
  }

  /**
   * Performs a POST request and returns the parsed JSON response.
   */
  async post<T>(endpoint: string, body: unknown): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      let message: string;
      try {
        const data = await response.json();
        message = data?.detail ?? response.statusText;
      } catch {
        message = response.statusText;
      }
      throw new ApiError(response.status, message, endpoint);
    }
    return response.json();
  }
}

export const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"
);

// --- Backtesting API functions ---

export async function runBacktest(request: BacktestRequest): Promise<{ job_id: string; status: string }> {
  return apiClient.post('/backtesting/run', request);
}

export async function getBacktestStatus(jobId: string): Promise<BacktestStatus> {
  return apiClient.get(`/backtesting/status/${jobId}`);
}

export async function getBacktestResults(jobId: string): Promise<BacktestResult> {
  return apiClient.get(`/backtesting/results/${jobId}`);
}

// --- LivePriceSocket: Resilient WebSocket for live prices ---

export interface LiveTick {
  ticker: string;
  price: number;
  timestamp: string;
  volume: number;
}

export type LivePriceSocketStatus = 'connected' | 'reconnecting' | 'disconnected';

export class LivePriceSocket {
  private ws: WebSocket | null = null;
  private activeTickers: Set<string> = new Set();
  private attempt: number = 0;
  private maxAttempts: number = 10;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private onTick: ((tick: LiveTick) => void) | null = null;
  private onStatusChange: ((status: LivePriceSocketStatus) => void) | null = null;

  /**
   * Computes the reconnection delay in milliseconds using exponential backoff.
   * Sequence: 1s, 2s, 4s, 8s, 16s, 32s, capped at 60s.
   */
  static backoff(attempt: number): number {
    return Math.min(Math.pow(2, attempt) * 1000, 60000);
  }

  /**
   * Register a callback for incoming tick data.
   */
  setOnTick(cb: (tick: LiveTick) => void): void {
    this.onTick = cb;
  }

  /**
   * Register a callback for connection status changes.
   */
  setOnStatusChange(cb: (status: LivePriceSocketStatus) => void): void {
    this.onStatusChange = cb;
  }

  /**
   * Opens a WebSocket connection and subscribes to the given tickers.
   */
  connect(tickers: string[]): void {
    this.activeTickers = new Set(tickers);
    this.attempt = 0;
    this.openSocket();
  }

  /**
   * Cleanly closes the WebSocket and stops any pending reconnection.
   */
  disconnect(): void {
    this.clearReconnectTimer();
    this.activeTickers.clear();
    this.attempt = this.maxAttempts; // prevent reconnect on close
    if (this.ws) {
      this.ws.onclose = null;
      this.ws.onerror = null;
      this.ws.onmessage = null;
      this.ws.onopen = null;
      this.ws.close();
      this.ws = null;
    }
  }

  private openSocket(): void {
    const baseUrl = process.env.NEXT_PUBLIC_WS_URL
      ?? (process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api/v1')
          .replace(/^http/, 'ws');
    const url = `${baseUrl}/data/ws/live-prices`;

    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      this.attempt = 0;
      this.onStatusChange?.('connected');
      // Subscribe to active tickers
      if (this.activeTickers.size > 0) {
        this.ws?.send(JSON.stringify({ tickers: Array.from(this.activeTickers) }));
      }
    };

    this.ws.onmessage = (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data) as LiveTick;
        this.onTick?.(data);
      } catch {
        // Ignore malformed messages
      }
    };

    this.ws.onclose = () => {
      this.ws = null;
      this.reconnect();
    };

    this.ws.onerror = () => {
      // onclose will fire after onerror, so reconnect is handled there.
      // Force close to trigger the onclose handler.
      this.ws?.close();
    };
  }

  private reconnect(): void {
    if (this.attempt >= this.maxAttempts) {
      this.onStatusChange?.('disconnected');
      return;
    }

    this.onStatusChange?.('reconnecting');
    const delay = LivePriceSocket.backoff(this.attempt);
    this.attempt += 1;

    this.reconnectTimer = setTimeout(() => {
      this.openSocket();
    }, delay);
  }

  private clearReconnectTimer(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }
}
