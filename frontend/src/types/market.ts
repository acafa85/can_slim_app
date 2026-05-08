export interface ScreenerItem {
  ticker: string;
  name: string;
  sector: string;
  market_cap: number | null;
  price: number;
  change_percent: number;
  pe_ratio: number | null;
  eps: number | null;
  dividend_yield: number | null;
  beta: number | null;
  trend_7d: number[] | null;
  rsi_14: number | null;
  volume_avg: number | null;
  image: string | null;
}

export interface QuoteData {
  price: number;
  change_percent: number;
  volume: number | null;
  name: string | null;
  sector: string | null;
  exchange: string | null;
  source: string;
  pe_ratio?: number | null;
  market_cap?: number | null;
}

export interface QuoteErrorEntry {
  error: "not_found" | "api_error";
}

export type QuotesResponse = Record<string, QuoteData | QuoteErrorEntry>;

export interface ApiErrorInfo {
  status: number;
  message: string;
  endpoint: string;
}

export interface Holding {
  id: string;
  ticker: string;
  shares: number;
  purchasePrice: number;
  purchaseDate: string;
  currentPrice: number;
  changePercent: number;
}

export interface PositionMetrics {
  totalInvested: number;
  currentValue: number;
  pl: number;
  plPercent: number;
  dailyChange: number;
}

export interface PortfolioMetrics {
  totalValue: number;
  totalInvested: number;
  totalPL: number;
  totalPLPercent: number;
  cashPosition: number;
  cashPercent: number;
  estimatedDividends: number;
  dividendYield: number;
  bestPosition: { ticker: string; plPercent: number } | null;
  worstPosition: { ticker: string; plPercent: number } | null;
  avgAlphaScore: number;
}

export interface MarketIndex {
  name: string;
  value: string;
  change: string;
  isPositive: boolean;
  initial: string;
}

export type PriceUpdate = Record<string, { price: number; changePercent: number }>;

export interface StaleWrapper<T = unknown> {
  data: T;
  stale: boolean;
  data_age_seconds: number | null;
  source: string;
}
