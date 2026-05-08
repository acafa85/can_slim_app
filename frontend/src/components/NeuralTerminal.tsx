"use client";

import React, { useState, useEffect, useCallback, useRef } from "react";
import axios from "axios";
import {
  createChart,
  LineStyle,
  CrosshairMode,
} from "lightweight-charts";
import type { IChartApi, ISeriesApi, LineData, Time } from "lightweight-charts";
import { motion } from "framer-motion";
import {
  Brain,
  Target,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Activity,
  Search,
  PieChart,
  Cpu,
  ShieldAlert,
  Loader2,
  Newspaper,
  BarChart3,
} from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useLanguage } from "@/context/LanguageContext";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1") + "/neural";

interface NeuralPrediction {
  prediction_5d: number;
  confidence: number;
  sentiment: string;
  features?: Record<string, number>;
}

interface AlphaFactors {
  momentum: number;
  pressure: number;
  reversion: number;
  rsi: number;
}

interface Anomaly {
  type: string;
  date: string;
  price: number;
}

interface NeuralData {
  ticker: string;
  neural_prediction: NeuralPrediction;
  sentiment_score: number;
  alpha_factors: AlphaFactors;
  anomalies: Anomaly[];
}

interface ChartPoint {
  time: string;
  value: number;
  open?: number;
  high?: number;
  low?: number;
  volume?: number;
}

interface ForecastPoint {
  time: string;
  value: number;
  isForecast: boolean;
}

interface ChartDataResponse {
  status: string;
  ticker: string;
  chart_data: ChartPoint[];
  forecast: ForecastPoint[];
  stats: {
    current: number;
    change_5d: number;
    change_5d_pct: number;
    volatility_annual: number;
    sharpe: number;
    max_drawdown: number;
    prediction_5d: NeuralPrediction;
  };
}

interface FundamentalsMeta {
  name: string;
  sector: string;
  industry: string;
  exchange: string;
  marketCap: number;
  pe: number;
  eps: number;
  dividendYield: number;
  roe: number;
  roa: number;
  debtEquity: number;
  currentRatio: number;
  grossMargin: number;
  operatingMargin: number;
  netMargin: number;
  priceToBook: number;
}

interface NewsItem {
  title: string;
  source: string;
  publishedDate: string;
  url: string;
  sentimentScore: number;
}

interface PortfolioOptimizationResult {
  metrics: {
    annual_return: number;
    annual_volatility: number;
    sharpe_ratio: number;
  };
  optimized_weights: Record<string, number>;
}

export function NeuralTerminal() {
  const { isDark } = useTheme();
  const { t } = useLanguage();
  const [ticker, setTicker] = useState("NVDA");
  const [data, setData] = useState<NeuralData | null>(null);
  const [chartData, setChartData] = useState<ChartDataResponse | null>(null);
  const [fundamentals, setFundamentals] = useState<{ meta: FundamentalsMeta; news: NewsItem[] } | null>(null);
  const [loading, setLoading] = useState(false);
  const [chartLoading, setChartLoading] = useState(false);
  const [hotSignals, setHotSignals] = useState<NeuralData[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [portfolioTickers, setPortfolioTickers] = useState("AAPL,MSFT,NVDA,GOOGL");
  const [portfolioResult, setPortfolioResult] = useState<PortfolioOptimizationResult | null>(null);
  const [portfolioLoading, setPortfolioLoading] = useState(false);

  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const forecastSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const areaSeriesRef = useRef<ISeriesApi<"Area"> | null>(null);

  const isQuantum = isDark;

  // Fetch all data for a ticker with retry logic
  const fetchAllData = useCallback(async (t: string, retryCount = 0) => {
    setLoading(true);
    setChartLoading(true);
    setError(null);
    try {
      // Parallel fetch for speed
      const [analysisRes, chartRes, fundamentalsRes] = await Promise.all([
        axios.get(`${API_BASE}/analyze/${t}`, { timeout: 45000 }), // Increased timeout
        axios.get(`${API_BASE}/chart-data/${t}`, { timeout: 45000 }),
        axios.get(`${API_BASE}/fundamentals/${t}`, { timeout: 45000 }),
      ]);
      
      setData(analysisRes.data);
      setChartData(chartRes.data);
      
      if (fundamentalsRes.data.status === "success") {
        setFundamentals({
          meta: fundamentalsRes.data.meta,
          news: fundamentalsRes.data.news,
        });
      }
    } catch (err) {
      console.error(`Fetch error (attempt ${retryCount + 1}):`, err);
      
      if (retryCount < 1) {
         // Auto-retry once after 1s
         setTimeout(() => fetchAllData(t, retryCount + 1), 1000);
         return;
      }

      if (axios.isAxiosError(err)) {
        if (err.code === 'ECONNABORTED') {
          setError("Mango Quantum Engine is taking too long to respond. Please check your connection or try again.");
        } else {
          setError(err.response?.data?.detail || err.message);
        }
      } else {
        setError("Quantum Analysis Interrupted. System re-initializing...");
      }
    } finally {
      setLoading(false);
      setChartLoading(false);
    }
  }, []);


  const fetchGlobal = useCallback(async () => {
    try {
      const res = await axios.get(`${API_BASE}/signals/global`, { timeout: 60000 });
      setHotSignals(res.data.hot_signals);
    } catch (err) {
      console.error(err);
    }
  }, []);

  useEffect(() => {
    fetchAllData(ticker);
    fetchGlobal();
  }, [ticker, fetchAllData, fetchGlobal]);

  // Setup chart
  useEffect(() => {
    if (!chartContainerRef.current || !chartData) return;

    if (chartRef.current) {
      chartRef.current.remove();
      chartRef.current = null;
    }

    const bgColor = isQuantum ? "#1A0F00" : "#FFFAF5";
    const gridColor = isQuantum ? "rgba(255,179,71,0.06)" : "rgba(255,140,0,0.04)";
    const textColor = isQuantum ? "#C4956A" : "#8B6914";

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

    // Area series for history
    const areaS = chart.addAreaSeries({
      lineColor: isQuantum ? "#22d3ee" : "#4f46e5",
      topColor: isQuantum ? "rgba(34, 211, 238, 0.4)" : "rgba(79, 70, 229, 0.2)",
      bottomColor: isQuantum ? "rgba(34, 211, 238, 0)" : "rgba(79, 70, 229, 0)",
      lineWidth: 3,
      title: "Historical",
    });
    areaSeriesRef.current = areaS;

    // Forecast line (dashed)
    const forecastSeries = chart.addLineSeries({
      color: isQuantum ? "#f59e0b" : "#f59e0b",
      lineWidth: 3,
      lineStyle: LineStyle.Dashed,
      title: "Neural Forecast",
    });
    forecastSeriesRef.current = forecastSeries;

    const historyLine: LineData[] = chartData.chart_data.map((d) => ({
      time: d.time as Time,
      value: d.value,
    }));

    // Connect last history to first forecast
    const forecastLine: LineData[] = [];
    if (chartData.chart_data.length > 0 && chartData.forecast.length > 0) {
      forecastLine.push({
        time: chartData.chart_data[chartData.chart_data.length - 1].time as Time,
        value: chartData.chart_data[chartData.chart_data.length - 1].value,
      });
    }
    chartData.forecast.forEach((f) => {
      forecastLine.push({
        time: f.time as Time,
        value: f.value,
      });
    });

    areaS.setData(historyLine);
    forecastSeries.setData(forecastLine);
    chart.timeScale().fitContent();

    return () => {
      chart.remove();
      chartRef.current = null;
    };
  }, [chartData, isQuantum]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (ticker) fetchAllData(ticker);
  };

  const runPortfolioOptimization = async () => {
    setPortfolioLoading(true);
    try {
      const res = await axios.get(`${API_BASE}/portfolio/optimize?tickers=${portfolioTickers}`, {
        timeout: 60000,
      });
      setPortfolioResult(res.data);
    } catch (err) {
      console.error("Portfolio optimization error:", err);
    } finally {
      setPortfolioLoading(false);
    }
  };

  const prediction = data?.neural_prediction;
  const isBullish = (prediction?.prediction_5d ?? 0) > 0;

  return (
    <div className={`h-full min-h-screen overflow-y-auto custom-scrollbar transition-colors duration-300 ${isQuantum ? "bg-mango-bg text-mango-primary" : "bg-[#FFFAF5] text-[#FFFAF5]"}`}>
      {/* Background effects */}
      {isQuantum && (
        <div className="fixed top-0 left-0 w-full h-full overflow-hidden pointer-events-none opacity-20 z-0">
          <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-cyan-500/20 blur-[120px] rounded-full" />
          <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-purple-500/20 blur-[120px] rounded-full" />
        </div>
      )}

      <div className="relative z-10 max-w-[1600px] mx-auto p-6">
        {/* Header */}
        <header className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-8">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <div className={`p-2.5 rounded-xl border ${isQuantum ? "bg-cyan-500/10 border-cyan-500/20" : "bg-indigo-50 border-indigo-200"}`}>
                <Brain className={`w-6 h-6 ${isQuantum ? "text-cyan-400" : "text-indigo-600"}`} />
              </div>
              <div>
                <h1 className={`text-2xl font-black tracking-tighter uppercase ${isQuantum ? "bg-gradient-to-r from-cyan-400 via-white to-purple-500 bg-clip-text text-transparent" : "text-[#3D2506]"}`}>
                  Neural Intelligence
                </h1>
                <p className={`text-[10px] uppercase tracking-[0.2em] font-bold ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                  Quantum Forecasting & Alpha Universe • Tiingo Pro Data
                </p>
              </div>
            </div>
          </div>

          <form onSubmit={handleSearch} className="relative group">
            {isQuantum && (
              <div className="absolute -inset-0.5 bg-gradient-to-r from-cyan-500 to-purple-600 rounded-xl blur opacity-20 group-hover:opacity-40 transition duration-1000" />
            )}
            <input
              type="text"
              value={ticker}
              onChange={(e) => setTicker(e.target.value.toUpperCase())}
              placeholder="ENTER TICKER..."
              className={`relative border rounded-xl px-5 py-3 pl-12 focus:outline-none w-72 transition-all font-bold tracking-widest text-sm ${
                isQuantum
                  ? "bg-mango-card border-mango-border focus:border-cyan-500/50 text-mango-primary"
                  : "bg-white border-mango-border focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 text-[#3D2506]"
              }`}
            />
            <Search className={`absolute left-4 top-3.5 w-5 h-5 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`} />
            <button type="submit" className="hidden">Search</button>
          </form>
        </header>

        {error && (
          <div className={`mb-6 p-5 border rounded-3xl text-sm flex flex-col md:flex-row items-center justify-between gap-4 animate-in fade-in slide-in-from-top-2 ${isQuantum ? "bg-red-500/10 border-red-500/20 text-red-400 shadow-[0_0_20px_rgba(239,68,68,0.1)]" : "bg-red-50 border-red-200 text-red-600 shadow-sm"}`}>
            <div className="flex items-center gap-3">
              <div className={`p-2 rounded-full ${isQuantum ? "bg-red-500/20" : "bg-red-100"}`}>
                <AlertTriangle size={20} /> 
              </div>
              <div>
                <p className="font-black uppercase text-[10px] tracking-widest mb-0.5">Quantum Interference Detected</p>
                <p className="font-medium opacity-80">{error}</p>
              </div>
            </div>
            <button 
              onClick={() => fetchAllData(ticker)}
              className={`px-6 py-2.5 rounded-xl font-black text-[11px] uppercase tracking-widest transition-all
                ${isQuantum ? "bg-red-500/20 hover:bg-red-500/30 text-red-400 border border-red-500/30" : "bg-red-600 hover:bg-red-700 text-mango-text-inverse shadow-lg shadow-red-600/20"}
              `}
            >
              Re-Sync Engine
            </button>
          </div>
        )}


        <div className="grid grid-cols-12 gap-6">
          {/* Left Column */}
          <div className="col-span-12 lg:col-span-3 space-y-6">
            {/* Hot Signals */}
            <section className={`border rounded-2xl p-6 overflow-hidden relative group ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border shadow-sm"}`}>
              <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-6 flex items-center gap-2 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                <Activity className={`w-3 h-3 ${isQuantum ? "text-cyan-400" : "text-indigo-500"}`} /> High Conviction Signals
              </h2>
              <div className="space-y-5">
                {hotSignals.length > 0 ? (
                  hotSignals.map((sig, i) => (
                    <motion.div
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.1 }}
                      key={i}
                      className={`flex justify-between items-center group/item cursor-pointer p-2 rounded-xl transition-all ${isQuantum ? "hover:bg-[#FF8C00]/5" : "hover:bg-mango-bg"}`}
                      onClick={() => { setTicker(sig.ticker); fetchAllData(sig.ticker); }}
                    >
                      <div>
                        <div className={`font-black text-sm group-hover/item:text-cyan-400 transition-colors ${isQuantum ? "" : "text-[#3D2506]"}`}>
                          {sig.ticker}
                        </div>
                        <div className={`text-[9px] font-mono ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                          CONV: {sig.neural_prediction.confidence}%
                        </div>
                      </div>
                      <div className={`text-xs font-black px-2 py-1 rounded ${sig.neural_prediction.prediction_5d > 0 ? "bg-green-500/10 text-green-400" : "bg-red-500/10 text-red-400"}`}>
                        {sig.neural_prediction.prediction_5d > 0 ? "+" : ""}
                        {sig.neural_prediction.prediction_5d}%
                      </div>
                    </motion.div>
                  ))
                ) : (
                  <div className={`flex items-center gap-3 text-[10px] font-bold animate-pulse ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                    <Loader2 size={14} className="animate-spin" /> SCANNING MARKETS...
                  </div>
                )}
              </div>
            </section>

            {/* Anomalies */}
            <section className={`border rounded-2xl p-6 ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border shadow-sm"}`}>
              <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-6 flex items-center gap-2 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                <ShieldAlert className="w-3 h-3 text-red-500" /> Anomaly Scanner
              </h2>
              <div className="space-y-4">
                {data && data.anomalies && data.anomalies.length > 0 ? (
                  data.anomalies.map((an, i) => (
                    <div key={i} className={`p-4 border-l-2 border-red-500/50 rounded-r-xl ${isQuantum ? "bg-mango-card-elevated" : "bg-red-50/50"}`}>
                      <div className="text-[10px] text-red-400 font-black mb-1 uppercase tracking-tighter">{an.type}</div>
                      <div className="flex justify-between items-center">
                        <div className={`text-[10px] font-mono ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                          {new Date(an.date).toLocaleDateString()}
                        </div>
                        <div className="text-[10px] font-bold text-mango-primary">${an.price?.toFixed(2) ?? '0.00'}</div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className={`text-[10px] font-bold uppercase tracking-widest italic ${isQuantum ? "text-[#6B5210]" : "text-mango-secondary"}`}>
                    No abnormal patterns detected.
                  </div>
                )}
              </div>
            </section>

            {/* Fundamentals */}
            {fundamentals && (
              <section className={`border rounded-2xl p-6 ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border shadow-sm"}`}>
                <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-4 flex items-center gap-2 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                  <BarChart3 size={14} className="text-mango-accent" /> Fundamentals (Tiingo)
                </h2>
                <div className="space-y-3">
                  <FundRow label="Market Cap" value={fundamentals.meta.marketCap ? `$${(fundamentals.meta.marketCap / 1e9).toFixed(2)}B` : "—"} isDark={isQuantum} />
                  <FundRow label="P/E Ratio" value={fundamentals.meta.pe ? fundamentals.meta.pe.toFixed(2) : "—"} isDark={isQuantum} />
                  <FundRow label="EPS" value={fundamentals.meta.eps ? `$${fundamentals.meta.eps.toFixed(2)}` : "—"} isDark={isQuantum} />
                  <FundRow label="ROE" value={fundamentals.meta.roe ? `${(fundamentals.meta.roe * 100).toFixed(1)}%` : "—"} isDark={isQuantum} />
                  <FundRow label="Gross Margin" value={fundamentals.meta.grossMargin ? `${(fundamentals.meta.grossMargin * 100).toFixed(1)}%` : "—"} isDark={isQuantum} />
                  <FundRow label="Debt/Equity" value={fundamentals.meta.debtEquity ? fundamentals.meta.debtEquity.toFixed(2) : "—"} isDark={isQuantum} />
                </div>
              </section>
            )}
          </div>

          {/* Center Column */}
          <div className="col-span-12 lg:col-span-6 space-y-6">
            {/* Main Prediction Card */}
            <div className={`border rounded-[2.5rem] p-8 lg:p-10 relative overflow-hidden group shadow-2xl ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border"}`}>
              {isQuantum && (
                <div className="absolute inset-0 opacity-10 pointer-events-none bg-[url('https://www.transparenttextures.com/patterns/carbon-fibre.png')]" />
              )}

              {loading || chartLoading ? (
                <div className="h-80 flex flex-col items-center justify-center space-y-6">
                  <div className="relative">
                    <div className="w-20 h-20 border-2 border-cyan-500/20 rounded-full animate-ping" />
                    <Brain className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-10 h-10 text-cyan-400 animate-pulse" />
                  </div>
                  <div className="text-center">
                    <div className="text-cyan-400 font-mono text-xs tracking-[0.3em] font-bold mb-2">NEURAL BACKPROPAGATION</div>
                    <div className="w-48 h-1 bg-[#FF8C00]/5 rounded-full overflow-hidden">
                      <motion.div
                        initial={{ x: "-100%" }}
                        animate={{ x: "100%" }}
                        transition={{ repeat: Infinity, duration: 1.5, ease: "linear" }}
                        className="w-1/2 h-full bg-gradient-to-r from-transparent via-cyan-500 to-transparent"
                      />
                    </div>
                  </div>
                </div>
              ) : chartData ? (
                <div className="relative z-10">
                  <div className="flex flex-col md:flex-row justify-between items-start md:items-start mb-8 gap-6">
                    <div>
                      <div className="flex items-center gap-2 mb-2">
                        <span className={`px-2 py-0.5 rounded text-[9px] font-black tracking-widest border uppercase ${isQuantum ? "bg-cyan-500/10 text-cyan-400 border-cyan-500/20" : "bg-indigo-50 text-indigo-600 border-indigo-200"}`}>
                          Machine Intelligence
                        </span>
                        <div className="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse shadow-[0_0_10px_rgba(34,197,94,0.5)]" />
                      </div>
                      <h3 className={`text-5xl lg:text-7xl font-black tracking-tighter mb-1 ${isQuantum ? "bg-gradient-to-b from-white to-gray-500 bg-clip-text text-transparent" : "text-[#3D2506]"}`}>
                        {chartData.ticker}
                      </h3>
                      <p className={`font-mono text-xs uppercase tracking-widest ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                        Temporal Horizon: 5 Trading Days
                      </p>
                    </div>
                    <div className="text-right">
                      <div className={`text-5xl lg:text-6xl font-black mb-1 ${isBullish ? "text-green-400 drop-shadow-[0_0_15px_rgba(74,222,128,0.3)]" : "text-red-400 drop-shadow-[0_0_15px_rgba(248,113,113,0.3)]"}`}>
                        {isBullish ? "+" : ""}{prediction?.prediction_5d ?? 0}%
                      </div>
                      <div className={`text-[10px] font-black uppercase tracking-[0.2em] ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                        Neural Confidence: {prediction?.confidence ?? 0}%
                      </div>
                    </div>
                  </div>

                  {/* Metrics */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
                    <MetricBox
                      label="Social Sentiment"
                      value={prediction?.sentiment?.toUpperCase() ?? "NEUTRAL"}
                      icon={data && data.sentiment_score > 0.1 ? <TrendingUp size={18} /> : <TrendingDown size={18} />}
                      color={data && data.sentiment_score > 0.1 ? "text-cyan-400" : "text-red-400"}
                      isDark={isQuantum}
                    />
                    <MetricBox
                      label="Volatility (Annual)"
                      value={`${chartData.stats.volatility_annual}%`}
                      icon={<Activity size={18} className="text-orange-400" />}
                      color="text-orange-400"
                      isDark={isQuantum}
                    />
                    <MetricBox
                      label="Sharpe Ratio"
                      value={chartData.stats.sharpe?.toFixed(2) ?? '0.00'}
                      icon={<Target size={18} className="text-purple-400" />}
                      color="text-purple-400"
                      isDark={isQuantum}
                    />
                  </div>

                  {/* Chart */}
                  <div className="h-72 w-full relative">
                    <div ref={chartContainerRef} className="h-full w-full" />
                    <div className="flex justify-between px-2 mt-2">
                      <span className={`text-[9px] font-mono font-bold ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>HISTORICAL DATA</span>
                      <span className={`text-[9px] font-mono font-bold ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>NEURAL FORECAST</span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className={`h-80 flex items-center justify-center font-black tracking-widest text-sm italic ${isQuantum ? "text-[#6B5210]" : "text-mango-secondary"}`}>
                  INITIALIZING QUANTUM TERMINAL...
                </div>
              )}
            </div>

            {/* Alpha Factors */}
            {data && (
              <div className={`border rounded-3xl p-8 ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border shadow-sm"}`}>
                <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-8 flex items-center gap-2 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                  <Cpu className={`w-3 h-3 ${isQuantum ? "text-purple-500" : "text-indigo-500"}`} /> Alpha Factors (Alpha101 Inspired)
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                  {/* Radar placeholder - using bars instead for reliability */}
                  <div className="space-y-5">
                    {[
                      { label: "Institutional Pressure", value: data.alpha_factors.pressure, color: "bg-cyan-500", desc: "Volume trend relative to price change" },
                      { label: "Volatility Momentum", value: data.alpha_factors.momentum, color: "bg-purple-500", desc: "Volatility-adjusted price divergence" },
                      { label: "Mean Reversion", value: data.alpha_factors.reversion, color: "bg-pink-500", desc: "Extreme overbought/oversold signal" },
                      { label: "RSI Strength", value: (data.alpha_factors.rsi - 50) / 50, color: "bg-amber-500", desc: "Relative Strength Index normalized" },
                    ].map((factor) => (
                      <AlphaMetricBar key={factor.label} {...factor} isDark={isQuantum} />
                    ))}
                  </div>
                  <div className={`rounded-2xl p-6 border ${isQuantum ? "bg-mango-card-elevated/30 border-mango-border" : "bg-mango-bg/50 border-mango-border"}`}>
                    <h3 className={`text-[10px] font-black uppercase tracking-widest mb-4 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                      Feature Importance
                    </h3>
                    {prediction?.features && Object.entries(prediction.features).map(([key, val]) => (
                      <div key={key} className="flex justify-between items-center py-2 border-b border-mango-border last:border-0">
                        <span className={`text-[10px] font-bold uppercase tracking-tighter ${isQuantum ? "text-[#A07820]" : "text-mango-secondary"}`}>
                          {key.replace(/_/g, " ")}
                        </span>
                        <span className={`text-xs font-mono font-bold ${isQuantum ? "text-mango-primary" : "text-[#3D2506]"}`}>
                          {typeof val === "number" ? val.toFixed(4) : val}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Right Column */}
          <div className="col-span-12 lg:col-span-3 space-y-6">
            {/* News */}
            <section className={`border rounded-2xl p-6 overflow-hidden ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border shadow-sm"}`}>
              <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-4 flex items-center gap-2 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                <Newspaper size={14} className="text-mango-accent" /> News Intelligence
              </h2>
              <div className="space-y-4 max-h-[400px] overflow-y-auto custom-scrollbar">
                {fundamentals?.news && fundamentals.news.length > 0 ? (
                  fundamentals.news.slice(0, 8).map((n, i) => (
                    <div key={i} className="group">
                      <a href={n.url} target="_blank" rel="noreferrer" className="block">
                        <p className={`text-[11px] font-bold leading-snug group-hover:text-mango-accent transition-colors line-clamp-2 ${isQuantum ? "text-gray-300" : "text-[#3D2506]"}`}>
                          {n.title}
                        </p>
                      </a>
                      <div className="flex items-center justify-between mt-1">
                        <span className={`text-[9px] font-bold ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>{n.source}</span>
                        <span className={`text-[9px] font-black px-1.5 py-0.5 rounded ${n.sentimentScore > 0.2 ? "bg-green-500/10 text-green-400" : n.sentimentScore < -0.2 ? "bg-red-500/10 text-red-400" : "bg-[#FF8C00]/5 text-[#A07820]"}`}>
                          {n.sentimentScore > 0.2 ? "Bullish" : n.sentimentScore < -0.2 ? "Bearish" : "Neutral"}
                        </span>
                      </div>
                      {i < (fundamentals.news.length - 1) && <div className={`mt-3 border-b ${isQuantum ? "border-mango-border" : "border-mango-border/30"}`} />}
                    </div>
                  ))
                ) : (
                  <p className={`text-[10px] font-bold italic ${isQuantum ? "text-[#6B5210]" : "text-mango-secondary"}`}>No news available</p>
                )}
              </div>
            </section>

            {/* Portfolio Optimizer */}
            <section className={`border rounded-2xl p-6 relative overflow-hidden group ${isQuantum ? "bg-mango-card border-mango-border" : "bg-white border-mango-border shadow-sm"}`}>
              <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-4 flex items-center gap-2 ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>
                <PieChart size={14} className="text-orange-400" /> Portfolio Optimizer
              </h2>
              <div className="space-y-3">
                <input
                  type="text"
                  value={portfolioTickers}
                  onChange={(e) => setPortfolioTickers(e.target.value.toUpperCase())}
                  placeholder="AAPL,MSFT,NVDA..."
                  className={`w-full text-xs font-bold tracking-wider border rounded-lg px-3 py-2 focus:outline-none ${
                    isQuantum ? "bg-mango-card-elevated/50 border-mango-border text-mango-primary focus:border-cyan-500/30" : "bg-mango-bg border-mango-border text-[#3D2506] focus:border-indigo-500"
                  }`}
                />
                <button
                  onClick={runPortfolioOptimization}
                  disabled={portfolioLoading}
                  className="w-full py-2.5 bg-gradient-to-r from-cyan-500/20 to-purple-500/20 border border-cyan-500/30 text-cyan-400 text-[10px] uppercase font-black tracking-[0.2em] rounded-xl hover:bg-cyan-500/10 transition-all disabled:opacity-50"
                >
                  {portfolioLoading ? (
                    <span className="flex items-center justify-center gap-2">
                      <Loader2 size={14} className="animate-spin" /> Optimizing...
                    </span>
                  ) : (
                    "Run Markowitz Optimizer"
                  )}
                </button>
              </div>

              {portfolioResult && (
                <div className="mt-5 space-y-3">
                  <div className={`grid grid-cols-3 gap-2 text-center p-3 rounded-xl ${isQuantum ? "bg-mango-card-elevated/50" : "bg-mango-bg"}`}>
                    <div>
                      <p className={`text-[8px] font-black uppercase tracking-widest ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>Return</p>
                      <p className="text-sm font-black text-green-400">{((portfolioResult.metrics.annual_return ?? 0) * 100).toFixed(1)}%</p>
                    </div>
                    <div>
                      <p className={`text-[8px] font-black uppercase tracking-widest ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>Vol</p>
                      <p className="text-sm font-black text-amber-400">{((portfolioResult.metrics.annual_volatility ?? 0) * 100).toFixed(1)}%</p>
                    </div>
                    <div>
                      <p className={`text-[8px] font-black uppercase tracking-widest ${isQuantum ? "text-[#8B6914]" : "text-mango-secondary"}`}>Sharpe</p>
                      <p className="text-sm font-black text-cyan-400">{portfolioResult.metrics.sharpe_ratio}</p>
                    </div>
                  </div>
                  <div className="space-y-2">
                    {Object.entries(portfolioResult.optimized_weights)
                      .sort((a, b) => (b[1] as number) - (a[1] as number))
                      .map(([t, w]) => (
                        <div key={t}>
                          <div className="flex justify-between text-[10px] mb-1 font-black">
                            <span className={isQuantum ? "text-[#A07820]" : "text-mango-secondary"}>{t}</span>
                            <span className={isQuantum ? "text-mango-primary font-mono" : "text-[#3D2506] font-mono"}>{((w as number) * 100).toFixed(1)}%</span>
                          </div>
                          <div className={`w-full h-1 rounded-full overflow-hidden ${isQuantum ? "bg-mango-card-elevated/50" : "bg-mango-bg"}`}>
                            <motion.div
                              initial={{ width: 0 }}
                              animate={{ width: `${(w as number) * 100}%` }}
                              transition={{ duration: 1 }}
                              className="h-full bg-gradient-to-r from-cyan-500 to-purple-500"
                            />
                          </div>
                        </div>
                      ))}
                  </div>
                </div>
              )}
            </section>

            {/* Engine Logs */}
            <section className={`border rounded-2xl p-6 ${isQuantum ? "bg-gradient-to-br from-cyan-500/5 to-transparent border-mango-border" : "bg-indigo-50/50 border-indigo-100"}`}>
              <h2 className={`text-[10px] font-black uppercase tracking-[0.2em] mb-4 flex items-center gap-2 ${isQuantum ? "text-cyan-400" : "text-indigo-600"}`}>
                <Activity className="w-3 h-3" /> Engine Status
              </h2>
              <div className="space-y-2 font-mono text-[9px]">
                <LogItem label="TIINGO_API" status="CONNECTED" color={isQuantum ? "text-cyan-500" : "text-indigo-600"} isDark={isQuantum} />
                <LogItem label="ML_MODEL" status="LOADED v4.2" color="text-green-500" isDark={isQuantum} />
                <LogItem label="DATA_FLOW" status="SYNCED" color="text-green-500" isDark={isQuantum} />
                <LogItem label="PREDICTION" status={chartData ? "COMPUTED" : "PENDING"} color={chartData ? "text-green-500" : "text-yellow-500"} isDark={isQuantum} />
                <LogItem label="COMPUTE" status="OPTIMAL" color={isQuantum ? "text-cyan-500" : "text-indigo-600"} isDark={isQuantum} />
                <div className={`mt-4 p-3 rounded-xl border leading-relaxed text-[8px] font-sans italic ${isQuantum ? "bg-mango-card-elevated/20 border-mango-border text-[#8B6914]" : "bg-white border-indigo-100 text-mango-secondary"}`}>
                  Engine utilizes Random Forest Regressors with Tiingo Pro institutional-grade data ingestion. Alpha factors computed via Qlib/Alpha101 methodology.
                </div>
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricBox({ label, value, icon, color, isDark }: {
  label: string;
  value: string;
  icon: React.ReactNode;
  color: string;
  isDark: boolean;
}) {
  return (
    <div className={`rounded-2xl p-4 border transition-all group/metric hover:border-cyan-500/30 ${isDark ? "bg-mango-card-elevated/30 border-mango-border" : "bg-mango-bg/50 border-mango-border"}`}>
      <div className={`text-[9px] font-black uppercase tracking-widest mb-2 ${isDark ? "text-[#8B6914]" : "text-mango-secondary"}`}>{label}</div>
      <div className={`text-base font-black flex items-center gap-2 ${color}`}>
        {icon}
        {value}
      </div>
    </div>
  );
}

function AlphaMetricBar({ label, value, color, desc, isDark }: {
  label: string;
  value: number;
  color: string;
  desc: string;
  isDark: boolean;
}) {
  const displayVal = typeof value === "number" ? value.toFixed(4) : "0.0000";
  const width = Math.min(Math.abs(value || 0) * 100, 100);

  return (
    <div className="group/metric">
      <div className="flex justify-between items-center mb-1.5">
        <span className={`text-[10px] font-black uppercase tracking-tighter ${isDark ? "text-[#A07820]" : "text-mango-secondary"}`}>{label}</span>
        <span className={`text-xs font-mono font-bold ${isDark ? "text-mango-primary" : "text-[#3D2506]"}`}>{displayVal}</span>
      </div>
      <div className={`w-full h-1 rounded-full overflow-hidden mb-2 ${isDark ? "bg-mango-card-elevated/50" : "bg-mango-bg"}`}>
        <motion.div initial={{ width: 0 }} animate={{ width: `${width}%` }} transition={{ duration: 1 }} className={`${color} h-full`} />
      </div>
      <p className={`text-[9px] leading-tight transition-colors ${isDark ? "text-[#8B6914] group-hover/metric:text-[#A07820]" : "text-mango-secondary group-hover/metric:text-mango-primary"}`}>
        {desc}
      </p>
    </div>
  );
}

function FundRow({ label, value, isDark }: { label: string; value: string; isDark: boolean }) {
  return (
    <div className="flex justify-between items-center py-1.5 border-b border-mango-border last:border-0">
      <span className={`text-[10px] font-bold uppercase tracking-tighter ${isDark ? "text-[#A07820]" : "text-mango-secondary"}`}>{label}</span>
      <span className={`text-xs font-black ${isDark ? "text-mango-primary" : "text-[#3D2506]"}`}>{value}</span>
    </div>
  );
}

function LogItem({ label, status, color, isDark }: { label: string; status: string; color: string; isDark: boolean }) {
  return (
    <div className={`flex justify-between items-center border-b pb-1.5 ${isDark ? "border-white/[0.02]" : "border-mango-border/20"}`}>
      <span className={`font-bold tracking-tighter ${isDark ? "text-[#8B6914]" : "text-mango-secondary"}`}>[{label}]</span>
      <span className={`${color} font-black`}>{status}</span>
    </div>
  );
}
