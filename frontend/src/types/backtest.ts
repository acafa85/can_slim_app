export interface EquityCurvePoint {
  date: string;
  value: number;
}

export interface BacktestMetrics {
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown: number;
  win_rate: number;
}

export interface BacktestSummary {
  initial_capital: number;
  final_value: number;
  total_return: number;
  total_trades: number;
}

export interface BacktestResult {
  job_id: string;
  status: string;
  equity_curve: EquityCurvePoint[];
  benchmark_curve: EquityCurvePoint[];
  metrics: BacktestMetrics;
  summary: BacktestSummary;
}

export interface BacktestRequest {
  tickers: string[];
  start_date: string;
  end_date: string;
  initial_capital: number;
  benchmark: string;
}

export interface BacktestStatus {
  job_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  error?: string | null;
}
