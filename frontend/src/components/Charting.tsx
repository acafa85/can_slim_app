"use client";

import React, { useState, useEffect, useCallback, useRef, useMemo } from "react";
import axios from "axios";
import { useToast } from "@/context/ToastContext";
import { useLanguage } from "@/context/LanguageContext";
import { LoadingWrapper } from "./LoadingWrapper";
import {
  TrendingUp, TrendingDown, BarChart3, CandlestickChart, Activity,
  Maximize2, RotateCcw, Camera, Layers, X, ChevronDown, Minus,
  ArrowUpRight, ArrowDownRight, Zap, Target, Gauge, BarChart2,
  LineChart, AreaChart, Search, AlertCircle, RefreshCw, Globe, Sparkles, Cpu, Binary
} from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { createChart, ColorType, CrosshairMode, LineStyle } from "lightweight-charts";
import type { IChartApi, ISeriesApi, DeepPartial, ChartOptions } from "lightweight-charts";
import { motion, AnimatePresence } from "framer-motion";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

type TimeRange = "1D" | "5D" | "1M" | "3M" | "6M" | "1Y" | "2Y" | "5Y";
type ChartTypeKey = "candlestick" | "line" | "area" | "baseline";
type IndicatorKey = "sma20" | "sma50" | "sma200" | "ema12" | "ema26" | "bb" | "rsi" | "macd" | "stochastic" | "ichimoku" | "atr" | "obv" | "vwap" | "fibonacci" | "volume" | "rs_line" | "stage";

interface OHLCVData { time: string | number; open: number; high: number; low: number; close: number; volume: number; }
interface IndicatorData { times: (string | number)[]; sma20: (number | null)[]; sma50: (number | null)[]; sma200: (number | null)[]; ema12: (number | null)[]; ema26: (number | null)[]; bb_upper: (number | null)[]; bb_middle: (number | null)[]; bb_lower: (number | null)[]; rsi: (number | null)[]; macd_line: (number | null)[]; macd_signal: (number | null)[]; macd_histogram: (number | null)[]; stoch_k: (number | null)[]; stoch_d: (number | null)[]; ichimoku_tenkan: (number | null)[]; ichimoku_kijun: (number | null)[]; ichimoku_senkou_a: (number | null)[]; ichimoku_senkou_b: (number | null)[]; ichimoku_chikou: (number | null)[]; atr: (number | null)[]; obv: (number | null)[]; vwap: (number | null)[]; fibonacci: Record<string, number>; rs_line: (number | null)[]; stage: (number | null)[]; }

const TIME_RANGES: { key: TimeRange; label: string; period: string; interval: string }[] = [
  { key: "1D", label: "1D", period: "1d", interval: "5m" },
  { key: "5D", label: "5D", period: "5d", interval: "15m" },
  { key: "1M", label: "1M", period: "1mo", interval: "1d" },
  { key: "3M", label: "3M", period: "3mo", interval: "1d" },
  { key: "6M", label: "6M", period: "6mo", interval: "1d" },
  { key: "1Y", label: "1Y", period: "1y", interval: "1d" },
  { key: "2Y", label: "2Y", period: "2y", interval: "1wk" },
  { key: "5Y", label: "5Y", period: "5y", interval: "1wk" },
];

const CHART_TYPES: { key: ChartTypeKey; label: string; icon: React.ReactNode }[] = [
  { key: "candlestick", label: "Candlestick", icon: <CandlestickChart size={14} /> },
  { key: "line", label: "Line", icon: <LineChart size={14} /> },
  { key: "area", label: "Area", icon: <AreaChart size={14} /> },
  { key: "baseline", label: "Baseline", icon: <Minus size={14} /> },
];

interface IndicatorMeta { key: IndicatorKey; label: string; category: "overlay" | "oscillator" | "volume" | "special"; color: string; description: string; }
const INDICATORS: IndicatorMeta[] = [
  { key: "sma20", label: "SMA 20", category: "overlay", color: "#f7ca18", description: "Simple Moving Average 20" },
  { key: "sma50", label: "SMA 50", category: "overlay", color: "#e67e22", description: "Simple Moving Average 50" },
  { key: "sma200", label: "SMA 200", category: "overlay", color: "#e74c3c", description: "Simple Moving Average 200" },
  { key: "ema12", label: "EMA 12", category: "overlay", color: "#a855f7", description: "Exponential Moving Average 12" },
  { key: "ema26", label: "EMA 26", category: "overlay", color: "#3b82f6", description: "Exponential Moving Average 26" },
  { key: "bb", label: "Bollinger", category: "overlay", color: "#36c5f0", description: "Bollinger Bands (20, 2σ)" },
  { key: "vwap", label: "VWAP", category: "overlay", color: "#FF8C00", description: "Volume Weighted Avg Price" },
  { key: "ichimoku", label: "Ichimoku", category: "overlay", color: "#06b6d4", description: "Ichimoku Cloud System" },
  { key: "fibonacci", label: "Fibonacci", category: "overlay", color: "#facc15", description: "Fibonacci Retracement" },
  { key: "rs_line", label: "RS Line", category: "oscillator", color: "#3b82f6", description: "Relative Strength vs SPY" },
  { key: "stage", label: "Stage Analysis", category: "special", color: "#FF8C00", description: "Weinstein Stage Analysis" },
  { key: "volume", label: "Volume", category: "volume", color: "#8B6914", description: "Volume Bars" },
  { key: "rsi", label: "RSI (14)", category: "oscillator", color: "#ab6df6", description: "Relative Strength Index" },
  { key: "macd", label: "MACD", category: "oscillator", color: "#FF8C00", description: "Moving Average Convergence" },
  { key: "stochastic", label: "Stochastic", category: "oscillator", color: "#ec4899", description: "Stochastic Oscillator (14,3)" },
  { key: "atr", label: "ATR (14)", category: "oscillator", color: "#f97316", description: "Average True Range" },
  { key: "obv", label: "OBV", category: "oscillator", color: "#14b8a6", description: "On Balance Volume" },
];

function getChartOptions(dark: boolean): DeepPartial<ChartOptions> {
  const textColor = "#94a3b8";
  const gridColor = "rgba(255,255,255,0.03)";
  const crosshairColor = "rgba(255,140,0,0.8)";
  const labelBg = "#FF8C00";
  const borderColor = "rgba(255,255,255,0.05)";
  return {
    layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor, fontFamily: "'Outfit', sans-serif", fontSize: 11 },
    grid: { vertLines: { color: gridColor }, horzLines: { color: gridColor } },
    crosshair: { mode: CrosshairMode.Normal, vertLine: { color: crosshairColor, width: 1, style: LineStyle.Dashed, labelVisible: true, labelBackgroundColor: labelBg }, horzLine: { color: crosshairColor, width: 1, style: LineStyle.Dashed, labelVisible: true, labelBackgroundColor: labelBg } },
    timeScale: { borderColor, timeVisible: true, secondsVisible: false, rightOffset: 5, barSpacing: 10, fixLeftEdge: true },
    rightPriceScale: { borderColor, scaleMargins: { top: 0.1, bottom: 0.1 }, autoScale: true },
    handleScroll: { mouseWheel: true, pressedMouseMove: true },
    handleScale: { mouseWheel: true, pinch: true },
  };
}

function OscillatorPanel({ title, data, times, color, secondaryData, secondaryColor, histogramData, zones, height = 140 }: { title: string; data: (number | null)[]; times: (string | number)[]; color: string; secondaryData?: (number | null)[]; secondaryColor?: string; histogramData?: (number | null)[]; zones?: { value: number; color: string; label: string }[]; height?: number; }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  useEffect(() => {
    if (!containerRef.current || !data || data.length === 0 || times.length === 0) return;
    if (chartRef.current) { chartRef.current.remove(); chartRef.current = null; }
    const chart = createChart(containerRef.current, { ...getChartOptions(false), height, rightPriceScale: { borderColor: "rgba(255,140,0,0.06)", scaleMargins: { top: 0.15, bottom: 0.15 } } });
    chartRef.current = chart;
    if (histogramData) {
      const histSeries = chart.addHistogramSeries({ color: "#FF8C00", priceLineVisible: false, lastValueVisible: false });
      histSeries.setData(histogramData.map((v, i) => (v !== null && i < times.length ? { time: times[i] as string, value: v, color: v >= 0 ? "rgba(34,197,94,0.4)" : "rgba(239,68,68,0.4)" } : null)).filter((e): e is NonNullable<typeof e> => e !== null));
    }
    const mainSeries = chart.addLineSeries({ color, lineWidth: 2, priceLineVisible: false, lastValueVisible: true });
    mainSeries.setData(data.map((v, i) => (v !== null && i < times.length ? { time: times[i] as string, value: v } : null)).filter((e): e is NonNullable<typeof e> => e !== null));
    if (secondaryData && secondaryColor) {
      const secSeries = chart.addLineSeries({ color: secondaryColor, lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false });
      secSeries.setData(secondaryData.map((v, i) => (v !== null && i < times.length ? { time: times[i] as string, value: v } : null)).filter((e): e is NonNullable<typeof e> => e !== null));
    }
    if (zones) { zones.forEach(z => { mainSeries.createPriceLine({ price: z.value, color: z.color, lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: z.label }); }); }
    chart.timeScale().fitContent();
    return () => { if (chartRef.current) chartRef.current.remove(); };
  }, [data, times, color, secondaryData, secondaryColor, histogramData, zones, height]);
  return <div className="relative border-t border-white/5 bg-white/[0.01]"><div className="absolute top-4 left-6 z-10 flex items-center gap-3"><span className="text-[10px] font-black uppercase tracking-[0.2em] text-gray-500">{title}</span></div><div ref={containerRef} style={{ height }} /></div>;
}

export function Charting() {
  const [ticker, setTicker] = useState("AAPL");
  const [timeRange, setTimeRange] = useState<TimeRange>("6M");
  const [chartType, setChartType] = useState<ChartTypeKey>("candlestick");
  const [activeIndicators, setActiveIndicators] = useState<Set<IndicatorKey>>(new Set(["volume", "rs_line", "stage"]));
  const [ohlcvData, setOhlcvData] = useState<OHLCVData[]>([]);
  const [indicatorData, setIndicatorData] = useState<IndicatorData | null>(null);
  const [loading, setLoading] = useState(false);
  const [crosshairData, setCrosshairData] = useState<OHLCVData | null>(null);
  const mainChartRef = useRef<IChartApi | null>(null);
  const mainChartContainerRef = useRef<HTMLDivElement>(null);
  const { showToast } = useToast();
  const { t } = useLanguage();
  const rangeConfig = useMemo(() => TIME_RANGES.find(r => r.key === timeRange)!, [timeRange]);

  const fetchData = useCallback(async (tkr: string, range: typeof rangeConfig) => {
    setLoading(true);
    try {
      const [ohlcvRes, indRes] = await Promise.all([
        axios.get(`${API_URL}/charting/history/${tkr}`, { params: { period: range.period, interval: range.interval } }),
        axios.get(`${API_URL}/charting/indicators/${tkr}`, { params: { period: range.period, interval: range.interval } }),
      ]);
      setOhlcvData(ohlcvRes.data?.data || []);
      setIndicatorData(indRes.data?.indicators || null);
    } catch { showToast("error", t('toast_chart_data_error')); }
    finally { setLoading(false); }
  }, [t, showToast]);

  useEffect(() => { fetchData(ticker, rangeConfig); }, [ticker, rangeConfig, fetchData]);

  useEffect(() => {
    if (!mainChartContainerRef.current || ohlcvData.length === 0) return;
    if (mainChartRef.current) mainChartRef.current.remove();
    const chart = createChart(mainChartContainerRef.current, { ...getChartOptions(false), width: mainChartContainerRef.current.clientWidth, height: mainChartContainerRef.current.clientHeight });
    mainChartRef.current = chart;
    const series = chartType === "candlestick" ? chart.addCandlestickSeries({ upColor: "#FF8C00", downColor: "#f9375e", borderUpColor: "#FF8C00", borderDownColor: "#f9375e", wickUpColor: "rgba(255,140,0,0.5)", wickDownColor: "rgba(249,55,94,0.5)" }) : chart.addLineSeries({ color: "#FF8C00", lineWidth: 2 });
    series.setData(ohlcvData.map(d => ({ time: d.time as string, open: d.open, high: d.high, low: d.low, close: d.close, value: d.close } as any)));
    if (indicatorData && indicatorData.times) {
      const addLine = (vals: (number | null)[], color: string, width = 1) => {
        const s = chart.addLineSeries({ color, lineWidth: width, priceLineVisible: false, lastValueVisible: false });
        s.setData(vals.map((v, i) => (v !== null && i < indicatorData.times.length ? { time: indicatorData.times[i] as string, value: v } : null)).filter((e): e is any => e !== null));
      };
      if (activeIndicators.has("sma20")) addLine(indicatorData.sma20, "#f7ca18");
      if (activeIndicators.has("sma50")) addLine(indicatorData.sma50, "#e67e22");
      if (activeIndicators.has("sma200")) addLine(indicatorData.sma200, "#e74c3c");
      if (activeIndicators.has("vwap")) addLine(indicatorData.vwap, "#FF8C00", 2);
    }
    chart.subscribeCrosshairMove(p => { if (p.time) setCrosshairData(ohlcvData.find(d => d.time === p.time) || null); else setCrosshairData(null); });
    chart.timeScale().fitContent();
    const ro = new ResizeObserver(() => { if (mainChartRef.current && mainChartContainerRef.current) mainChartRef.current.applyOptions({ width: mainChartContainerRef.current.clientWidth }); });
    ro.observe(mainChartContainerRef.current);
    return () => { ro.disconnect(); if (mainChartRef.current) mainChartRef.current.remove(); };
  }, [ohlcvData, chartType, indicatorData, activeIndicators]);

  return (
    <div className="flex flex-col h-full bg-[#090A0F] text-[#E2E8F0] overflow-hidden selection:bg-mango-accent selection:text-[#090A0F] font-sans">
      
      {/* ─── QUANTUM HERO ─────────────────────────────────────────────────── */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
        className="relative px-10 pt-16 pb-20 bg-gradient-to-br from-[#090A0F] via-[#0B0E14] to-[#090A0F] border-b border-white/5 overflow-hidden shrink-0"
      >
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/5 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-mango-accent/20 to-transparent" />
        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-end gap-10">
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full bg-mango-accent/10 border border-mango-accent/20 backdrop-blur-md">
                <Sparkles size={16} className="text-mango-accent animate-spin-slow" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">Neural Core v4.1</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-white/[0.03] border border-white/10 flex items-center gap-3">
                <Globe size={14} className="text-gray-400" />
                <span className="text-[10px] font-black text-gray-400 uppercase tracking-widest">{t('chart_sync_active')}</span>
              </div>
            </div>
            <h1 className="text-5xl lg:text-8xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('chart_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-xl text-gray-400 max-w-3xl font-medium leading-relaxed">{t('chart_subtitle')}</p>
          </div>

          <div className="flex flex-col gap-4">
             <div className="bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-[2.5rem] p-8 shadow-[0_20px_50px_rgba(0,0,0,0.5)] flex items-center gap-10">
                <div>
                   <p className="text-[10px] text-gray-500 uppercase tracking-[0.4em] font-black mb-2">Current Ticker</p>
                   <div className="text-5xl font-black tracking-tighter text-white">{ticker}</div>
                </div>
                <div className="w-px h-12 bg-white/10" />
                <div className="flex flex-col gap-1">
                   <div className="flex items-center gap-3">
                      <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.8)]" />
                      <span className="text-[10px] font-black uppercase tracking-widest">Live Flow</span>
                   </div>
                   <div className="flex items-center gap-3">
                      <Binary size={14} className="text-mango-accent" />
                      <span className="text-[10px] font-black uppercase tracking-widest text-mango-accent">Encoded</span>
                   </div>
                </div>
             </div>
          </div>
        </div>
      </motion.div>

      {/* ─── TACTICAL TOOLBAR ─────────────────────────────────────────────── */}
      <div className="px-10 -mt-10 relative z-20 shrink-0">
        <div className="bg-[#16181D]/90 backdrop-blur-3xl rounded-[3rem] border border-white/10 shadow-[0_40px_100px_rgba(0,0,0,0.8)] p-4 flex flex-col xl:flex-row items-center gap-6">
           <div className="flex items-center gap-4 bg-[#090A0F] p-2 rounded-2xl border border-white/5">
              <input 
                value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
                className="w-32 bg-white/[0.02] border border-white/5 rounded-xl px-4 py-3 text-sm font-black uppercase tracking-widest text-white focus:border-mango-accent outline-none transition-all placeholder:text-gray-600"
                placeholder="TICKER"
              />
              <div className="w-px h-6 bg-white/10" />
              <div className="flex gap-1 overflow-x-auto hide-scrollbar">
                {TIME_RANGES.map(r => (
                  <button 
                    key={r.key} onClick={() => setTimeRange(r.key)}
                    className={`px-5 py-3 rounded-xl text-[10px] font-black transition-all ${timeRange === r.key ? "bg-white/10 text-white shadow-lg" : "text-gray-500 hover:text-white hover:bg-white/5"}`}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
           </div>

           <div className="flex items-center gap-4">
              <div className="flex bg-[#090A0F] p-2 rounded-2xl border border-white/5">
                {CHART_TYPES.map(t => (
                  <button 
                    key={t.key} onClick={() => setChartType(t.key)}
                    className={`p-3 rounded-xl transition-all ${chartType === t.key ? "bg-mango-accent/10 text-mango-accent border border-mango-accent/30 shadow-[0_0_15px_rgba(255,140,0,0.1)]" : "text-gray-500 hover:text-white"}`}
                  >
                    {t.icon}
                  </button>
                ))}
              </div>
              <div className="w-px h-10 bg-white/10" />
              <div className="flex flex-wrap gap-2">
                 {INDICATORS.filter(i => i.category === "overlay").map(ind => (
                   <button 
                     key={ind.key} onClick={() => {
                       const n = new Set(activeIndicators);
                       if (n.has(ind.key)) n.delete(ind.key); else n.add(ind.key);
                       setActiveIndicators(n);
                     }}
                     className={`px-4 py-2.5 rounded-xl text-[9px] font-black uppercase tracking-widest border transition-all ${activeIndicators.has(ind.key) ? "bg-mango-accent/10 border-mango-accent/50 text-mango-accent shadow-[0_0_15px_rgba(255,140,0,0.2)]" : "bg-[#090A0F] border-white/5 text-gray-500 hover:text-white hover:border-white/20"}`}
                   >
                     {ind.label}
                   </button>
                 ))}
              </div>
           </div>

           <div className="xl:ml-auto flex items-center gap-4">
              <button onClick={() => fetchData(ticker, rangeConfig)} className="p-4 bg-mango-accent text-[#090A0F] rounded-2xl shadow-[0_0_20px_rgba(255,140,0,0.3)] hover:shadow-[0_0_30px_rgba(255,140,0,0.5)] transition-all">
                 <RefreshCw size={20} className={loading ? "animate-spin" : ""} />
              </button>
              <button className="p-4 bg-[#090A0F] border border-white/5 rounded-2xl text-gray-500 hover:text-white hover:border-white/20 transition-all">
                 <Camera size={20} />
              </button>
           </div>
        </div>
      </div>

      {/* ─── MATRIX MATRIX MATRIX ─────────────────────────────────────────── */}
      <div className="flex-1 px-10 mt-10 mb-10 min-h-0 flex flex-col">
         <div className="flex-1 bg-[#16181D]/60 backdrop-blur-3xl rounded-[4rem] border border-white/5 shadow-[0_20px_50px_rgba(0,0,0,0.5)] overflow-hidden flex flex-col relative">
            <LoadingWrapper isLoading={loading} onRetry={() => fetchData(ticker, rangeConfig)} variant="card">
               <div className="flex-1 flex flex-col min-h-0">
                  <div className="flex-1 relative" ref={mainChartContainerRef}>
                     <AnimatePresence>
                        {crosshairData && (
                          <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }} className="absolute top-8 right-8 z-30 pointer-events-none">
                             <div className="bg-[#0B0E14]/90 backdrop-blur-xl border border-white/10 rounded-[2rem] p-6 shadow-[0_0_30px_rgba(0,0,0,0.8)] space-y-4 min-w-[200px]">
                                <p className="text-[10px] font-black text-mango-accent uppercase tracking-[0.4em] mb-4 border-b border-white/5 pb-2">Node Telemetry</p>
                                {[
                                  { label: "OPEN", val: crosshairData.open },
                                  { label: "HIGH", val: crosshairData.high },
                                  { label: "LOW", val: crosshairData.low },
                                  { label: "CLOSE", val: crosshairData.close },
                                ].map(v => (
                                  <div key={v.label} className="flex justify-between items-center">
                                     <span className="text-[9px] font-black text-white/40 uppercase tracking-widest">{v.label}</span>
                                     <span className="text-sm font-mono font-black text-white">${v.val.toFixed(2)}</span>
                                  </div>
                                ))}
                                <div className="pt-2 border-t border-white/10 flex justify-between items-center">
                                   <span className="text-[9px] font-black text-white/40 uppercase tracking-widest">VOLUME</span>
                                   <span className="text-xs font-mono font-black text-mango-accent">{(crosshairData.volume / 1e6).toFixed(2)}M</span>
                                </div>
                             </div>
                          </motion.div>
                        )}
                     </AnimatePresence>
                  </div>

                  {activeIndicators.has("volume") && indicatorData && (
                    <OscillatorPanel title="Volume Matrix" data={ohlcvData.map(d => d.volume)} times={ohlcvData.map(d => d.time)} color="#8B6914" height={100} />
                  )}
                  {activeIndicators.has("rs_line") && indicatorData && (
                    <OscillatorPanel title="Relative Strength Delta" data={indicatorData.rs_line} times={indicatorData.times} color="#3b82f6" height={120} />
                  )}
               </div>
            </LoadingWrapper>

            <div className="p-8 bg-[#090A0F] border-t border-white/5 flex flex-col md:flex-row justify-between items-center gap-8">
               <div className="flex gap-10">
                  <div className="space-y-1">
                     <p className="text-[9px] font-black text-gray-500 uppercase tracking-[0.4em]">Engine Latency</p>
                     <div className="flex items-center gap-2">
                        <div className="w-1.5 h-1.5 rounded-full bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]" />
                        <span className="text-[10px] font-black text-white uppercase tracking-widest">Real-time Pulse active</span>
                     </div>
                  </div>
                  <div className="space-y-1">
                     <p className="text-[9px] font-black text-gray-500 uppercase tracking-[0.4em]">Grid Resolution</p>
                     <span className="text-[10px] font-black text-white uppercase tracking-widest">{rangeConfig.interval} Quantum Samples</span>
                  </div>
               </div>
               <div className="flex items-center gap-6">
                  <Cpu size={28} className="text-mango-accent opacity-40 drop-shadow-[0_0_15px_rgba(255,140,0,0.5)]" />
                  <div className="h-8 w-px bg-white/10" />
                  <span className="text-[10px] font-black text-mango-accent uppercase tracking-[0.3em] drop-shadow-[0_0_10px_rgba(255,140,0,0.3)]">Institutional Grade System</span>
               </div>
            </div>
         </div>
      </div>
    </div>
  );
}
