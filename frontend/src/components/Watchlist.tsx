"use client";

import React, { useState, useEffect, useCallback, useMemo } from "react";
import {
  Eye, Plus, Trash2, TrendingUp, TrendingDown, RefreshCw, LayoutGrid, List,
  Search, Download, ArrowUpDown, ArrowUp, ArrowDown, Bell, X,
  Star, Clock, ChevronUp, ChevronDown as ChevronDownIcon,
  Sparkles, ShieldCheck, Zap, Maximize2, MoreHorizontal, Check,
  Binary, Compass, Shield, Rocket, Activity, Globe, Target
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { apiClient } from "@/lib/apiClient";
import { useToast } from "@/context/ToastContext";
import { StockLogo } from "./StockLogo";
import { LoadingWrapper } from "./LoadingWrapper";
import { motion, AnimatePresence } from "framer-motion";

const DEFAULT_TICKERS = ["NVDA", "GGAL", "MELI"];
const REFRESH_INTERVAL = 30000;

interface EnrichedQuote {
  price: number;
  change_percent: number;
  volume: number;
  name: string;
  sector: string;
  exchange: string;
  source: string;
}

interface SparkPoint {
  date: string;
  close: number;
}

interface WatchItem {
  id: string;
  ticker: string;
  addedAt: string;
  notes: string;
  alertPrice: number | null;
  order: number;
  quote: EnrichedQuote | null;
  sparkline: SparkPoint[];
}

type SortKey = "ticker" | "price" | "change" | "volume" | "sector" | "addedAt";
type SortDir = "asc" | "desc";
type ViewMode = "table" | "grid";

function MiniSparkline({ data, color = "#FF8C00", height = 40, width = 120 }: { data: SparkPoint[]; color?: string; height?: number; width?: number }) {
  if (!data || data.length < 2) return <div className="h-[40px] w-[120px] bg-[#FF8C00]/5 rounded-xl animate-pulse" />;
  const vals = data.map(d => d.close);
  const min = Math.min(...vals);
  const max = Math.max(...vals);
  const range = max - min || 1;
  const padding = 4;
  const chartH = height - padding * 2;
  const chartW = width - padding * 2;
  const stepX = chartW / (vals.length - 1);

  const points = vals.map((v, i) => {
    const x = padding + i * stepX;
    const y = padding + chartH - ((v - min) / range) * chartH;
    return `${x},${y}`;
  }).join(" ");

  const areaPoints = `${padding},${height - padding} ${points} ${width - padding},${height - padding}`;

  return (
    <svg width={width} height={height} className="overflow-visible opacity-90">
      <defs>
        <linearGradient id={`spgrad-${color.replace("#", "")}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={0.4} />
          <stop offset="100%" stopColor={color} stopOpacity={0} />
        </linearGradient>
      </defs>
      <polygon points={areaPoints} fill={`url(#spgrad-${color.replace("#", "")})`} />
      <polyline points={points} fill="none" stroke={color} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={width - padding} cy={padding + chartH - ((vals[vals.length - 1] - min) / range) * chartH} r={3} fill={color} className="animate-pulse" />
    </svg>
  );
}

function formatVolume(n: number) {
  if (n >= 1e9) return `${(n / 1e9).toFixed(1)}B`;
  if (n >= 1e6) return `${(n / 1e6).toFixed(1)}M`;
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}K`;
  return `${n}`;
}

export function Watchlist() {
  const { handleSearch, region } = useView();
  const { showToast } = useToast();
  const { t } = useLanguage();

  const [items, setItems] = useState<WatchItem[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [newTickers, setNewTickers] = useState("");
  const [viewMode, setViewMode] = useState<ViewMode>("grid");
  const [sortKey, setSortKey] = useState<SortKey>("addedAt");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [sectorFilter, setSectorFilter] = useState<string>("all");
  const [searchFilter, setSearchFilter] = useState("");
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [portfolioTickers, setPortfolioTickers] = useState<string[]>([]);

  useEffect(() => {
    try {
      const raw = localStorage.getItem("mango_portfolio");
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) { setPortfolioTickers(parsed.map((p: any) => String(p.ticker ?? "").toUpperCase()).filter(Boolean)); }
      }
    } catch { }
  }, []);

  const persistItems = useCallback((next: WatchItem[]) => {
    setItems(next);
    const minimal = next.map(n => ({ id: n.id, ticker: n.ticker, addedAt: n.addedAt, notes: n.notes, alertPrice: n.alertPrice, order: n.order }));
    localStorage.setItem("mango_watchlist", JSON.stringify(minimal));
  }, []);

  const fetchData = useCallback(async (currentItems: WatchItem[], showLoading = true) => {
    if (currentItems.length === 0) return;
    if (showLoading) setLoading(true);
    const tickersStr = currentItems.map(i => i.ticker).join(",");
    try {
      const [quotesRes, sparkRes] = await Promise.all([
        apiClient.get<Record<string, EnrichedQuote | { error: string }>>(`/market/quotes?tickers=${tickersStr}`),
        apiClient.get<{ data: Record<string, SparkPoint[]> }>(`/market/watchlist-sparklines?tickers=${tickersStr}`).catch(() => ({ data: {} })),
      ]);
      const sparks = (sparkRes?.data || {}) as Record<string, SparkPoint[]>;
      setItems(prev => prev.map(item => {
        const q = quotesRes[item.ticker];
        const isError = q && "error" in q;
        return { ...item, quote: isError ? null : (q as EnrichedQuote) || null, sparkline: sparks[item.ticker] || item.sparkline };
      }));
      setLastUpdated(new Date());
    } catch (err) {
      showToast("error", t('watchlist_vortex_sync_failed'));
    } finally {
      if (showLoading) setLoading(false);
    }
  }, [t, showToast]);

  useEffect(() => {
    const saved = localStorage.getItem("mango_watchlist");
    let initial: WatchItem[] = [];
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) {
          initial = parsed.map((p: any, idx: number) => ({ id: String(p.id || idx), ticker: String(p.ticker), addedAt: String(p.addedAt || new Date().toISOString().split("T")[0]), notes: String(p.notes || ""), alertPrice: p.alertPrice != null ? Number(p.alertPrice) : null, order: p.order != null ? Number(p.order) : idx, quote: null, sparkline: [] })) as WatchItem[];
        }
      } catch { }
    }
    if (initial.length === 0) {
      initial = DEFAULT_TICKERS.map((t, idx) => ({ id: `def-${idx}`, ticker: t, addedAt: new Date().toISOString().split("T")[0], notes: "", alertPrice: null, order: idx, quote: null, sparkline: [] }));
    }
    initial.sort((a, b) => a.order - b.order);
    setItems(initial);
    setIsLoaded(true);
    fetchData(initial);
  }, [fetchData]);

  useEffect(() => {
    if (!isLoaded || items.length === 0) return;
    const id = setInterval(() => { fetchData(items, false); }, REFRESH_INTERVAL);
    return () => clearInterval(id);
  }, [isLoaded, items, fetchData]);

  const addTickers = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const raw = newTickers.toUpperCase().trim();
    if (!raw) return;
    const candidates = raw.split(/[,;\s]+/).map(s => s.trim()).filter(Boolean);
    const existing = new Set(items.map(i => i.ticker));
    const toAdd = candidates.filter(c => !existing.has(c));
    if (toAdd.length === 0) { showToast("warning", t('toast_entity_exists')); setNewTickers(""); return; }
    setLoading(true);
    try {
      const quotes = await apiClient.get<Record<string, EnrichedQuote | { error: string }>>(`/market/quotes?tickers=${toAdd.join(",")}`);
      const sparkRes = await apiClient.get<{ data: Record<string, SparkPoint[]> }>(`/market/watchlist-sparklines?tickers=${toAdd.join(",")}`).catch(() => ({ data: {} }));
      const sparks = (sparkRes?.data || {}) as Record<string, SparkPoint[]>;
      const newItems: WatchItem[] = [];
      for (const t of toAdd) {
        const q = quotes[t];
        if (!q || "error" in q) continue;
        newItems.push({ id: `wl-${Date.now()}-${t}`, ticker: t, addedAt: new Date().toISOString().split("T")[0], notes: "", alertPrice: null, order: items.length + newItems.length, quote: q as EnrichedQuote, sparkline: sparks[t] || [] });
      }
      if (newItems.length > 0) { persistItems([...items, ...newItems]); showToast("success", `${newItems.length} ${t('toast_entities_indexed')}`); }
      setNewTickers("");
    } catch { showToast("error", t('watchlist_aggregation_error')); }
    finally { setLoading(false); }
  };

  const remove = (id: string) => {
    const next = items.filter(i => i.id !== id);
    next.forEach((it, idx) => { it.order = idx; });
    persistItems(next);
    showToast("info", t('toast_ticker_removed'));
  };

  const moveItem = (id: string, direction: -1 | 1) => {
    const idx = items.findIndex(i => i.id === id);
    if (idx < 0) return;
    const newIdx = idx + direction;
    if (newIdx < 0 || newIdx >= items.length) return;
    const next = [...items];
    [next[idx], next[newIdx]] = [next[newIdx], next[idx]];
    next.forEach((it, i) => { it.order = i; });
    persistItems(next);
  };

  const sortedItems = useMemo(() => {
    let filtered = [...items];
    if (sectorFilter !== "all") filtered = filtered.filter(i => i.quote?.sector === sectorFilter);
    if (searchFilter.trim()) {
      const q = searchFilter.toUpperCase();
      filtered = filtered.filter(i => i.ticker.includes(q) || (i.quote?.name?.toUpperCase() || "").includes(q));
    }
    filtered.sort((a, b) => {
      let cmp = 0;
      switch (sortKey) {
        case "ticker": cmp = a.ticker.localeCompare(b.ticker); break;
        case "price": cmp = (a.quote?.price || 0) - (b.quote?.price || 0); break;
        case "change": cmp = (a.quote?.change_percent || 0) - (b.quote?.change_percent || 0); break;
        case "volume": cmp = (a.quote?.volume || 0) - (b.quote?.volume || 0); break;
        case "sector": cmp = (a.quote?.sector || "").localeCompare(b.quote?.sector || ""); break;
        case "addedAt": cmp = a.addedAt.localeCompare(b.addedAt); break;
      }
      return sortDir === "asc" ? cmp : -cmp;
    });
    return filtered;
  }, [items, sortKey, sortDir, sectorFilter, searchFilter]);

  const allSectors = useMemo(() => {
    const set = new Set<string>();
    items.forEach(i => { if (i.quote?.sector) set.add(i.quote.sector); });
    return Array.from(set).sort();
  }, [items]);

  if (!isLoaded) return <div className="p-10"><RefreshCw className="animate-spin mx-auto text-mango-accent" /></div>;

  return (
    <div className="min-h-screen bg-[#090A0F] text-[#E2E8F0] p-6 lg:p-10 space-y-10 selection:bg-mango-accent selection:text-[#090A0F] font-sans">
      
      {/* ─── QUANTUM HERO ─────────────────────────────────────────────────── */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
        className="relative rounded-[3rem] bg-gradient-to-br from-[#090A0F] via-[#0B0E14] to-[#090A0F] p-10 lg:p-16 overflow-hidden border border-white/5 shadow-[0_20px_50px_rgba(0,0,0,0.5)] shrink-0"
      >
        <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-mango-accent/5 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-mango-accent/20 to-transparent" />
        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-center gap-10">
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full bg-mango-accent/10 border border-mango-accent/20 backdrop-blur-md">
                <Sparkles size={16} className="text-mango-accent animate-spin-slow" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">{t('watchlist_sync')}</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-white/[0.03] border border-white/10 flex items-center gap-3">
                <Shield size={14} className="text-blue-400" />
                <span className="text-[10px] font-black text-blue-400 uppercase tracking-widest">SECURE CLUSTER INDEX</span>
              </div>
            </div>
            <h1 className="text-6xl lg:text-9xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('watchlist_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-xl text-gray-400 max-w-3xl font-medium leading-relaxed">{t('watchlist_subtitle')}</p>
          </div>

          <div className="grid grid-cols-2 gap-6 w-full lg:w-auto">
             <div className="bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-[2.5rem] p-8 shadow-[0_20px_50px_rgba(0,0,0,0.5)] hover:border-white/20 transition-all">
                <p className="text-[10px] text-gray-500 uppercase tracking-[0.4em] font-black mb-3">{t('watchlist_all_clusters')}</p>
                <div className="text-5xl font-black tracking-tighter text-white">{items.length}</div>
             </div>
             <div className="bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-[2.5rem] p-8 shadow-[0_20px_50px_rgba(0,0,0,0.5)] hover:border-white/20 transition-all">
                <p className="text-[10px] text-gray-500 uppercase tracking-[0.4em] font-black mb-3">{t('watchlist_last_updated')}</p>
                <div className="text-3xl font-black text-mango-accent uppercase tracking-tighter drop-shadow-[0_0_10px_rgba(255,140,0,0.4)]">
                   {lastUpdated ? lastUpdated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '--:--'}
                </div>
             </div>
          </div>
        </div>
      </motion.div>

      {/* ─── TACTICAL TOOLBAR ─────────────────────────────────────────────── */}
      <div className="flex flex-col lg:flex-row gap-6 items-center justify-between px-2">
          <div className="flex flex-col md:flex-row gap-4 w-full lg:w-auto items-center">
            <form onSubmit={addTickers} className="relative w-full md:w-96">
                <Plus className="absolute left-6 top-1/2 -translate-y-1/2 text-mango-accent" size={20} strokeWidth={3} />
                <input 
                  type="text" value={newTickers} onChange={(e) => setNewTickers(e.target.value)}
                  placeholder={t('watchlist_add_placeholder')}
                  className="w-full bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-[2rem] py-5 pl-16 pr-8 text-xs font-black uppercase tracking-widest text-white focus:outline-none focus:border-mango-accent/50 focus:bg-white/[0.05] transition-all shadow-[0_10px_30px_rgba(0,0,0,0.5)] placeholder:text-gray-600"
                />
            </form>
            <div className="relative w-full md:w-64">
                <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                <input 
                  type="text" value={searchFilter} onChange={(e) => setSearchFilter(e.target.value)}
                  placeholder={t('watchlist_filter_placeholder')}
                  className="w-full bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-[1.8rem] py-4 pl-14 pr-6 text-[10px] font-black uppercase tracking-widest text-white focus:outline-none focus:border-mango-accent/40 transition-all shadow-[0_10px_30px_rgba(0,0,0,0.5)] placeholder:text-gray-600"
                />
            </div>
          </div>

          <div className="flex items-center gap-6">
              <div className="flex bg-[#16181D]/60 backdrop-blur-3xl p-1.5 rounded-2xl border border-white/5 shadow-[0_10px_30px_rgba(0,0,0,0.5)]">
                  <button onClick={() => setViewMode("grid")} className={`p-3.5 rounded-xl transition-all ${viewMode === "grid" ? "bg-white/10 text-white shadow-lg" : "text-gray-500 hover:text-white"}`}>
                    <LayoutGrid size={20} />
                  </button>
                  <button onClick={() => setViewMode("table")} className={`p-3.5 rounded-xl transition-all ${viewMode === "table" ? "bg-white/10 text-white shadow-lg" : "text-gray-500 hover:text-white"}`}>
                    <List size={20} />
                  </button>
              </div>
              <button onClick={() => fetchData(items)} className="p-4 bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-2xl text-gray-500 hover:text-mango-accent hover:border-mango-accent/30 transition-all shadow-[0_10px_30px_rgba(0,0,0,0.5)]">
                  <RefreshCw size={22} className={loading ? "animate-spin" : ""} />
              </button>
          </div>
      </div>

      {/* ─── CLUSTER TAGS ────────────────────────────────────────────────── */}
      <div className="flex items-center gap-3 overflow-x-auto pb-4 hide-scrollbar px-2">
          <button 
            onClick={() => setSectorFilter("all")}
            className={`px-6 py-3 rounded-2xl text-[10px] font-black uppercase tracking-widest transition-all border ${sectorFilter === "all" ? "bg-white/10 text-white border-transparent shadow-[0_5px_15px_rgba(0,0,0,0.3)]" : "bg-white/[0.02] text-gray-500 border-white/5 hover:border-white/20 hover:text-white"}`}
          >
            All Clusters ({items.length})
          </button>
          {allSectors.map(sec => (
            <button 
              key={sec} onClick={() => setSectorFilter(sec)}
              className={`px-6 py-3 rounded-2xl text-[10px] font-black uppercase tracking-widest transition-all border ${sectorFilter === sec ? "bg-mango-accent text-[#090A0F] border-transparent shadow-[0_0_20px_rgba(255,140,0,0.3)]" : "bg-white/[0.02] text-gray-500 border-white/5 hover:border-white/20 hover:text-white"}`}
            >
              {sec}
            </button>
          ))}
      </div>

      {/* ─── MATRIX CONTENT ─────────────────────────────────────────────── */}
      <main className="px-2">
        <LoadingWrapper isLoading={loading && items.length === 0} onRetry={() => fetchData(items)} variant="card">
          {sortedItems.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-48 bg-[#16181D]/60 backdrop-blur-3xl rounded-[4rem] border border-dashed border-white/10 space-y-8 shadow-[0_20px_50px_rgba(0,0,0,0.5)]">
                <div className="w-24 h-24 bg-white/[0.02] rounded-full flex items-center justify-center border border-white/5">
                   <Target size={48} className="text-gray-600 opacity-50" />
                </div>
                <div className="text-center">
                  <h3 className="text-2xl font-black text-white uppercase tracking-[0.4em]">{t('watchlist_empty')}</h3>
                  <p className="text-sm font-bold text-gray-500 mt-3 uppercase tracking-widest max-w-sm mx-auto">{t('watchlist_empty_desc')}</p>
                </div>
            </div>
          ) : viewMode === "grid" ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-10">
              <AnimatePresence mode="popLayout">
                {sortedItems.map((item, i) => {
                  const q = item.quote;
                  const isUp = (q?.change_percent || 0) >= 0;
                  return (
                    <motion.div
                      layout initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.9 }} transition={{ duration: 0.4, delay: i * 0.05 }}
                      key={item.id} onClick={() => handleSearch(item.ticker)}
                      className="group relative bg-[#16181D]/60 backdrop-blur-3xl rounded-[3.5rem] border border-white/5 p-10 hover:border-mango-accent/40 hover:shadow-[0_20px_80px_rgba(255,140,0,0.1)] transition-all duration-500"
                    >
                      <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-mango-accent/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                      <div className="flex justify-between items-start mb-10">
                        <div className="flex items-center gap-6">
                          <div className="w-16 h-16 bg-[#090A0F] rounded-2xl p-2 shadow-[inset_0_0_15px_rgba(255,255,255,0.02)] group-hover:scale-110 group-hover:rotate-6 transition-transform duration-500 border border-white/5">
                             <StockLogo symbol={item.ticker} size="medium" />
                          </div>
                          <div>
                            <div className="flex items-center gap-3">
                              <h3 className="text-3xl font-black text-white tracking-tighter group-hover:text-mango-accent transition-colors drop-shadow-[0_0_8px_rgba(255,255,255,0.2)]">{item.ticker}</h3>
                              {portfolioTickers.includes(item.ticker) && (
                                <span className="px-2 py-0.5 bg-blue-500/10 border border-blue-500/20 text-blue-400 text-[8px] font-black rounded uppercase tracking-widest">HELD</span>
                              )}
                            </div>
                            <p className="text-[10px] font-black text-gray-500 uppercase tracking-widest truncate max-w-[150px]">{q?.name || "Initializing Cluster..."}</p>
                          </div>
                        </div>
                        <button onClick={(e) => { e.stopPropagation(); remove(item.id); }} className="p-4 bg-white/[0.02] rounded-2xl text-gray-500 hover:text-red-500 hover:bg-red-500/10 transition-all opacity-0 group-hover:opacity-100 border border-white/5">
                          <Trash2 size={18} />
                        </button>
                      </div>

                      <div className="bg-[#090A0F] p-8 rounded-[2.5rem] border border-white/5 mb-10 shadow-[inset_0_0_20px_rgba(0,0,0,0.5)]">
                        <div className="flex justify-between items-end">
                          <div>
                            <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.3em] mb-2">Matrix Price</p>
                            <p className="text-5xl font-black text-white tracking-tighter drop-shadow-[0_0_10px_rgba(255,255,255,0.1)]">${q?.price?.toFixed(2) ?? '0.00'}</p>
                          </div>
                          <div className={`flex items-center gap-2 px-4 py-2 rounded-2xl border ${isUp ? 'bg-green-500/10 text-green-400 border-green-500/20 shadow-[0_0_15px_rgba(34,197,94,0.1)]' : 'bg-red-500/10 text-red-400 border-red-500/20 shadow-[0_0_15px_rgba(239,68,68,0.1)]'}`}>
                             {isUp ? <TrendingUp size={16} strokeWidth={3} /> : <TrendingDown size={16} strokeWidth={3} />}
                             <span className="text-sm font-black">{isUp ? '+' : ''}{q?.change_percent?.toFixed(2) ?? '0.00'}%</span>
                          </div>
                        </div>
                      </div>

                      <div className="mb-10 px-4">
                        <MiniSparkline data={item.sparkline} color={isUp ? "#10b981" : "#ef4444"} height={70} width={280} />
                      </div>

                      <div className="flex justify-between items-center pt-8 border-t border-white/5">
                        <div className="flex items-center gap-6">
                           <div className="flex items-center gap-2.5">
                             <Compass size={14} className="text-gray-500" />
                             <span className="text-[10px] font-black text-white uppercase tracking-widest">{q?.exchange || 'OTC'}</span>
                           </div>
                           <div className="h-4 w-px bg-white/10" />
                           <span className="text-[10px] font-black text-gray-500 uppercase tracking-widest">{formatVolume(q?.volume || 0)}</span>
                        </div>
                        <div className="flex items-center gap-2 text-mango-accent">
                          <Zap size={14} strokeWidth={3} className="drop-shadow-[0_0_5px_rgba(255,140,0,0.5)]" />
                          <span className="text-[10px] font-black uppercase tracking-widest animate-pulse drop-shadow-[0_0_8px_rgba(255,140,0,0.4)]">Sync Active</span>
                        </div>
                      </div>

                      <div className="absolute top-6 right-6 flex flex-col gap-2 opacity-0 group-hover:opacity-100 transition-all">
                         <button onClick={(e) => { e.stopPropagation(); moveItem(item.id, -1); }} className="p-2 bg-white/[0.02] rounded-xl border border-white/5 text-gray-500 hover:text-white hover:bg-white/10"><ChevronUp size={14} /></button>
                         <button onClick={(e) => { e.stopPropagation(); moveItem(item.id, 1); }} className="p-2 bg-white/[0.02] rounded-xl border border-white/5 text-gray-500 hover:text-white hover:bg-white/10"><ChevronDownIcon size={14} /></button>
                      </div>
                    </motion.div>
                  );
                })}
              </AnimatePresence>
            </div>
          ) : (
            <div className="bg-[#16181D]/60 backdrop-blur-3xl rounded-[4rem] border border-white/5 overflow-hidden shadow-[0_20px_50px_rgba(0,0,0,0.5)]">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="text-[11px] font-black text-gray-500 uppercase tracking-[0.4em] border-b border-white/5 bg-[#090A0F]/50">
                    <th className="px-12 py-10">Entity Node</th>
                    <th className="px-10 py-10 text-center">Trend Velocity</th>
                    <th className="px-10 py-10 text-right">Nexus Price</th>
                    <th className="px-10 py-10 text-right">Delta Spectrum</th>
                    <th className="px-10 py-10 text-right">Market Mass</th>
                    <th className="px-10 py-10">Sector Grid</th>
                    <th className="px-12 py-10"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {sortedItems.map((item) => {
                    const isUp = (item.quote?.change_percent || 0) >= 0;
                    return (
                      <tr key={item.id} onClick={() => handleSearch(item.ticker)} className="group hover:bg-white/[0.02] transition-all cursor-pointer">
                        <td className="px-12 py-8">
                          <div className="flex items-center gap-6">
                            <div className="w-14 h-14 bg-[#090A0F] rounded-2xl p-2 border border-white/5 shadow-[inset_0_0_10px_rgba(255,255,255,0.02)] group-hover:scale-110 group-hover:rotate-3 transition-transform">
                              <StockLogo symbol={item.ticker} size="medium" />
                            </div>
                            <div>
                              <div className="flex items-center gap-3">
                                <span className="text-2xl font-black text-white tracking-tighter group-hover:text-mango-accent transition-colors drop-shadow-[0_0_5px_rgba(255,255,255,0.1)]">{item.ticker}</span>
                                {portfolioTickers.includes(item.ticker) && <span className="text-[9px] px-2 py-0.5 bg-blue-500/10 border border-blue-500/20 text-blue-400 rounded-lg font-black tracking-widest">HELD</span>}
                              </div>
                              <p className="text-[11px] font-black text-gray-500 uppercase tracking-widest">{item.quote?.name || 'Initializing...'}</p>
                            </div>
                          </div>
                        </td>
                        <td className="px-10 py-8">
                          <div className="flex justify-center opacity-60 group-hover:opacity-100 transition-opacity">
                            <MiniSparkline data={item.sparkline} color={isUp ? "#10b981" : "#ef4444"} height={40} width={120} />
                          </div>
                        </td>
                        <td className="px-10 py-8 text-right font-black text-xl tracking-tighter text-white">${item.quote?.price?.toFixed(2) ?? '0.00'}</td>
                        <td className="px-10 py-8 text-right">
                           <span className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-2xl text-sm font-black border ${isUp ? "bg-green-500/10 text-green-400 border-green-500/20" : "bg-red-500/10 text-red-400 border-red-500/20"}`}>
                             {isUp ? "+" : ""}{item.quote?.change_percent?.toFixed(2) ?? '0.00'}%
                           </span>
                        </td>
                        <td className="px-10 py-8 text-right font-black text-xs text-gray-400 tracking-widest">{formatVolume(item.quote?.volume || 0)}</td>
                        <td className="px-10 py-8">
                           <span className="text-[10px] font-black text-white uppercase tracking-widest bg-white/[0.03] px-5 py-2 rounded-2xl border border-white/5">{item.quote?.sector || 'OTHER'}</span>
                        </td>
                        <td className="px-12 py-8 text-right">
                           <button onClick={(e) => { e.stopPropagation(); remove(item.id); }} className="p-4 text-gray-500 hover:text-red-500 hover:bg-red-500/10 rounded-2xl transition-all opacity-0 group-hover:opacity-100 border border-transparent hover:border-red-500/20"><Trash2 size={20} /></button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </LoadingWrapper>
      </main>

      {/* ─── TERMINAL FOOTER ─────────────────────────────────────────────── */}
      <footer className="p-12 bg-[#090A0F] rounded-[4rem] flex flex-col lg:flex-row justify-between items-center gap-10 border border-white/5 shadow-[0_20px_50px_rgba(0,0,0,0.5)]">
          <div className="flex items-center gap-10">
              <div className="p-5 bg-mango-accent/10 rounded-[2rem] border border-mango-accent/20 shadow-[inset_0_0_20px_rgba(255,140,0,0.2)]">
                <Rocket size={40} className="text-mango-accent drop-shadow-[0_0_15px_rgba(255,140,0,0.5)]" />
              </div>
              <div className="space-y-2">
                  <div className="flex items-center gap-3 text-mango-accent">
                    <Activity size={18} strokeWidth={3} className="drop-shadow-[0_0_5px_rgba(255,140,0,0.5)]" />
                    <p className="text-lg font-black uppercase tracking-[0.3em] drop-shadow-[0_0_10px_rgba(255,140,0,0.3)]">Surveillance Matrix</p>
                  </div>
                  <p className="text-sm font-bold text-gray-500 uppercase tracking-[0.2em]">Monitoring cluster of {items.length} nodes via Nexus Alpha Stream</p>
              </div>
          </div>

          <div className="flex gap-6 w-full lg:w-auto">
              <button className="flex-1 lg:flex-none flex items-center justify-center gap-4 px-10 py-6 bg-white/[0.02] hover:bg-white/[0.05] rounded-[2rem] transition-all border border-white/5 text-xs font-black uppercase tracking-[0.3em] text-gray-400 hover:text-white">
                <Download size={20} />
                {t('watchlist_export')}
              </button>
              <button className="flex-1 lg:flex-none flex items-center justify-center gap-4 px-10 py-6 bg-mango-accent text-[#090A0F] rounded-[2rem] hover:scale-105 transition-all shadow-[0_0_40px_rgba(255,140,0,0.4)] text-xs font-black uppercase tracking-[0.3em]">
                <Bell size={20} strokeWidth={3} />
                {t('alerts')}
              </button>
          </div>
      </footer>
    </div>
  );
}
