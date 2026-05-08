export interface ChartPoint {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
}

export interface ChartResponse {
  ticker: string;
  data: ChartPoint[];
  count: number;
  source: string;
  stale: boolean;
}
