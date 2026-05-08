"use client";

import React, { useState, useEffect, useMemo, useCallback } from "react";
import {
  Lightbulb, Search, X, Zap, Plus, Eye, Layers, Cpu, Shield,
  Rocket, Sun, Dna, Car, Landmark, Microscope, Flame,
  ChevronRight, Loader2, LayoutGrid, List, Sparkles, Binary,
  ShieldCheck, RefreshCcw, TrendingUp, TrendingDown, Maximize2,
  Globe, Radio, Copy, Check
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { StockLogo } from "./StockLogo";
import { useToast } from "@/context/ToastContext";
import { apiClient, ApiError } from "@/lib/apiClient";
import { motion, AnimatePresence } from "framer-motion";

// ─── DATA ───────────────────────────────────────────────────────────
interface ThemeDef {
  id: string;
  name: string;
  description: string;
  icon: React.ElementType;
  color: string;
  bgGradient: string;
  tickers: string[];
  category: string;
  tags: string[];
}

const THEMES: ThemeDef[] = [
  {
    id: "ai-revolution",
    name: "AI Revolution",
    description: "Companies building the intelligence layer of the future. From GPU infrastructure to enterprise AI platforms.",
    icon: Cpu,
    color: "#FF8C00",
    bgGradient: "from-[#FF8C00]/10 to-transparent",
    tickers: ["NVDA", "PLTR", "MSFT", "AMD", "AVGO", "CRM", "INTC", "IBM"],
    category: "Technology",
    tags: ["growth", "infrastructure"],
  },
  {
    id: "nuclear-energy",
    name: "Nuclear Renaissance",
    description: "The clean baseload energy source powering AI datacenters and decarbonizing grids worldwide.",
    icon: Zap,
    color: "#f59e0b",
    bgGradient: "from-amber-500/10 to-transparent",
    tickers: ["VST", "CEG", "CCJ", "OKLO", "NNE", "BWXT", "SMR"],
    category: "Energy",
    tags: ["clean-energy", "infrastructure"],
  },
  {
    id: "bitcoin-proxies",
    name: "Bitcoin Proxies",
    description: "Public vehicles for BTC exposure: miners, treasury holders, and crypto infrastructure plays.",
    icon: Flame,
    color: "#f97316",
    bgGradient: "from-orange-500/10 to-transparent",
    tickers: ["MSTR", "COIN", "MARA", "RIOT", "CLSK", "HOOD", "BITF"],
    category: "Crypto",
    tags: ["volatile", "crypto"],
  },
  {
    id: "cybersecurity",
    name: "Cyber Fortress",
    description: "Zero-trust security leaders protecting enterprise and government digital infrastructure.",
    icon: Shield,
    color: "#ec4899",
    bgGradient: "from-pink-500/10 to-transparent",
    tickers: ["CRWD", "PANW", "FTNT", "ZS", "S", "OKTA", "CYBR", "NET"],
    category: "Technology",
    tags: ["enterprise", "defensive"],
  },
  {
    id: "quantum-computing",
    name: "Quantum Leap",
    description: "Early-stage quantum hardware and software pioneers commercializing beyond-classical computation.",
    icon: Microscope,
    color: "#a78bfa",
    bgGradient: "from-violet-500/10 to-transparent",
    tickers: ["IBM", "GOOGL", "IONQ", "QBTS", "RGTI", "QUBT"],
    category: "Technology",
    tags: ["frontier", "speculative"],
  },
  {
    id: "space-economy",
    name: "Space Economy",
    description: "Satellite constellations, launch providers, and orbital infrastructure enabling the space age.",
    icon: Rocket,
    color: "#6366f1",
    bgGradient: "from-indigo-500/10 to-transparent",
    tickers: ["RKLB", "ASTS", "SPCE", "LUNR", "MYNA", "SIDU"],
    category: "Technology",
    tags: ["frontier", "speculative"],
  },
  {
    id: "biotech-breakthrough",
    name: "Biotech Frontier",
    description: "Gene therapy, GLP-1 platforms, and next-gen immunology reshaping human health.",
    icon: Dna,
    color: "#f43f5e",
    bgGradient: "from-rose-500/10 to-transparent",
    tickers: ["VRTX", "REGN", "BIIB", "GILD", "AMGN", "MRNA", "LLY", "NVO"],
    category: "Healthcare",
    tags: ["defensive", "growth"],
  },
];

const CATEGORIES = ["All", "Technology", "Energy", "Crypto", "Healthcare", "Consumer", "Income"];

interface StockQuote {
  ticker: string;
  price: number;
  change_percent: number;
  volume: number;
  name: string;
  sector: string;
  source: string;
}

interface SparkPoint {
  date: string;
  close: number;
}

interface ThemeStockData {
  ticker: string;
  quote: StockQuote | null;
  sparkline: SparkPoint[];
}

function MiniSparkline({ data, color = "var(--mango-success)", height = 36, width = 100 }: { data: SparkPoint[]; color?: string; height?: number; width?: number }) {
  if (!data || data.length < 2) return <div className="h-[36px] w-[100px] bg-[#FF8C00]/5 rounded-xl animate-pulse" />;
  const vals = data.map(d => d.close);
  const min = Math.min(...vals);
  const max = Math.max(...vals);
  const range = max - min || 1;
  const pad = 3;
  const ch = height - pad * 2;
  const cw = width - pad * 2;
  const step = cw / (vals.length - 1);

  const pts = vals.map((v, i) => `${pad + i * step},${pad + ch - ((v - min) / range) * ch}`).join(" ");
  const area = `${pad},${height - pad} ${pts} ${width - pad},${height - pad}`;

  return (
    <svg width={width} height={height} className="overflow-visible opacity-60">
      <defs>
        <linearGradient id={`spg-${color.replace("#", "")}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={0.2} />
          <stop offset="100%" stopColor={color} stopOpacity={0} />
        </linearGradient>
      </defs>
      <polygon points={area} fill={`url(#spg-${color.replace("#", "")})`} />
      <polyline points={pts} fill="none" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Trending() {
  const { handleSearch } = useView();
  const { showToast } = useToast();
  const { t } = useLanguage();

  const [activeCategory, setActiveCategory] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedTheme, setSelectedTheme] = useState<ThemeDef | null>(null);
  const [themeData, setThemeData] = useState<Record<string, ThemeStockData>>({});
  const [loadingTheme, setLoadingTheme] = useState(false);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [copying, setCopying] = useState(false);

  const filteredThemes = useMemo(() => {
    let result = THEMES;
    if (activeCategory !== "All") result = result.filter(t => t.category === activeCategory);
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      result = result.filter(t => t.name.toLowerCase().includes(q) || t.description.toLowerCase().includes(q) || t.tickers.some(tick => tick.toLowerCase().includes(q)));
    }
    return result;
  }, [activeCategory, searchQuery]);

  const fetchThemeData = useCallback(async (theme: ThemeDef) => {
    setLoadingTheme(true);
    const tickersStr = theme.tickers.join(",");
    try {
      const [quotesRes, sparkRes] = await Promise.all([
        apiClient.get<Record<string, StockQuote | { error: string }>>(`/market/quotes?tickers=${tickersStr}`),
        apiClient.get<{ data: Record<string, SparkPoint[]> }>(`/market/watchlist-sparklines?tickers=${tickersStr}`).catch(() => ({ data: {} })),
      ]);
      const sparks = (sparkRes.data || {}) as Record<string, SparkPoint[]>;
      const dataMap: Record<string, ThemeStockData> = {};
      for (const t of theme.tickers) {
        const q = quotesRes[t];
        dataMap[t] = { ticker: t, quote: (q && "error" in q) ? null : (q as StockQuote), sparkline: sparks[t] || [] };
      }
      setThemeData(dataMap);
    } catch {
      showToast("error", t('trending_intelligence_fault'));
    } finally {
      setLoadingTheme(false);
    }
  }, [showToast, t]);

  const indexAllToWatchlist = async () => {
    if (!selectedTheme) return;
    setCopying(true);
    try {
      const saved = localStorage.getItem("mango_watchlist");
      let items: any[] = [];
      if (saved) items = JSON.parse(saved);

      const existingTickers = new Set(items.map(i => i.ticker));
      const toAdd = selectedTheme.tickers.filter(t => !existingTickers.has(t));

      if (toAdd.length === 0) {
        showToast("info", t('toast_entity_exists'));
        setCopying(false);
        return;
      }

      const newItems = toAdd.map((ticker, idx) => ({
        id: `wl-${Date.now()}-${ticker}-${idx}`,
        ticker: ticker,
        addedAt: new Date().toISOString().split("T")[0],
        notes: `From Theme: ${selectedTheme.name}`,
        alertPrice: null,
        order: items.length + idx,
      }));

      localStorage.setItem("mango_watchlist", JSON.stringify([...items, ...newItems]));
      showToast("success", `${newItems.length} ${t('toast_entities_indexed')}`);
      
      // Artificial delay for visual feedback
      await new Promise(r => setTimeout(r, 1000));
    } catch (e) {
      showToast("error", t('error_generic'));
    } finally {
      setCopying(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#FFFAF5] text-[#2D1B06] p-4 lg:p-10 space-y-10 selection:bg-mango-accent selection:text-[#2D1B06] overflow-x-hidden">
      
      {/* --- Quantum Hero Header --- */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative rounded-[2.5rem] bg-gradient-to-br from-[#FFF3E0] via-[#FFF8F0] to-white p-8 lg:p-16 overflow-hidden border border-[#FF8C00]/10 shadow-[0_32px_120px_rgba(255,140,0,0.08)]"
      >
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/10 blur-[160px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none animate-pulse" />
        <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-blue-400/5 blur-[120px] rounded-full translate-y-1/2 -translate-x-1/4 pointer-events-none" />
        
        <div className="relative z-10 max-w-5xl space-y-10">
          <div className="flex flex-wrap items-center gap-5">
            <motion.div 
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ delay: 0.2 }}
              className="inline-flex items-center gap-3 px-5 py-2.5 rounded-full bg-mango-accent/10 border border-mango-accent/20 backdrop-blur-md"
            >
              <Sparkles size={18} className="text-mango-accent animate-spin-slow" />
              <span className="text-[11px] font-black uppercase tracking-[0.4em] text-mango-accent">
                {t('trending_node_discovery')}
              </span>
            </motion.div>
            <motion.div 
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ delay: 0.3 }}
              className="px-5 py-2.5 rounded-full bg-blue-500/5 border border-blue-500/10 flex items-center gap-3 backdrop-blur-md"
            >
              <Binary size={14} className="text-blue-500" />
              <span className="text-[11px] font-bold text-blue-500 uppercase tracking-widest">
                {t('trending_alpha_engine')}
              </span>
            </motion.div>
          </div>
          
          <h1 className="text-6xl lg:text-9xl font-black tracking-tighter text-[#2D1B06] leading-[0.85] uppercase">
            {t('trending_title').split(' ').map((word, i) => (
              <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{word}</span>
            ))}
          </h1>
          
          <p className="text-2xl text-[#A07820] max-w-3xl font-medium leading-relaxed opacity-80">
            {t('trending_subtitle')}
          </p>

          <div className="relative max-w-2xl group mt-4">
             <div className="absolute -inset-2 bg-mango-accent/10 blur-3xl opacity-0 group-focus-within:opacity-100 transition-all duration-700 rounded-[3rem]" />
             <Search size={22} className="absolute left-8 top-1/2 -translate-y-1/2 text-[#8B6914] z-10 opacity-60" />
             <input 
               value={searchQuery}
               onChange={(e) => setSearchQuery(e.target.value)}
               placeholder={t('trending_scan_placeholder')}
               className="w-full bg-white/40 backdrop-blur-xl border border-[#FF8C00]/15 rounded-[2.5rem] py-7 pl-20 pr-10 text-sm font-black uppercase tracking-widest focus:outline-none focus:border-mango-accent/50 focus:bg-white/80 transition-all relative z-10 shadow-2xl placeholder:text-[#6B5210]/40"
             />
          </div>
        </div>
      </motion.div>

      {/* --- Filter Nexus --- */}
      <div className="flex flex-col lg:flex-row items-center justify-between gap-8 px-2">
        <div className="flex items-center gap-4 overflow-x-auto pb-4 hide-scrollbar w-full lg:w-auto">
          {CATEGORIES.map(cat => (
            <button
              key={cat}
              onClick={() => setActiveCategory(cat)}
              className={`shrink-0 px-8 py-4 rounded-[1.8rem] text-[12px] font-black uppercase tracking-widest transition-all border-2 ${
                activeCategory === cat 
                ? "bg-[#2D1B06] text-white border-transparent shadow-[0_15px_40px_rgba(45,27,6,0.2)] scale-105" 
                : "bg-white text-[#8B6914] border-[#FF8C00]/10 hover:border-mango-accent/40 hover:text-mango-accent"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
        <div className="flex bg-white/60 backdrop-blur-md p-2 rounded-[2rem] border border-[#FF8C00]/10 shadow-lg">
            <button 
              onClick={() => setViewMode("grid")} 
              className={`p-4 rounded-[1.5rem] transition-all duration-500 ${viewMode === "grid" ? "bg-mango-accent text-[#2D1B06] shadow-xl scale-110" : "text-[#8B6914] hover:text-[#2D1B06]"}`}
            >
              <LayoutGrid size={22} />
            </button>
            <button 
              onClick={() => setViewMode("list")} 
              className={`p-4 rounded-[1.5rem] transition-all duration-500 ${viewMode === "list" ? "bg-mango-accent text-[#2D1B06] shadow-xl scale-110" : "text-[#8B6914] hover:text-[#2D1B06]"}`}
            >
              <List size={22} />
            </button>
        </div>
      </div>

      {/* --- Themes Matrix --- */}
      <div className={viewMode === "grid" ? "grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-10" : "flex flex-col gap-8"}>
        <AnimatePresence mode="popLayout">
          {filteredThemes.map((theme, i) => (
            <motion.div
              layout
              initial={{ opacity: 0, y: 40 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9 }}
              transition={{ duration: 0.6, delay: i * 0.08, ease: [0.23, 1, 0.32, 1] }}
              key={theme.id}
              onClick={() => { setSelectedTheme(theme); fetchThemeData(theme); }}
              className="group relative bg-white rounded-[3.5rem] border border-[#FF8C00]/10 p-12 hover:border-mango-accent/50 hover:shadow-[0_40px_100px_rgba(255,140,0,0.08)] cursor-pointer transition-all duration-700 overflow-hidden h-full flex flex-col"
            >
              <div className="absolute top-0 right-0 w-64 h-64 bg-gradient-to-br from-transparent to-mango-accent/5 opacity-0 group-hover:opacity-100 transition-opacity duration-700 pointer-events-none" />
              <div className={`absolute -top-32 -right-32 w-80 h-80 rounded-full blur-[120px] opacity-[0.02] bg-mango-accent pointer-events-none group-hover:opacity-[0.1] transition-all duration-1000 group-hover:scale-150`} />
              
              <div className="flex items-start justify-between mb-12 relative z-10">
                <div className="flex items-center gap-7">
                   <div className="w-20 h-20 rounded-[2.2rem] flex items-center justify-center border-2 transition-all duration-1000 group-hover:rotate-[15deg] group-hover:scale-110 shadow-2xl"
                        style={{ backgroundColor: `${theme.color}15`, borderColor: `${theme.color}40`, color: theme.color }}>
                      <theme.icon size={40} strokeWidth={2.5} />
                   </div>
                   <div>
                      <h3 className="text-3xl font-black text-[#2D1B06] tracking-tighter uppercase leading-none">{theme.name}</h3>
                      <div className="flex items-center gap-3 mt-3">
                        <div className="w-1.5 h-1.5 rounded-full bg-mango-accent group-hover:animate-ping" />
                        <p className="text-[11px] font-black text-[#8B6914] uppercase tracking-[0.4em] opacity-60">{theme.category}</p>
                      </div>
                   </div>
                </div>
                <div className="p-4 bg-mango-accent/5 rounded-[1.8rem] text-mango-accent group-hover:text-white group-hover:bg-mango-accent transition-all duration-500 group-hover:translate-x-2">
                   <ChevronRight size={24} strokeWidth={3} />
                </div>
              </div>

              <p className="text-lg text-[#A07820] font-medium leading-relaxed mb-12 flex-1 opacity-90">{theme.description}</p>

              <div className="flex flex-wrap gap-3 mb-12">
                {theme.tickers.slice(0, 4).map(t => (
                  <span key={t} className="text-[10px] font-black px-4 py-2 rounded-2xl bg-[#FF8C00]/5 text-[#8B6914] border border-[#FF8C00]/15 group-hover:border-mango-accent/30 group-hover:bg-white uppercase tracking-widest transition-all duration-500">
                    {t}
                  </span>
                ))}
                {theme.tickers.length > 4 && (
                  <span className="text-[10px] font-black px-4 py-2 rounded-2xl bg-mango-accent/10 text-mango-accent border border-mango-accent/20">
                    +{theme.tickers.length - 4}
                  </span>
                )}
              </div>

              <div className="pt-10 border-t border-[#FF8C00]/10 flex justify-between items-center relative z-10">
                 <div className="flex items-center gap-4">
                    <div className="p-2.5 bg-mango-accent/10 rounded-xl">
                      <Radio size={14} className="text-mango-accent animate-pulse" />
                    </div>
                    <span className="text-[11px] font-black text-[#8B6914] uppercase tracking-widest">
                      {theme.tickers.length} {t('trending_indexed_nodes')}
                    </span>
                 </div>
                 <div className="flex items-center gap-3">
                    <span className="text-[10px] font-black text-mango-accent uppercase tracking-[0.3em] opacity-0 group-hover:opacity-100 transition-all duration-500 translate-x-4 group-hover:translate-x-0">
                      {t('trending_engage_cluster')}
                    </span>
                 </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      {/* --- Detailed Drawer Nexus --- */}
      <AnimatePresence>
        {selectedTheme && (
          <div className="fixed inset-0 z-[100] flex justify-end">
            <motion.div 
              initial={{ opacity: 0 }} 
              animate={{ opacity: 1 }} 
              exit={{ opacity: 0 }} 
              className="absolute inset-0 bg-[#2D1B06]/90 backdrop-blur-2xl" 
              onClick={() => setSelectedTheme(null)} 
            />
            <motion.div 
              initial={{ x: '100%', skewX: 2 }} 
              animate={{ x: 0, skewX: 0 }} 
              exit={{ x: '100%', skewX: 2 }} 
              transition={{ type: 'spring', damping: 35, stiffness: 250, mass: 1 }}
              className="relative w-full max-w-4xl bg-[#FFFAF5] border-l-4 border-mango-accent/20 h-full overflow-hidden flex flex-col shadow-[-60px_0_150px_rgba(0,0,0,0.6)]"
            >
              <div className="p-12 border-b border-[#FF8C00]/10 bg-white relative overflow-hidden shrink-0">
                <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-mango-accent/10 blur-[150px] rounded-full pointer-events-none animate-pulse" />
                <div className="absolute bottom-0 left-0 w-64 h-2 bg-gradient-to-r from-mango-accent to-transparent" />
                
                <div className="flex items-start justify-between relative z-10">
                  <div className="flex items-center gap-8">
                    <motion.div 
                      initial={{ scale: 0.5, rotate: -20 }}
                      animate={{ scale: 1, rotate: 0 }}
                      className="w-24 h-24 rounded-[3rem] flex items-center justify-center border-4 shadow-[0_20px_50px_rgba(0,0,0,0.1)]"
                      style={{ backgroundColor: `${selectedTheme.color}15`, borderColor: `${selectedTheme.color}40`, color: selectedTheme.color }}>
                      <selectedTheme.icon size={48} strokeWidth={2.5} />
                    </motion.div>
                    <div className="space-y-3">
                      <h2 className="text-4xl lg:text-5xl font-black text-[#2D1B06] tracking-tighter uppercase leading-tight">{selectedTheme.name}</h2>
                      <div className="flex flex-wrap items-center gap-4">
                        <div className="flex items-center gap-2.5 px-4 py-1.5 rounded-full bg-mango-accent/10 border border-mango-accent/20">
                          <div className="w-2 h-2 rounded-full bg-mango-accent animate-pulse" />
                          <span className="text-[11px] font-black text-mango-accent uppercase tracking-[0.4em]">{selectedTheme.category}</span>
                        </div>
                        <div className="flex items-center gap-2.5 px-4 py-1.5 rounded-full bg-blue-500/5 border border-blue-500/10">
                          <Binary size={12} className="text-blue-500" />
                          <span className="text-[11px] font-black text-blue-500 uppercase tracking-widest">{selectedTheme.tickers.length} {t('trending_indexed_nodes')}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                  <button 
                    onClick={() => setSelectedTheme(null)} 
                    className="p-5 bg-[#2D1B06]/5 hover:bg-[#2D1B06] rounded-[2rem] text-[#8B6914] hover:text-white transition-all duration-500 hover:rotate-90 group"
                  >
                    <X size={32} className="group-hover:scale-110" />
                  </button>
                </div>
              </div>

              <div className="flex-1 overflow-y-auto custom-scrollbar p-12 space-y-12">
                {loadingTheme ? (
                  <div className="flex flex-col items-center justify-center py-48 gap-10">
                    <div className="relative">
                      <Loader2 size={64} className="animate-spin text-mango-accent" />
                      <div className="absolute inset-0 bg-mango-accent/20 blur-2xl rounded-full" />
                    </div>
                    <p className="text-[12px] font-black text-[#8B6914] uppercase tracking-[0.6em] animate-pulse">
                      {t('trending_syncing_cluster')}
                    </p>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 gap-5">
                    <AnimatePresence mode="popLayout">
                      {selectedTheme.tickers.map((ticker, idx) => {
                        const data = themeData[ticker];
                        const isUp = (data?.quote?.change_percent || 0) >= 0;
                        return (
                          <motion.div 
                            key={ticker} 
                            initial={{ opacity: 0, x: 20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: idx * 0.05 }}
                            onClick={() => handleSearch(ticker)} 
                            className="group flex items-center gap-8 p-8 bg-white rounded-[3rem] border border-[#FF8C00]/10 hover:border-mango-accent/40 hover:shadow-[0_20px_60px_rgba(255,140,0,0.06)] transition-all duration-500 cursor-pointer"
                          >
                             <div className="w-16 h-16 bg-[#FFF3E0] rounded-[1.8rem] p-3 shadow-xl group-hover:scale-110 group-hover:rotate-3 transition-all duration-700">
                                <StockLogo symbol={ticker} size="medium" />
                             </div>
                             <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-4">
                                   <span className="text-2xl font-black text-[#2D1B06] tracking-tighter uppercase group-hover:text-mango-accent transition-colors">{ticker}</span>
                                   <span className="text-[11px] font-black text-[#8B6914] uppercase tracking-[0.2em] truncate opacity-40">{data?.quote?.name}</span>
                                </div>
                                <div className="flex items-center gap-4 mt-2">
                                   <span className="text-xl font-mono font-black text-[#2D1B06] tabular-nums">${data?.quote?.price?.toFixed(2) ?? '---'}</span>
                                   {data?.quote && (
                                     <div className={`flex items-center gap-2 px-3 py-1 rounded-full border ${isUp ? 'bg-mango-success/5 border-mango-success/20 text-mango-success' : 'bg-mango-error/5 border-mango-error/20 text-mango-error'}`}>
                                        {isUp ? <TrendingUp size={12} strokeWidth={3} /> : <TrendingDown size={12} strokeWidth={3} />}
                                        <span className="text-xs font-mono font-black">
                                          {isUp ? '+' : ''}{data.quote.change_percent?.toFixed(2) ?? '0.00'}%
                                        </span>
                                     </div>
                                   )}
                                </div>
                             </div>
                             <div className="hidden lg:block opacity-30 group-hover:opacity-100 transition-all duration-700 group-hover:scale-110">
                                <MiniSparkline data={data?.sparkline || []} color={isUp ? "var(--mango-success)" : "var(--mango-error)"} width={120} height={40} />
                             </div>
                             <div className="p-4 rounded-[1.5rem] bg-mango-accent/5 text-mango-accent group-hover:text-white group-hover:bg-mango-accent transition-all duration-500">
                                <Maximize2 size={22} strokeWidth={3} />
                             </div>
                          </motion.div>
                        );
                      })}
                    </AnimatePresence>
                  </div>
                )}
              </div>

              <div className="p-12 bg-white border-t border-[#FF8C00]/10 shrink-0 flex flex-col sm:flex-row justify-between items-center gap-8 shadow-[0_-20px_50px_rgba(0,0,0,0.02)]">
                 <div className="flex items-center gap-6">
                    <div className="p-4 bg-blue-500/10 rounded-[1.8rem] border border-blue-500/20 shadow-inner">
                       <ShieldCheck size={28} className="text-blue-500" />
                    </div>
                    <div>
                       <p className="text-[12px] font-black text-[#2D1B06] uppercase tracking-[0.2em]">{t('trending_verified_cluster')}</p>
                       <p className="text-[10px] font-bold text-[#8B6914] uppercase tracking-widest opacity-60">{t('trending_last_updated_mins')}</p>
                    </div>
                 </div>
                 <button 
                  disabled={copying}
                  onClick={indexAllToWatchlist} 
                  className={`group relative overflow-hidden px-12 py-6 ${copying ? 'bg-mango-success' : 'bg-mango-accent'} text-[#2D1B06] rounded-[2.5rem] text-[13px] font-black uppercase tracking-[0.3em] shadow-[0_20px_60px_rgba(255,140,0,0.3)] hover:shadow-mango-accent/40 hover:scale-105 active:scale-95 transition-all duration-500 disabled:opacity-70`}
                 >
                    <div className="flex items-center gap-4 relative z-10">
                      {copying ? (
                        <>
                          <Check size={20} strokeWidth={3} className="animate-bounce" />
                          <span>{t('ideas_added')}</span>
                        </>
                      ) : (
                        <>
                          <Copy size={20} strokeWidth={3} className="group-hover:rotate-12 transition-transform" />
                          <span>{t('trending_copy_portfolio_btn')}</span>
                        </>
                      )}
                    </div>
                    <div className="absolute inset-0 bg-white/20 translate-y-full group-hover:translate-y-0 transition-transform duration-500" />
                 </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
}
