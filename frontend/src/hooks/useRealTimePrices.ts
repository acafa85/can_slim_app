import { useState, useEffect, useCallback, useRef } from "react";
import { PriceUpdate } from "@/types/market";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface UseRealTimePricesReturn {
  prices: PriceUpdate;
  isLive: boolean;
  lastUpdate: Date | null;
  error: string | null;
  refetch: () => void;
}

const MAX_RETRIES = 3;

export function useRealTimePrices(
  tickers: string[],
  intervalMs: number = 30000
): UseRealTimePricesReturn {
  const [prices, setPrices] = useState<PriceUpdate>({});
  const [isLive, setIsLive] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [error, setError] = useState<string | null>(null);

  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const mountedRef = useRef(true);

  const fetchPrices = useCallback(async (retryCount = 0) => {
    if (!tickers || tickers.length === 0) {
      if (mountedRef.current) {
        setPrices({});
        setError(null);
      }
      return;
    }

    try {
      const response = await fetch(
        `${API_URL}/market/quotes?tickers=${tickers.join(",")}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data: Record<string, { price: number; change_percent?: number; changePercent?: number; error?: string }> =
        await response.json();

      const normalized: PriceUpdate = {};
      for (const [ticker, entry] of Object.entries(data)) {
        if (entry.error) continue;
        normalized[ticker.toUpperCase()] = {
          price: entry.price,
          changePercent: entry.change_percent ?? entry.changePercent ?? 0,
        };
      }

      if (mountedRef.current) {
        setPrices(normalized);
        setIsLive(true);
        setLastUpdate(new Date());
        setError(null);
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";

      if (retryCount < MAX_RETRIES && mountedRef.current) {
        const delay = Math.min(1000 * Math.pow(2, retryCount), 8000);
        setTimeout(() => {
          if (mountedRef.current) {
            fetchPrices(retryCount + 1);
          }
        }, delay);
        return;
      }

      if (mountedRef.current) {
        setError(message);
        setIsLive(false);
      }
    }
  }, [tickers]);

  const refetch = useCallback(() => {
    fetchPrices(0);
  }, [fetchPrices]);

  useEffect(() => {
    mountedRef.current = true;
    fetchPrices(0);

    if (tickers.length > 0) {
      intervalRef.current = setInterval(() => {
        fetchPrices(0);
      }, intervalMs);
    }

    return () => {
      mountedRef.current = false;
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [fetchPrices, intervalMs, tickers.length]);

  return { prices, isLive, lastUpdate, error, refetch };
}
