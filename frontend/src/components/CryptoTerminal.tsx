"use client";

import React, { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import {
  createChart,
  LineStyle,
  CrosshairMode,
} from "lightweight-charts";
import type { IChartApi, CandlestickData, HistogramData, LineData, Time } from "lightweight-charts";
import {
  TrendingUp, TrendingDown, Bitcoin, Activity, Globe, Newspaper, Compass, Target, Zap, 
  BarChart3, RefreshCw, Wifi, WifiOff, ArrowUpRight, ArrowDownRight, Maximize2, 
  Cpu, Layers, ShieldCheck, Clock, Share2, Download
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

/** Resolve a CSS variable to its computed value for canvas-based rendering */
function getCSSVar(name: string, fallback: string): string {
  if (typeof document === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

const CRYPTO_LIST = [
  { ticker: "btcusd", name: "Bitcoin", symbol: "BTC", color: "#F7931A" },
  { ticker: "ethusd", name: "Ethereum", symbol: "ETH", color: "#627EEA" },
  { ticker: "solusd", name: "Solana", symbol: "SOL", color: "#14F195" },
  { ticker: "adausd", name: "Cardano", symbol: "ADA", color: "#0033AD" },
  { ticker: "dotusd", name: "Polkadot", symbol: "DOT", color: "#E6007A" },
  { ticker: "linkusd", name: "Chainlink", symbol: "LINK", color: "#2A5ADA" },
  { ticker: "xrpusd", name: "XRP", symbol: "XRP", color: "#23292F" },
  { ticker: "dogeusd", name: "Dogecoin", symbol: "DOGE", color: "#C2A633" },
];

interface CryptoScreenItem {
  ticker: string;
  name: string;
  price: number;
  change: number;
  change_percent: number;
  volume: number;
  high_24h: number;
  low_24h: number;
}

interface OHLCVItem {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  sma20?: number;
}

interface OHLCVStats {
  current: number;
  open: number;
  high: number;
  low: number;
  volume: number;
  change_percent: number;
  rsi: number;
}

interface NewsItem {
  title: string;
  url: string;
  publishedDate: string;
  source: string;
  sentiment: { sentimentScore: number };
}

export function CryptoTerminal() {
  const { t } = useLanguage();
  const { showToast } = useToast();
  const [selected, setSelected] = useState<string>("btcusd");
  const [screenData, setScreenData] = useState<Record<string, CryptoScreenItem>>({});
  const [ohlcv, setOhlcv] = useState<OHLCVItem[]>([]);
  const [stats, setStats] = useState<OHLCVStats | null>(null);
  const [news, setNews] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);
  const [livePrice, setLivePrice] = useState<number | null>(null);
  const [period, setPeriod] = useState("1y");
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const fetchScreenData = useCallback(async () => {
    try {
      const res = await axios.get(`${API_URL}/crypto/bulk-screen`);
      if (res.data.status === "success") {
        const map: Record<string, CryptoScreenItem> = {};
        res.data.data.forEach((item: CryptoScreenItem) => { map[item.ticker] = item; });
        setScreenData(map);
      }
    } catch (err) { console.error(err); }
  }, []);

  const fetchOHLCV = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_URL}/crypto/ohlcv/${selected}?period=${period}`);
      if (res.data.status === "success") {
        setOhlcv(res.data.ohlcv);
        setStats(res.data.stats);
      }
    } catch (err) { console.error(err); } finally { setLoading(false); }
  }, [selected, period]);

  const fetchNews = useCallback(async () => {
    try {
      const ticker = selected.replace("usd", "");
      const res = await axios.get(`${API_URL}/tiingo/news?tickers=${ticker}&limit=10`);
      setNews(res.data);
    } catch (err) { console.error(err); }
  }, [selected]);

  useEffect(() => {
    fetchScreenData();
    const interval = setInterval(fetchScreenData, 30000);
    return () => clearInterval(interval);
  }, [fetchScreenData]);

  useEffect(() => {
    fetchOHLCV();
    fetchNews();
  }, [selected, period, fetchOHLCV, fetchNews]);

  useEffect(() => {
    if (!chartContainerRef.current || ohlcv.length === 0) return;
    if (chartRef.current) chartRef.current.remove();

    const chart = createChart(chartContainerRef.current, {
      layout: { background: { color: "#FFF3E0" }, textColor: "#8B6914", fontFamily: "JetBrains Mono" },
      grid: { vertLines: { color: "rgba(255,140,0,0.04)" }, horzLines: { color: "rgba(255,140,0,0.04)" } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: "rgba(255,140,0,0.06)" },
      timeScale: { borderColor: "rgba(255,140,0,0.06)" },
      autoSize: true,
    });
    chartRef.current = chart;

    const successColor = getCSSVar("--mango-success", "#4CAF50");
    const errorColor = getCSSVar("--mango-error", "#E53935");

    const candleSeries = chart.addCandlestickSeries({ upColor: successColor, downColor: errorColor, borderUpColor: successColor, borderDownColor: errorColor, wickUpColor: successColor, wickDownColor: errorColor });
    const volumeSeries = chart.addHistogramSeries({ color: successColor, priceFormat: { type: "volume" }, priceScaleId: "" });
    volumeSeries.priceScale().applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });

    candleSeries.setData(ohlcv.map(d => ({ time: d.time as Time, open: d.open, high: d.high, low: d.low, close: d.close })));
    volumeSeries.setData(ohlcv.map(d => ({ time: d.time as Time, value: d.volume, color: d.close >= d.open ? successColor + "33" : errorColor + "33" })));
    
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [ohlcv]);

  const activeCrypto = CRYPTO_LIST.find(c => c.ticker === selected);
  const screenItem = screenData[selected];
  const displayPrice = livePrice ?? screenItem?.price ?? stats?.current ?? 0;
  const displayChange = screenItem?.change_percent ?? stats?.change_percent ?? 0;

  return (
    <div className="min-h-screen bg-[#FFFAF5] text-[#2D1B06] p-4 lg:p-10 space-y-10 selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* --- Quantum Crypto Header --- */}
      <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="relative rounded-[3rem] bg-[#FFF3E0] p-8 lg:p-12 overflow-hidden border border-[#FF8C00]/10 shadow-2xl">
        <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-mango-accent/5 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        
        <div className="relative z-10 flex flex-col xl:flex-row justify-between items-start xl:items-center gap-12">
          <div className="flex items-center gap-8">
            <div className="w-20 h-20 rounded-[2.5rem] flex items-center justify-center shadow-2xl border" style={{ backgroundColor: `${activeCrypto?.color}15`, borderColor: `${activeCrypto?.color}30`, color: activeCrypto?.color }}>
              <Bitcoin size={48} />
            </div>
            <div className="space-y-3">
              <div className="flex items-center gap-4">
                <h1 className="text-4xl lg:text-6xl font-black tracking-tighter uppercase">{activeCrypto?.name} <span className="text-[#8B6914]">Terminal</span></h1>
                <div className="px-4 py-1.5 rounded-full bg-mango-accent/10 border border-mango-accent/20 flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-mango-accent animate-pulse shadow-[0_0_8px_rgba(255,140,0,0.6)]" />
                  <span className="text-[10px] font-black uppercase tracking-[0.2em] text-mango-accent">Live Sync</span>
                </div>
              </div>
              <div className="flex items-center gap-6">
                <div className="flex items-center gap-2 text-[10px] font-black text-[#8B6914] uppercase tracking-widest"><Globe size={14} /> Global Exchange Mesh</div>
                <div className="flex items-center gap-2 text-[10px] font-black text-[#8B6914] uppercase tracking-widest"><ShieldCheck size={14} className="text-blue-400" /> Verified Feed</div>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-8 bg-[#FF8C00]/8 p-8 rounded-[2.5rem] border border-[#FF8C00]/10 shadow-inner">
            <div className="text-right">
              <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest mb-1">Live Price (USD)</p>
              <p className={`text-4xl font-mono font-black tabular-nums tracking-tighter ${displayChange >= 0 ? "text-mango-success" : "text-mango-error"}`}>
                ${displayPrice.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </p>
            </div>
            <div className="h-12 w-px bg-[#FF8C00]/8" />
            <div className="text-right">
              <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest mb-1">24H Velocity</p>
              <div className="flex items-center gap-2 justify-end">
                {displayChange >= 0 ? <ArrowUpRight size={20} className="text-mango-success" /> : <ArrowDownRight size={20} className="text-mango-error" />}
                <p className={`text-2xl font-mono font-black ${displayChange >= 0 ? "text-mango-success" : "text-mango-error"}`}>
                  {displayChange > 0 ? "+" : ""}{displayChange.toFixed(2)}%
                </p>
              </div>
            </div>
          </div>
        </div>
      </motion.div>

      {/* --- Main Grid --- */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        
        {/* Left: Tickers Cluster */}
        <div className="lg:col-span-1 space-y-8">
          <div className="bg-[#FFF3E0] rounded-[2.5rem] border border-[#FF8C00]/10 overflow-hidden shadow-2xl flex flex-col h-[700px]">
            <div className="p-8 border-b border-[#FF8C00]/10 bg-[#FF8C00]/5 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Compass size={18} className="text-mango-accent" />
                <span className="text-[10px] font-black uppercase tracking-[0.3em]">Market Matrix</span>
              </div>
              <button onClick={fetchScreenData} className="p-2.5 bg-[#FF8C00]/5 rounded-xl hover:text-mango-accent transition-all"><RefreshCw size={14} /></button>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-2 custom-scrollbar">
              {CRYPTO_LIST.map((c) => {
                const item = screenData[c.ticker];
                const isActive = selected === c.ticker;
                return (
                  <button key={c.ticker} onClick={() => setSelected(c.ticker)} className={`w-full flex items-center gap-4 p-5 rounded-2xl transition-all border ${isActive ? "bg-[#FF8C00]/5 border-[#FF8C00]/15 shadow-xl scale-[1.02]" : "border-transparent hover:bg-[#FF8C00]/5 text-[#8B6914]"}`}>
                    <div className="w-12 h-12 rounded-2xl flex items-center justify-center font-black text-sm shadow-inner" style={{ backgroundColor: `${c.color}15`, color: c.color }}>{c.symbol}</div>
                    <div className="flex-1 text-left">
                      <p className={`text-sm font-black uppercase tracking-tight ${isActive ? "text-[#2D1B06]" : ""}`}>{c.name}</p>
                      <p className="text-[9px] font-bold uppercase tracking-widest mt-1 opacity-40">Tier 1 Asset</p>
                    </div>
                    <div className="text-right">
                      <p className={`text-sm font-mono font-black ${isActive ? "text-[#2D1B06]" : ""}`}>${item?.price.toLocaleString() || '---'}</p>
                      <p className={`text-[10px] font-mono font-black ${(item?.change_percent || 0) >= 0 ? "text-mango-success" : "text-mango-error"}`}>{(item?.change_percent || 0) > 0 ? '+' : ''}{(item?.change_percent ?? 0).toFixed(2)}%</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
          
          <div className="bg-[#FFF3E0] rounded-[2.5rem] border border-[#FF8C00]/10 p-10 flex flex-col items-center shadow-2xl relative overflow-hidden">
             <div className="absolute top-0 right-0 w-32 h-32 bg-orange-500/5 blur-3xl rounded-full" />
             <div className="w-full flex items-center gap-4 mb-8">
               <div className="p-3 bg-orange-500/10 rounded-2xl border border-orange-500/20"><Activity size={20} className="text-orange-500" /></div>
               <span className="text-[10px] font-black uppercase tracking-[0.3em]">Quantum RSI</span>
             </div>
             <div className="relative w-full aspect-square flex items-center justify-center">
                <div className="absolute inset-0 rounded-full border-[10px] border-[#FF8C00]/10" />
                <div className="absolute inset-0 rounded-full border-[10px] border-transparent border-t-mango-accent animate-[spin_3s_linear_infinite]" style={{ clipPath: `polygon(50% 50%, -50% -50%, ${stats?.rsi || 50}% -50%)` }} />
                <div className="text-center">
                  <p className="text-5xl font-black text-[#2D1B06] tracking-tighter">{stats?.rsi?.toFixed(1) || '---'}</p>
                  <p className={`text-[10px] font-black uppercase tracking-widest mt-2 ${ (stats?.rsi || 50) > 70 ? 'text-mango-error' : (stats?.rsi || 50) < 30 ? 'text-mango-success' : 'text-mango-accent'}`}>
                    {(stats?.rsi || 50) > 70 ? 'Overbought' : (stats?.rsi || 50) < 30 ? 'Oversold' : 'Neutral'}
                  </p>
                </div>
             </div>
          </div>
        </div>

        {/* Center: Intelligence Terminal */}
        <div className="lg:col-span-2 space-y-8">
          <div className="bg-[#FFF3E0] rounded-[3rem] border border-[#FF8C00]/10 p-8 shadow-2xl flex flex-col h-[650px] relative">
            <div className="flex items-center justify-between mb-8">
              <div className="flex items-center gap-4">
                <div className="p-3 bg-blue-500/10 rounded-2xl border border-blue-500/20"><BarChart3 size={20} className="text-blue-400" /></div>
                <h2 className="text-xl font-black uppercase tracking-widest">Tactical Visualizer</h2>
              </div>
              <div className="flex bg-[#FF8C00]/8 p-1.5 rounded-2xl border border-[#FF8C00]/10">
                {["1m", "3m", "6m", "1y"].map(p => (
                  <button key={p} onClick={() => setPeriod(p)} className={`px-5 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${period === p ? "bg-[#FF8C00]/8 text-[#2D1B06]" : "text-[#8B6914] hover:text-[#2D1B06]"}`}>{p}</button>
                ))}
              </div>
            </div>
            <div className="flex-1 w-full" ref={chartContainerRef} />
            {loading && <div className="absolute inset-0 bg-black/60 backdrop-blur-sm flex flex-col items-center justify-center gap-6 z-20">
              <div className="w-12 h-12 border-4 border-mango-accent border-t-transparent rounded-full animate-spin" />
              <p className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent animate-pulse">Reconstructing OHLCV Grid...</p>
            </div>}
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
             {[
               { label: 'Market Cap', value: '$' + (screenItem?.price ? (screenItem.price * 19000000 / 1e9).toFixed(1) + 'B' : '---'), icon: <Globe size={16} /> },
               { label: '24H Volume', value: stats ? (stats.volume / 1e6).toFixed(1) + 'M' : '---', icon: <Activity size={16} /> },
               { label: '24H High', value: '$' + (stats?.high.toLocaleString() || '---'), icon: <TrendingUp size={16} /> },
               { label: '24H Low', value: '$' + (stats?.low.toLocaleString() || '---'), icon: <TrendingDown size={16} /> },
             ].map((s, i) => (
               <div key={i} className="bg-[#FFF3E0] p-6 rounded-[2rem] border border-[#FF8C00]/10 shadow-xl">
                  <div className="flex items-center gap-3 text-[#8B6914] mb-2">
                    {s.icon}
                    <span className="text-[9px] font-black uppercase tracking-widest">{s.label}</span>
                  </div>
                  <p className="text-xl font-mono font-black text-[#2D1B06]">{s.value}</p>
               </div>
             ))}
          </div>
        </div>

        {/* Right: Neural News Feed */}
        <div className="lg:col-span-1 space-y-8">
          <div className="bg-[#FFF3E0] rounded-[3rem] border border-[#FF8C00]/10 flex flex-col h-[850px] shadow-2xl overflow-hidden">
            <div className="p-8 border-b border-[#FF8C00]/10 bg-[#FF8C00]/8 flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="p-3 bg-mango-accent/10 rounded-2xl border border-mango-accent/20"><Newspaper size={20} className="text-mango-accent" /></div>
                <h2 className="text-sm font-black uppercase tracking-[0.2em]">Pulse Feed</h2>
              </div>
              <Share2 size={16} className="text-[#6B5210] cursor-pointer hover:text-[#2D1B06] transition-colors" />
            </div>
            <div className="flex-1 overflow-y-auto p-6 space-y-6 custom-scrollbar">
              {news.map((n, i) => (
                <motion.a initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.1 }} href={n.url} target="_blank" key={i} className="block group p-5 rounded-3xl bg-[#FF8C00]/3 border border-[#FF8C00]/10 hover:border-mango-accent/30 transition-all">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-[9px] font-black text-mango-accent uppercase tracking-widest">{n.source}</span>
                    <span className="text-[9px] font-bold text-[#6B5210] uppercase tracking-widest">{new Date(n.publishedDate).toLocaleDateString()}</span>
                  </div>
                  <h3 className="text-sm font-bold text-gray-200 leading-snug group-hover:text-[#2D1B06] transition-colors line-clamp-2">{n.title}</h3>
                  <div className="mt-4 flex items-center justify-between">
                     <div className="flex gap-1">
                        {[1,2,3].map(j => <div key={j} className={`w-3 h-1 rounded-full ${n.sentiment?.sentimentScore > 0.3 ? 'bg-mango-success' : n.sentiment?.sentimentScore < -0.3 ? 'bg-mango-error' : 'bg-gray-800'}`} />)}
                     </div>
                     <span className={`text-[8px] font-black uppercase px-2 py-0.5 rounded-lg border ${n.sentiment?.sentimentScore > 0.3 ? 'bg-mango-success/10 text-mango-success border-mango-success/20' : n.sentiment?.sentimentScore < -0.3 ? 'bg-mango-error/10 text-mango-error border-mango-error/20' : 'bg-[#FF8C00]/5 text-[#8B6914] border-[#FF8C00]/15'}`}>
                        {n.sentiment?.sentimentScore > 0.3 ? 'Bullish' : n.sentiment?.sentimentScore < -0.3 ? 'Bearish' : 'Neutral'}
                     </span>
                  </div>
                </motion.a>
              ))}
            </div>
            <div className="p-8 border-t border-[#FF8C00]/10 bg-[#FF8C00]/8">
               <button onClick={() => showToast("info", t('toast_feature_dev'))} className="w-full py-4 bg-[#FF8C00]/5 hover:bg-[#FF8C00]/8 border border-[#FF8C00]/15 rounded-2xl text-[10px] font-black uppercase tracking-widest transition-all flex items-center justify-center gap-3">
                  <Download size={14} /> Full Insight Report
               </button>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
