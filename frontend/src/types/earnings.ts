/**
 * TypeScript types for the Earnings Calendar feature.
 * Maps to backend response schemas from /api/v1/calendar/earnings endpoints.
 */

/** Single earnings entry returned by GET /api/v1/calendar/earnings */
export interface EarningsEntry {
  symbol: string;
  name: string;
  estimated_date: string; // YYYY-MM-DD
  hour: "BMO" | "AMC" | "TBD";
  marketCap: number;
  sector: string;
  industry: string;
  eps: number;
  price: number;
  change_pct: number;
}

/** Quarterly history item within EarningsDetail */
export interface QuarterlyHistory {
  year: number;
  quarter: number;
  date: string;
  eps: number;
  revenue: number;
}

/** Company metrics within EarningsDetail */
export interface CompanyMetrics {
  marketCap: number;
  peRatio: number;
  roe: number;
  revenueGrowth: number;
}

/** Detail response from GET /api/v1/calendar/earnings/{symbol} */
export interface EarningsDetail {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  estimated_date: string;
  hour: string;
  quarterly_history: QuarterlyHistory[];
  company_metrics: CompanyMetrics;
}

/** A single day column in the weekly calendar grid */
export interface WeekDay {
  date: Date;
  label: string; // e.g. "LUN 21 ABR"
  bmoEarnings: EarningsEntry[];
  amcEarnings: EarningsEntry[];
  tbdEarnings: EarningsEntry[];
}

/** Stats bar aggregate counts */
export interface StatsBarData {
  totalEvents: number;
  bmoCount: number;
  amcCount: number;
  beatsCount: number;
  missesCount: number;
}

/** Calendar filter state */
export interface CalendarFilters {
  marketCapRange: string | null; // "mega" | "large" | "mid" | "small"
  sector: string | null;
  onlyLargeCap: boolean;
}

/** Main calendar component state */
export interface CalendarState {
  earnings: EarningsEntry[];
  loading: boolean;
  viewMode: "Diario" | "Semanal" | "Mensual" | "Trimestral";
  baseDate: Date;
  searchQuery: string;
  filters: CalendarFilters;
  selectedEarning: EarningsEntry | null;
  statsBar: StatsBarData;
}
