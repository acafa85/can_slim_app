"use client";

import React, { useState, useEffect, useRef, useCallback } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { runBacktest, getBacktestStatus, getBacktestResults, ApiError } from "@/lib/apiClient";
import type { BacktestResult, BacktestRequest } from "@/types/backtest";

// --- Helpers (exported for property testing) ---

export function getSharpeColor(sharpe: number): string {
  if (sharpe > 1.0) return "text-green-400";
  if (sharpe >= 0.5) return "text-yellow-400";
  return "text-red-400";
}

export function getSharpeBg(sharpe: number): string {
  if (sharpe > 1.0) return "border-green-500/30 bg-green-500/5";
  if (sharpe >= 0.5) return "border-yellow-500/30 bg-yellow-500/5";
  return "border-red-500/30 bg-red-500/5";
}

export function getDrawdownColor(dd: number): string {
  return dd > 20 ? "text-red-400" : "text-green-400";
}

export function getDrawdownBg(dd: number): string {
  return dd > 20 ? "border-red-500/30 bg-red-500/5" : "border-green-500/30 bg-green-500/5";
}

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr);
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "2-digit" });
}

function formatPct(value: number): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(2)}%`;
}

// --- Main Component ---

export function BacktestingDashboard() {
  // Form state
  const [tickers, setTickers] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [initialCapital, setInitialCapital] = useState(100000);
  const [benchmark, setBenchmark] = useState("SPY");

  // Validation
  const [formError, setFormError] = useState<string | null>(null);

  // Simulation state
  const [loading, setLoading] = useState(false);
  const [pollingStatus, setPollingStatus] = useState<string | null>(null);
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Clear toast after 5s
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 5000);
    return () => clearTimeout(t);
  }, [toast]);

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (pollingRef.current) clearInterval(pollingRef.current);
    };
  }, []);

  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  }, []);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setError(null);
    setResult(null);

    // Client-side validation
    const trimmed = tickers.trim();
    if (!trimmed) {
      setFormError("Ingrese al menos un ticker");
      return;
    }
    if (initialCapital <= 0) {
      setFormError("El capital inicial debe ser mayor a cero");
      return;
    }

    const tickerList = trimmed.split(",").map((t) => t.trim().toUpperCase()).filter(Boolean);

    const request: BacktestRequest = {
      tickers: tickerList,
      start_date: startDate,
      end_date: endDate,
      initial_capital: initialCapital,
      benchmark: benchmark || "SPY",
    };

    setLoading(true);
    setPollingStatus("queued");

    try {
      const { job_id } = await runBacktest(request);

      // Start polling
      pollingRef.current = setInterval(async () => {
        try {
          const status = await getBacktestStatus(job_id);
          setPollingStatus(status.status);

          if (status.status === "completed") {
            stopPolling();
            try {
              const res = await getBacktestResults(job_id);
              setResult(res);
            } catch (err) {
              const msg = err instanceof ApiError ? err.message : "Error al obtener resultados";
              setError(msg);
              setToast(msg);
            }
            setLoading(false);
          } else if (status.status === "failed") {
            stopPolling();
            const msg = status.error || "La simulación falló";
            setError(msg);
            setToast(msg);
            setLoading(false);
          }
        } catch (err) {
          stopPolling();
          const msg = err instanceof ApiError ? err.message : "Error al consultar estado";
          setError(msg);
          setToast(msg);
          setLoading(false);
        }
      }, 3000);
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Error al iniciar simulación";
      setError(msg);
      setToast(msg);
      setLoading(false);
      setPollingStatus(null);
    }
  }, [tickers, startDate, endDate, initialCapital, benchmark, stopPolling]);

  // Build chart data by merging equity + benchmark curves
  const chartData = result
    ? result.equity_curve.map((pt, i) => ({
        date: pt.date,
        equity: pt.value,
        benchmark: result.benchmark_curve[i]?.value ?? null,
      }))
    : [];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Toast */}
      {toast && (
        <div className="fixed top-4 right-4 z-50 bg-red-500/90 text-[#2D1B06] px-5 py-3 rounded-xl shadow-lg text-sm font-medium animate-in fade-in slide-in-from-top-4 duration-300">
          {toast}
        </div>
      )}

      {/* Header */}
      <div>
        <h1 className="text-2xl font-black text-[#2D1B06] tracking-tight">Backtesting</h1>
        <p className="text-sm text-neutral-400 mt-1">Simula estrategias contra datos históricos</p>
      </div>

      {/* Simulation Form */}
      <form
        onSubmit={handleSubmit}
        className="bg-[#111] border border-[#FF8C00]/12 rounded-2xl p-6 space-y-5"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {/* Tickers */}
          <div className="lg:col-span-2">
            <label className="block text-xs font-bold text-neutral-400 uppercase tracking-wider mb-1.5">
              Tickers (separados por coma)
            </label>
            <input
              type="text"
              value={tickers}
              onChange={(e) => setTickers(e.target.value)}
              placeholder="AAPL, MSFT, GOOGL"
              className="w-full bg-[#FFF8F0] border border-[#FF8C00]/12 rounded-xl px-4 py-2.5 text-sm text-[#2D1B06] placeholder:text-[#A07820] focus:ring-1 focus:ring-[#FF8C00]/40 focus:border-[#FF8C00]/40 outline-none transition-all"
            />
          </div>

          {/* Benchmark */}
          <div>
            <label className="block text-xs font-bold text-neutral-400 uppercase tracking-wider mb-1.5">
              Benchmark
            </label>
            <input
              type="text"
              value={benchmark}
              onChange={(e) => setBenchmark(e.target.value)}
              placeholder="SPY"
              className="w-full bg-[#FFF8F0] border border-[#FF8C00]/12 rounded-xl px-4 py-2.5 text-sm text-[#2D1B06] placeholder:text-[#A07820] focus:ring-1 focus:ring-[#FF8C00]/40 focus:border-[#FF8C00]/40 outline-none transition-all"
            />
          </div>

          {/* Start Date */}
          <div>
            <label className="block text-xs font-bold text-neutral-400 uppercase tracking-wider mb-1.5">
              Fecha Inicio
            </label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full bg-[#FFF8F0] border border-[#FF8C00]/12 rounded-xl px-4 py-2.5 text-sm text-[#2D1B06] focus:ring-1 focus:ring-[#FF8C00]/40 focus:border-[#FF8C00]/40 outline-none transition-all [color-scheme:dark]"
            />
          </div>

          {/* End Date */}
          <div>
            <label className="block text-xs font-bold text-neutral-400 uppercase tracking-wider mb-1.5">
              Fecha Fin
            </label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full bg-[#FFF8F0] border border-[#FF8C00]/12 rounded-xl px-4 py-2.5 text-sm text-[#2D1B06] focus:ring-1 focus:ring-[#FF8C00]/40 focus:border-[#FF8C00]/40 outline-none transition-all [color-scheme:dark]"
            />
          </div>

          {/* Initial Capital */}
          <div>
            <label className="block text-xs font-bold text-neutral-400 uppercase tracking-wider mb-1.5">
              Capital Inicial (USD)
            </label>
            <input
              type="number"
              value={initialCapital}
              onChange={(e) => setInitialCapital(Number(e.target.value))}
              min={1}
              className="w-full bg-[#FFF8F0] border border-[#FF8C00]/12 rounded-xl px-4 py-2.5 text-sm text-[#2D1B06] focus:ring-1 focus:ring-[#FF8C00]/40 focus:border-[#FF8C00]/40 outline-none transition-all"
            />
          </div>
        </div>

        {/* Validation error */}
        {formError && (
          <p className="text-red-400 text-sm font-medium">{formError}</p>
        )}

        {/* Submit */}
        <button
          type="submit"
          disabled={loading}
          className="px-6 py-2.5 bg-green-500 hover:bg-green-400 disabled:bg-green-500/40 text-[#2D1B06] font-bold text-sm rounded-xl transition-colors disabled:cursor-not-allowed"
        >
          {loading ? "Ejecutando..." : "Ejecutar Simulación"}
        </button>
      </form>

      {/* Progress Indicator */}
      {loading && (
        <div className="bg-[#111] border border-[#FF8C00]/12 rounded-2xl p-6 flex items-center gap-4">
          <div className="w-5 h-5 border-2 border-green-500 border-t-transparent rounded-full animate-spin" />
          <div>
            <p className="text-sm text-[#2D1B06] font-medium">
              {pollingStatus === "queued" && "Simulación en cola..."}
              {pollingStatus === "running" && "Ejecutando simulación..."}
              {!pollingStatus && "Iniciando..."}
            </p>
            <p className="text-xs text-neutral-500 mt-0.5">Consultando estado cada 3 segundos</p>
          </div>
        </div>
      )}

      {/* Error state for failed simulation */}
      {error && !loading && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6">
          <p className="text-red-400 text-sm font-medium">Error: {error}</p>
        </div>
      )}

      {/* Results */}
      {result && result.status === "completed" && (
        <>
          {/* Equity Curve Chart */}
          <div className="bg-[#111] border border-[#FF8C00]/12 rounded-2xl p-6">
            <h2 className="text-lg font-bold text-[#2D1B06] mb-4">Equity Curve vs Benchmark</h2>
            {chartData.length === 0 ? (
              <p className="text-neutral-500 text-sm py-12 text-center">
                Sin datos de simulación disponibles
              </p>
            ) : (
              <ResponsiveContainer width="100%" height={400}>
                <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#222" />
                  <XAxis
                    dataKey="date"
                    tickFormatter={formatDate}
                    stroke="#555"
                    tick={{ fill: "#888", fontSize: 11 }}
                  />
                  <YAxis
                    tickFormatter={(v: number) => formatCurrency(v)}
                    stroke="#555"
                    tick={{ fill: "#888", fontSize: 11 }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#111",
                      border: "1px solid #333",
                      borderRadius: "12px",
                      fontSize: "12px",
                    }}
                    labelFormatter={(label: string) => formatDate(label)}
                    formatter={(value: number, name: string) => [
                      formatCurrency(value),
                      name === "equity" ? "Portfolio" : "Benchmark",
                    ]}
                  />
                  <Legend
                    formatter={(value: string) =>
                      value === "equity" ? "Portfolio" : "Benchmark"
                    }
                  />
                  <Line
                    type="monotone"
                    dataKey="equity"
                    stroke="#22c55e"
                    strokeWidth={2}
                    dot={false}
                    activeDot={{ r: 4, fill: "#22c55e" }}
                  />
                  <Line
                    type="monotone"
                    dataKey="benchmark"
                    stroke="#8B6914"
                    strokeWidth={2}
                    dot={false}
                    activeDot={{ r: 4, fill: "#8B6914" }}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Metrics Panel */}
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-[#2D1B06]">Métricas Cuantitativas</h2>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {/* Sharpe Ratio */}
              <div className={`rounded-2xl border p-5 ${getSharpeBg(result.metrics.sharpe_ratio)}`}>
                <p className="text-xs font-bold text-neutral-400 uppercase tracking-wider">Sharpe Ratio</p>
                <p className={`text-2xl font-black mt-1 ${getSharpeColor(result.metrics.sharpe_ratio)}`}>
                  {result.metrics.sharpe_ratio.toFixed(2)}
                </p>
              </div>

              {/* Sortino Ratio */}
              <div className={`rounded-2xl border p-5 ${getSharpeBg(result.metrics.sortino_ratio)}`}>
                <p className="text-xs font-bold text-neutral-400 uppercase tracking-wider">Sortino Ratio</p>
                <p className={`text-2xl font-black mt-1 ${getSharpeColor(result.metrics.sortino_ratio)}`}>
                  {result.metrics.sortino_ratio.toFixed(2)}
                </p>
              </div>

              {/* Max Drawdown */}
              <div className={`rounded-2xl border p-5 ${getDrawdownBg(Math.abs(result.metrics.max_drawdown * 100))}`}>
                <p className="text-xs font-bold text-neutral-400 uppercase tracking-wider">Max Drawdown</p>
                <p className={`text-2xl font-black mt-1 ${getDrawdownColor(Math.abs(result.metrics.max_drawdown * 100))}`}>
                  {(result.metrics.max_drawdown * 100).toFixed(2)}%
                </p>
              </div>

              {/* Win Rate */}
              <div className="rounded-2xl border border-[#FF8C00]/12 bg-[#111] p-5">
                <p className="text-xs font-bold text-neutral-400 uppercase tracking-wider">Win Rate</p>
                <p className="text-2xl font-black mt-1 text-[#2D1B06]">
                  {(result.metrics.win_rate * 100).toFixed(1)}%
                </p>
              </div>
            </div>

            {/* Summary */}
            <div className="bg-[#111] border border-[#FF8C00]/12 rounded-2xl p-6">
              <h3 className="text-sm font-bold text-neutral-400 uppercase tracking-wider mb-4">Resumen</h3>
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
                <div>
                  <p className="text-xs text-neutral-500">Capital Inicial</p>
                  <p className="text-lg font-bold text-[#2D1B06] mt-0.5">
                    {formatCurrency(result.summary.initial_capital)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-neutral-500">Valor Final</p>
                  <p className="text-lg font-bold text-[#2D1B06] mt-0.5">
                    {formatCurrency(result.summary.final_value)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-neutral-500">Retorno Total</p>
                  <p className={`text-lg font-bold mt-0.5 ${result.summary.total_return >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {formatPct(result.summary.total_return)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-neutral-500">Total Operaciones</p>
                  <p className="text-lg font-bold text-[#2D1B06] mt-0.5">
                    {result.summary.total_trades}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {/* Failed simulation result */}
      {result && result.status === "failed" && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6">
          <p className="text-red-400 text-sm font-medium">
            La simulación falló. Verifique los parámetros e intente nuevamente.
          </p>
        </div>
      )}
    </div>
  );
}
