"use client";

import React, { useState, useEffect, useCallback, useRef } from "react";
import axios from "axios";
import {
  createChart,
  CrosshairMode,
} from "lightweight-charts";
import type { 
  IChartApi, 
  CandlestickData, 
  LineData, 
  Time 
} from "lightweight-charts";
import {
  Globe,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  Loader2,
  ArrowRightLeft,
  Activity,
  Zap,
  BarChart3,
  Sunrise,
  Sun,
  Moon,
} from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useLanguage } from "@/context/LanguageContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const SESSIONS = [
  { name: "Sydney", icon: <Moon size={14} />, utcOpen: 21, utcClose: 6, nextDay: true },
  { name: "Tokyo", icon: <Sunrise size={14} />, utcOpen: 0, utcClose: 9, nextDay: false },
  { name: "London", icon: <Sun size={14} />, utcOpen: 7, utcClose: 16, nextDay: false },
  { name: "New York", icon: <Zap size={14} />, utcOpen: 12, utcClose: 21, nextDay: false },
];

interface FXQuote {
  ticker: string;
  bidPrice: number;
  askPrice: number;
  midPrice: number;
  quoteTimestamp: string;
}

interface FXOHLCV {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  sma20?: number;
  sma50?: number;
}

interface FXStats {
  current: number;
  open: number;
  high: number;
  low: number;
  change: number;
  change_percent: number;
  rsi: number;
  atr14: number;
}

interface CurrencyStrength {
  strength: Record<string, number>;
  timestamp: string;
}

interface SessionStatus {
  is_open: boolean;
  progress: number;
  hours_remaining: number;
  local_time: string;
}

export function ForexTerminal() {
  const { isDark } = useTheme();
  const { t } = useLanguage();
  const [quotes, setQuotes] = useState<FXQuote[]>([]);
  const [selectedPair, setSelectedPair] = useState("EURUSD");
  const [ohlcv, setOhlcv] = useState<FXOHLCV[]>([]);
  const [stats, setStats] = useState<FXStats | null>(null);
  const [strength, setStrength] = useState<CurrencyStrength | null>(null);
  const [sessions, setSessions] = useState<Record<string, SessionStatus>>({});
  const [loading, setLoading] = useState(true);
  const [ohlcvLoading, setOhlcvLoading] = useState(false);
  const [lastUpdate, setLastUpdate] = useState(new Date());
  const [period, setPeriod] = useState("6m");
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  // Data fetching functions (defined before useEffect hooks)
  const fetchAll = useCallback(async () => {
    setLoading(true);
    try {
      const [quotesRes, strengthRes, sessionsRes] = await Promise.all([
        axios.get(`${API_URL}/forex/top`, { timeout: 15000 }),
        axios.get(`${API_URL}/forex/strength`, { timeout: 15000 }),
        axios.get(`${API_URL}/forex/sessions`, { timeout: 15000 }),
      ]);
      if (quotesRes.data.status === "success") {
        setQuotes(quotesRes.data.data);
      }
      if (strengthRes.data.status === "success") {
        setStrength(strengthRes.data);
      }
      if (sessionsRes.data.status === "success") {
        setSessions(sessionsRes.data.sessions);
      }
      setLastUpdate(new Date());
    } catch (error) {
      console.error("Error fetching FX data:", error);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchOHLCV = useCallback(async () => {
    setOhlcvLoading(true);
    try {
      const res = await axios.get(`${API_URL}/forex/ohlcv/${selectedPair.toLowerCase()}?period=${period}`, {
        timeout: 20000,
      });
      if (res.data.status === "success") {
        setOhlcv(res.data.ohlcv);
        setStats(res.data.stats);
      }
    } catch (error) {
      console.error("Error fetching FX OHLCV:", error);
    } finally {
      setOhlcvLoading(false);
    }
  }, [selectedPair, period]);

  // Initial fetch
  useEffect(() => {
    fetchAll();
    const interval = setInterval(fetchAll, 60000);
    return () => clearInterval(interval);
  }, [fetchAll]);

  useEffect(() => {
    fetchOHLCV();
  }, [fetchOHLCV]);

  // Setup chart
  useEffect(() => {
    if (!chartContainerRef.current || ohlcv.length === 0) return;

    if (chartRef.current) {
      chartRef.current.remove();
      chartRef.current = null;
    }

    const bgColor = isDark ? "#1A0F00" : "#FFFAF5";
    const gridColor = isDark ? "rgba(255,179,71,0.06)" : "rgba(255,140,0,0.04)";
    const textColor = isDark ? "#C4956A" : "#8B6914";

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { color: bgColor },
        textColor,
        fontFamily: "Inter, sans-serif",
      },
      grid: {
        vertLines: { color: gridColor },
        horzLines: { color: gridColor },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: {
        borderColor: gridColor,
      },
      timeScale: {
        borderColor: gridColor,
        timeVisible: false,
      },
      autoSize: true,
    });
    chartRef.current = chart;

    const candleSeries = chart.addCandlestickSeries({
      upColor: "#FF8C00",
      downColor: "#f9375e",
      borderUpColor: "#FF8C00",
      borderDownColor: "#f9375e",
      wickUpColor: "#FF8C00",
      wickDownColor: "#f9375e",
    });

    const sma20Series = chart.addLineSeries({
      color: "#3b82f6",
      lineWidth: 2,
      title: "SMA 20",
    });

    const sma50Series = chart.addLineSeries({
      color: "#f59e0b",
      lineWidth: 2,
      title: "SMA 50",
    });

    const candleData: CandlestickData[] = ohlcv.map((d) => ({
      time: d.time as Time,
      open: d.open,
      high: d.high,
      low: d.low,
      close: d.close,
    }));

    const sma20Data: LineData[] = ohlcv
      .filter((d) => d.sma20 !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.sma20! }));

    const sma50Data: LineData[] = ohlcv
      .filter((d) => d.sma50 !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.sma50! }));

    candleSeries.setData(candleData);
    if (sma20Data.length) sma20Series.setData(sma20Data);
    if (sma50Data.length) sma50Series.setData(sma50Data);

    chart.timeScale().fitContent();

    return () => {
      chart.remove();
      chartRef.current = null;
    };
  }, [ohlcv, isDark]);

  const selectedQuote = quotes.find((q) => q.ticker === selectedPair);
  const spread = selectedQuote ? (selectedQuote.askPrice - selectedQuote.bidPrice) : 0;

  const cardClass = isDark
    ? "bg-mango-card border-mango-border"
    : "bg-white border-[#e2e4e9]";

  const textMuted = isDark ? "text-mango-text-muted" : "text-mango-secondary";

  if (loading && quotes.length === 0) {
    return (
      <div className={`flex flex-col items-center justify-center min-h-[70vh] gap-4 ${isDark ? "bg-mango-bg text-mango-primary" : "bg-[#FFF8F0] text-[#3D2506]"}`}>
        <Loader2 className="animate-spin text-mango-accent" size={48} />
        <p className={`font-black uppercase tracking-widest text-[10px] animate-pulse ${textMuted}`}>
          Conectando con Red Interbancaria Tiingo...
        </p>
      </div>
    );
  }

  return (
    <div className={`p-4 md:p-8 min-h-screen flex flex-col gap-6 transition-colors duration-300 ${isDark ? "bg-mango-bg text-mango-primary" : "bg-[#FFF8F0] text-[#3D2506]"}`}>
      {/* Header */}
      <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-6">
        <div className="flex items-center gap-4">
          <div className={`p-4 rounded-2xl shadow-xl ${isDark ? "bg-mango-card" : "bg-[#3D2506]"}`}>
            <Globe className="text-mango-accent animate-pulse" size={32} />
          </div>
          <div>
            <h1 className="text-3xl lg:text-4xl font-black tracking-tighter">Forex Terminal</h1>
            <div className="flex items-center gap-2 mt-1">
              <div className="w-2 h-2 rounded-full bg-mango-success animate-pulse" />
              <p className={`text-[10px] font-black uppercase tracking-[0.2em] ${textMuted}`}>
                Tiingo Pro Interbank Feed • Global FX
              </p>
            </div>
          </div>
        </div>

        <div className={`flex items-center gap-6 p-3 rounded-2xl border shadow-sm ${cardClass}`}>
          <div className="text-right border-r border-mango-border/30 pr-6">
            <p className={`text-[9px] font-black uppercase tracking-widest mb-1 ${textMuted}`}>Market Status</p>
            <p className="text-xs font-black text-mango-success uppercase">Global Open</p>
          </div>
          <div className="text-right">
            <p className={`text-[9px] font-black uppercase tracking-widest mb-1 ${textMuted}`}>Last Update</p>
            <p className="text-xs font-black">{lastUpdate.toLocaleTimeString()}</p>
          </div>
          <button onClick={fetchAll} className={`p-2 rounded-xl transition-all ${isDark ? "hover:bg-mango-card-elevated text-mango-text-muted hover:text-mango-primary" : "hover:bg-[#FFF8F0] text-[#8B6914] hover:text-[#3D2506]"}`}>
            <RefreshCw size={18} />
          </button>
        </div>
      </div>

      {/* Market Sessions */}
      <div className={`grid grid-cols-2 md:grid-cols-4 gap-4 rounded-2xl border p-4 shadow-sm ${cardClass}`}>
        {SESSIONS.map((session) => {
          const status = sessions[session.name];
          const isOpen = status?.is_open ?? false;
          return (
            <div key={session.name} className={`relative overflow-hidden rounded-xl p-4 border transition-all ${isOpen ? (isDark ? "bg-mango-success/5 border-mango-success/20" : "bg-mango-success/5 border-mango-success/30") : (isDark ? "bg-[#FFF3E0] border-[rgba(255,140,0,0.12)]" : "bg-[#FFF8F0] border-[rgba(255,140,0,0.1)]")}`}>
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <div className={isOpen ? "text-mango-success" : textMuted}>{session.icon}</div>
                  <span className="text-xs font-black">{session.name}</span>
                </div>
                <div className={`w-2 h-2 rounded-full ${isOpen ? "bg-mango-success shadow-[0_0_8px_rgba(255,140,0,0.6)]" : "bg-mango-border"}`} />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-[10px]">
                  <span className={textMuted}>Progress</span>
                  <span className="font-black">{status?.progress ?? 0}%</span>
                </div>
                <div className={`h-1.5 rounded-full overflow-hidden ${isDark ? "bg-mango-card-elevated" : "bg-[#f0f2f7]"}`}>
                  <div
                    className={`h-full rounded-full transition-all duration-1000 ${isOpen ? "bg-mango-success" : "bg-mango-border"}`}
                    style={{ width: `${status?.progress ?? 0}%` }}
                  />
                </div>
                {isOpen && (
                  <p className="text-[9px] font-bold text-mango-success">
                    {status?.hours_remaining ?? 0}h remaining
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-4 gap-6">
        {/* Left Column */}
        <div className="xl:col-span-1 flex flex-col gap-6">
          {/* Currency Strength */}
          <div className={`rounded-2xl p-6 border shadow-sm ${cardClass}`}>
            <h3 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-6 flex items-center gap-2 ${textMuted}`}>
              <Activity size={14} className="text-mango-accent" />
              Currency Strength (Tiingo Real)
            </h3>
            <div className="space-y-4">
              {strength &&
                Object.entries(strength.strength)
                  .sort((a, b) => b[1] - a[1])
                  .map(([curr, val]) => (
                    <div key={curr} className="space-y-1.5">
                      <div className="flex justify-between items-center text-[10px] font-black">
                        <span className={isDark ? "text-mango-primary" : "text-[#3D2506]"}>{curr}</span>
                        <span className={val > 55 ? "text-mango-success" : val < 45 ? "text-mango-error" : "text-mango-accent"}>
                          {val.toFixed(1)}%
                        </span>
                      </div>
                      <div className={`h-1.5 rounded-full overflow-hidden ${isDark ? "bg-mango-card-elevated" : "bg-[#FFF8F0]"}`}>
                        <div
                          className={`h-full rounded-full transition-all duration-1000 ${
                            val > 55 ? "bg-mango-success" : val < 45 ? "bg-mango-error" : "bg-mango-accent"
                          }`}
                          style={{ width: `${val}%` }}
                        />
                      </div>
                    </div>
                  ))}
            </div>
          </div>

          {/* Major Pairs List */}
          <div className={`rounded-2xl p-4 shadow-xl ${isDark ? "bg-mango-card border border-mango-border" : "bg-[#3D2506]"}`}>
            <h3 className="text-[10px] font-black uppercase tracking-[0.2em] text-mango-text-muted mb-4 px-2">Market Watch</h3>
            <div className="space-y-1 max-h-[500px] overflow-y-auto custom-scrollbar">
              {quotes.length > 0 ? (
                quotes.slice(0, 12).map((q) => (
                  <div
                    key={q.ticker}
                    onClick={() => setSelectedPair(q.ticker)}
                    className={`flex items-center justify-between p-3 rounded-xl cursor-pointer transition-all group ${
                      selectedPair === q.ticker ? "bg-[#FF8C00]/8" : "hover:bg-[#FF8C00]/5"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex -space-x-2">
                        <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center text-[8px] font-black border border-[#3D2506]">
                          {q.ticker.substring(0, 3)}
                        </div>
                        <div className="w-6 h-6 rounded-full bg-[#FF8C00]/8 flex items-center justify-center text-[8px] font-black border border-[#3D2506]">
                          {q.ticker.substring(3, 6)}
                        </div>
                      </div>
                      <span className="text-xs font-black text-mango-primary tracking-tight">{q.ticker}</span>
                    </div>
                    <div className="text-right">
                      <p className="text-xs font-black text-mango-primary tabular-nums">{(q.midPrice ?? 0).toFixed(4)}</p>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-center py-8 text-mango-text-muted text-[10px] font-bold">Cargando pares...</div>
              )}
            </div>
          </div>
        </div>

        {/* Center Column */}
        <div className="xl:col-span-3 flex flex-col gap-6">
          {/* Chart */}
          <div className={`rounded-3xl border shadow-sm p-6 flex flex-col gap-6 relative overflow-hidden ${cardClass}`}>
            <div className="absolute top-0 right-0 p-12 opacity-[0.03] pointer-events-none">
              <Globe size={300} />
            </div>

            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6 relative z-10">
              <div className="flex items-center gap-5">
                <div className={`p-4 rounded-2xl border ${isDark ? "bg-[#FFF3E0] border-[rgba(255,140,0,0.12)]" : "bg-[#FFF8F0] border-[rgba(255,140,0,0.1)]"}`}>
                  <ArrowRightLeft className="text-indigo-600" size={24} />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-2xl md:text-3xl font-black tracking-tighter">{selectedPair}</h2>
                    <span className="bg-indigo-50 text-indigo-600 text-[10px] font-black px-2 py-0.5 rounded uppercase tracking-widest">Major Pair</span>
                  </div>
                  <p className={`text-xs font-bold uppercase tracking-widest mt-1 ${textMuted}`}>Interbank Rate • Spot Market</p>
                </div>
              </div>

              <div className="flex gap-4">
                <div className={`px-5 py-3 rounded-2xl border text-center min-w-[120px] ${isDark ? "bg-[#FFF3E0] border-[rgba(255,140,0,0.12)]" : "bg-[#FFF8F0] border-[rgba(255,140,0,0.1)]"}`}>
                  <p className={`text-[9px] font-black uppercase tracking-widest mb-1 ${textMuted}`}>Bid</p>
                  <p className="text-lg font-black tracking-tighter tabular-nums">{selectedQuote?.bidPrice?.toFixed(5) ?? "—"}</p>
                </div>
                <div className={`px-5 py-3 rounded-2xl border text-center min-w-[120px] ${isDark ? "bg-[#FFF3E0] border-[rgba(255,140,0,0.12)]" : "bg-[#FFF8F0] border-[rgba(255,140,0,0.1)]"}`}>
                  <p className={`text-[9px] font-black uppercase tracking-widest mb-1 ${textMuted}`}>Ask</p>
                  <p className="text-lg font-black tracking-tighter tabular-nums">{selectedQuote?.askPrice?.toFixed(5) ?? "—"}</p>
                </div>
                <div className={`px-5 py-3 rounded-2xl border text-center min-w-[100px] ${isDark ? "bg-[#FFF3E0] border-[rgba(255,140,0,0.12)]" : "bg-[#FFF8F0] border-[rgba(255,140,0,0.1)]"}`}>
                  <p className={`text-[9px] font-black uppercase tracking-widest mb-1 ${textMuted}`}>Spread</p>
                  <p className="text-lg font-black tracking-tighter text-mango-accent tabular-nums">{spread ? spread.toFixed(5) : "—"}</p>
                </div>
              </div>
            </div>

            {/* Period selector */}
            <div className="flex items-center gap-2 relative z-10">
              <div className={`flex p-1 rounded-xl border ${isDark ? "bg-[#FFF3E0] border-[rgba(255,140,0,0.12)]" : "bg-[#FFF8F0] border-[rgba(255,140,0,0.1)]"}`}>
                {["1m", "3m", "6m", "1y"].map((p) => (
                  <button
                    key={p}
                    onClick={() => setPeriod(p)}
                    className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase transition-all ${
                      period === p
                        ? isDark
                          ? "bg-mango-card-elevated text-mango-primary"
                          : "bg-white text-[#3D2506] shadow-sm"
                        : textMuted
                    }`}
                  >
                    {p}
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-3 ml-auto">
                <div className="flex items-center gap-1.5">
                  <div className="w-3 h-0.5 bg-[#3b82f6] rounded" />
                  <span className={`text-[9px] font-black uppercase ${textMuted}`}>SMA 20</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-3 h-0.5 bg-[#f59e0b] rounded" />
                  <span className={`text-[9px] font-black uppercase ${textMuted}`}>SMA 50</span>
                </div>
              </div>
            </div>

            <div className="h-96 w-full relative z-10">
              {ohlcvLoading && (
                <div className={`absolute inset-0 z-10 flex flex-col items-center justify-center gap-3 ${isDark ? "bg-mango-card/80" : "bg-white/80"} backdrop-blur-sm rounded-xl`}>
                  <Loader2 className="animate-spin text-mango-accent" size={32} />
                  <p className={`text-[10px] font-black uppercase tracking-widest ${textMuted}`}>Sincronizando Historial FX...</p>
                </div>
              )}
              <div ref={chartContainerRef} className="h-full w-full" />
            </div>
          </div>

          {/* Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <MetricCard
              label="ATR (14)"
              value={stats ? stats.atr14.toFixed(5) : "—"}
              sub={stats ? `${((stats.atr14 / stats.current) * 100).toFixed(2)}% vol` : ""}
              icon={<BarChart3 size={16} />}
              isDark={isDark}
            />
            <MetricCard
              label="RSI (14)"
              value={stats ? stats.rsi.toFixed(1) : "—"}
              sub={stats ? (stats.rsi > 70 ? "Sobrecompra" : stats.rsi < 30 ? "Sobreventa" : "Neutral") : ""}
              icon={<Activity size={16} />}
              isDark={isDark}
            />
            <MetricCard
              label="Cambio %"
              value={stats ? `${stats.change_percent > 0 ? "+" : ""}${stats.change_percent.toFixed(3)}%` : "—"}
              sub={stats ? `$${stats.change.toFixed(5)}` : ""}
              icon={stats && stats.change_percent >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
              isDark={isDark}
              positive={stats ? stats.change_percent >= 0 : undefined}
            />
            <MetricCard
              label="Momentum"
              value={stats && selectedQuote
                ? selectedQuote.midPrice > (stats.current || 0)
                  ? "Bullish"
                  : "Bearish"
                : "—"}
              sub="Tendencia actual"
              icon={<Zap size={16} />}
              isDark={isDark}
            />
          </div>

          {/* Cross Rate Matrix */}
          <div className={`rounded-2xl p-6 border shadow-sm overflow-x-auto ${cardClass}`}>
            <h3 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-6 flex items-center gap-2 ${textMuted}`}>
              <BarChart3 size={14} className="text-mango-accent" />
              Interbank Cross-Rate Matrix (Tiingo Real)
            </h3>
            <table className="w-full">
              <thead>
                <tr>
                  <th className={`p-3 text-left text-[9px] font-black uppercase tracking-widest border-b ${isDark ? "border-mango-border text-mango-text-muted" : "border-[#f0f2f7] text-[#8B6914]"}`}>Cross</th>
                  {["USD", "EUR", "GBP", "JPY", "AUD"].map((m) => (
                    <th
                      key={m}
                      className={`p-3 text-right text-[9px] font-black uppercase tracking-widest border-b ${
                        isDark ? "border-mango-border text-mango-text-muted" : "border-[#f0f2f7] text-[#8B6914]"
                      }`}
                    >
                      {m}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {["USD", "EUR", "GBP", "JPY", "AUD"].map((row) => (
                  <tr key={row} className={isDark ? "hover:bg-mango-card-elevated/30" : "hover:bg-[#FFF8F0]"}>
                    <td className={`p-3 text-[10px] font-black border-b ${isDark ? "border-mango-border text-mango-primary" : "border-[rgba(255,140,0,0.05)] text-[#3D2506]"}`}>
                      {row}
                    </td>
                    {["USD", "EUR", "GBP", "JPY", "AUD"].map((col) => {
                      if (row === col)
                        return (
                          <td
                            key={col}
                            className={`p-3 text-right text-[10px] font-black border-b ${
                              isDark ? "border-mango-border bg-mango-card-elevated/30 text-mango-text-muted" : "border-[rgba(255,140,0,0.05)] bg-[#FFF8F0] text-[#8B6914]"
                            }`}
                          >
                            1.0000
                          </td>
                        );
                      const pair = `${row}${col}`.toLowerCase();
                      const quote = quotes.find((q) => q.ticker.toLowerCase() === pair);
                      return (
                        <td
                          key={col}
                          className={`p-3 text-right text-[10px] font-black tabular-nums border-b ${
                            isDark ? "border-mango-border text-mango-primary" : "border-[rgba(255,140,0,0.05)] text-[#3D2506]"
                          }`}
                        >
                          {quote ? quote.midPrice.toFixed(4) : "—"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricCard({
  label,
  value,
  sub,
  icon,
  isDark,
  positive,
}: {
  label: string;
  value: string;
  sub: string;
  icon: React.ReactNode;
  isDark: boolean;
  positive?: boolean;
}) {
  return (
    <div className={`rounded-2xl p-5 border shadow-sm ${isDark ? "bg-mango-card border-mango-border" : "bg-white border-[rgba(255,140,0,0.1)]"}`}>
      <div className="flex items-center gap-2 mb-3 text-mango-secondary">
        {icon}
        <span className={`text-[9px] font-black uppercase tracking-widest ${isDark ? "text-mango-text-muted" : "text-[#8B6914]"}`}>{label}</span>
      </div>
      <p className={`text-xl font-black ${positive === true ? "text-mango-success" : positive === false ? "text-mango-error" : isDark ? "text-mango-primary" : "text-[#3D2506]"}`}>
        {value}
      </p>
      <p className={`text-[10px] font-bold mt-1 ${isDark ? "text-mango-text-muted" : "text-[#8B6914]"}`}>{sub}</p>
    </div>
  );
}
