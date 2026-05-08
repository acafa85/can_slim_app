"use client";

import React, { useState, useEffect, useRef, useMemo, useCallback } from "react";
import { 
  Search, TrendingUp, TrendingDown, Filter, ChevronDown, 
  LayoutGrid, Activity, DollarSign, ActivitySquare, X, RefreshCcw, 
  Zap, ArrowRightLeft, Target, Globe, ShieldCheck, Box, Maximize2,
  Lock, ArrowUpRight, BarChart3, Binary, Sparkles, Radio, Cpu, 
  Microscope, Rocket, Dna, Flame, Shield, Compass
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { apiClient } from "@/lib/apiClient";
import { useToast } from "@/context/ToastContext";
import { ScreenerItem } from "@/types/market";
import { Sparkline } from "./Sparkline";
import { StockLogo } from "./StockLogo";
import { LoadingWrapper } from "./LoadingWrapper";
import { motion, AnimatePresence } from "framer-motion";

const ARG_TICKERS = ["MELI", "YPF", "GGAL", "BMA", "CEPU", "PAM", "TGS", "LOMA", "TECO2", "EDN", "IRS", "CRESY", "SUPV"];

function getDefaultFilters(lang: string) {
  const all = lang === 'es' ? "Todos" : "All";
  return {
    sector: all,
    marketCap: all,
    peRatio: all,
    dividendYield: all,
    change: all,
    rsi: all,
    beta: all,
    volume: all,
    search: "",
  };
}

export type FilterState = ReturnType<typeof getDefaultFilters>;

function getSmartPresets(lang: string) {
  const df = getDefaultFilters(lang);
  if (lang === 'es') {
    return [
      { id: 'alpha', label: 'Alpha Leaders', icon: Zap, color: '#FF8C00', filters: { ...df, rsi: 'Sobrecomprado (>70)', change: 'Muy Positivo (>+3%)' } },
      { id: 'dividends', label: 'Dividend Kings', icon: DollarSign, color: '#fbbf24', filters: { ...df, dividendYield: '>5%', peRatio: '10x - 20x' } },
      { id: 'oversold', label: 'Oversold Blue-Chips', icon: Target, color: '#3b82f6', filters: { ...df, rsi: 'Sobrevendido (<30)', marketCap: 'Mega (>$200B)' } },
      { id: 'value', label: 'Deep Value', icon: TrendingDown, color: '#f43f5e', filters: { ...df, peRatio: '<10x', marketCap: 'Large ($10B-$200B)' } }
    ];
  }
  return [
    { id: 'alpha', label: 'Alpha Leaders', icon: Zap, color: '#FF8C00', filters: { ...df, rsi: 'Overbought (>70)', change: 'Very Positive (>+3%)' } },
    { id: 'dividends', label: 'Dividend Kings', icon: DollarSign, color: '#fbbf24', filters: { ...df, dividendYield: '>5%', peRatio: '10x - 20x' } },
    { id: 'oversold', label: 'Oversold Blue-Chips', icon: Target, color: '#3b82f6', filters: { ...df, rsi: 'Oversold (<30)', marketCap: 'Mega (>$200B)' } },
    { id: 'value', label: 'Deep Value', icon: TrendingDown, color: '#f43f5e', filters: { ...df, peRatio: '<10x', marketCap: 'Large ($10B-$200B)' } }
  ];
}

function DropdownFilter({ label, icon: Icon, filterKey, options, filters, updateFilter }: { label: string, icon: React.ElementType, filterKey: keyof FilterState, options: string[], filters: FilterState, updateFilter: (key: keyof FilterState, value: string) => void }) {
  const allValue = options[0];
  const isActive = filters[filterKey] !== allValue;
  return (
    <div className="relative group flex-shrink-0">
      <label className="text-[8px] font-black tracking-[0.3em] uppercase text-[#8B6914] opacity-40 mb-2 flex items-center gap-2 ml-1">
        <Icon size={10} className={isActive ? "text-mango-accent" : ""} /> {label}
      </label>
      <div className="relative">
        <select
          value={filters[filterKey]}
          onChange={e => updateFilter(filterKey, e.target.value)}
          className={`w-full min-w-[180px] pl-5 pr-10 py-4 appearance-none rounded-2xl text-[11px] font-black tracking-tight transition-all outline-none cursor-pointer border ${
            isActive 
              ? "bg-mango-accent/10 border-mango-accent/30 text-mango-accent shadow-[0_0_15px_rgba(255,140,0,0.1)]" 
              : "bg-white/[0.02] border-white/5 text-gray-400 hover:border-white/20 hover:text-white hover:bg-white/[0.05]"
          }`}
        >
          {options.map(opt => <option key={opt} value={opt} className="bg-[#16181D] text-white font-bold">{opt}</option>)}
        </select>
        <ChevronDown size={14} className={`absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none transition-colors ${isActive ? "text-mango-accent" : "text-gray-500"}`} />
      </div>
    </div>
  );
}

export function Screener() {
  const { handleSearch, region } = useView();
  const { showToast } = useToast();
  const { language, t } = useLanguage();

  const defaultFilters = useMemo(() => getDefaultFilters(language), [language]);
  const SMART_PRESETS = useMemo(() => getSmartPresets(language), [language]);

  const FILTER_OPTIONS = useMemo(() => ({
    sector: language === 'es' ? ["Todos", "Tecnología", "Servicios Financieros", "Energía", "Salud", "Consumo Discrecional", "Industriales", "Comunicaciones", "Consumo Defensivo", "Materiales Básicos", "Real Estate", "Utilidades"] : ["All", "Technology", "Financial Services", "Energy", "Healthcare", "Consumer Discretionary", "Industrials", "Communications", "Consumer Staples", "Basic Materials", "Real Estate", "Utilities"],
    marketCap: language === 'es' ? ["Todos", "Mega (>$200B)", "Large ($10B-$200B)", "Mid ($2B-$10B)", "Small ($300M-$2B)", "Micro (<$300M)"] : ["All", "Mega (>$200B)", "Large ($10B-$200B)", "Mid ($2B-$10B)", "Small ($300M-$2B)", "Micro (<$300M)"],
    peRatio: language === 'es' ? ["Todos", "<10x", "10x - 20x", "20x - 30x", ">30x", "Negativo (<0)"] : ["All", "<10x", "10x - 20x", "20x - 30x", ">30x", "Negative (<0)"],
    dividendYield: language === 'es' ? ["Todos", ">0%", ">2%", ">5%", ">8%"] : ["All", ">0%", ">2%", ">5%", ">8%"],
    change: language === 'es' ? ["Todos", "Positivo (>0%)", "Muy Positivo (>+3%)", "Negativo (<0%)", "Muy Negativo (<-3%)"] : ["All", "Positive (>0%)", "Very Positive (>+3%)", "Negative (<0%)", "Very Negative (<-3%)"],
    rsi: language === 'es' ? ["Todos", "Sobrevendido (<30)", "Neutral (30-70)", "Sobrecomprado (>70)"] : ["All", "Oversold (<30)", "Neutral (30-70)", "Overbought (>70)"],
    beta: language === 'es' ? ["Todos", "Baja (<0.8)", "Mercado (0.8-1.2)", "Alta (>1.2)"] : ["All", "Low (<0.8)", "Market (0.8-1.2)", "High (>1.2)"],
    volume: language === 'es' ? ["Todos", ">500K", ">1M", ">5M"] : ["All", ">500K", ">1M", ">5M"],
  }), [language]);

  const [data, setData] = useState<ScreenerItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState<FilterState>(defaultFilters);
  const [activeTab, setActiveTab] = useState<"General" | "Fundamentals" | "Technicals" | "Dividends">("General");
  const [activePreset, setActivePreset] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<keyof ScreenerItem>("market_cap");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  useEffect(() => {
    setFilters(defaultFilters);
    setActivePreset(null);
  }, [language, defaultFilters]);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const result = await apiClient.get<{data: ScreenerItem[]}>(`/market/screener?region=${region}`);
      setData(result.data || []);
    } catch (err: any) {
      showToast("error", t('error_generic'));
    } finally {
      setLoading(false);
    }
  }, [region, t, showToast]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const updateFilter = (key: keyof FilterState, value: string) => {
    setActivePreset(null);
    setFilters(prev => ({ ...prev, [key]: value }));
  };

  const applyPreset = (preset: typeof SMART_PRESETS[0]) => {
    if (activePreset === preset.id) {
       setFilters(defaultFilters);
       setActivePreset(null);
    } else {
       setFilters(preset.filters);
       setActivePreset(preset.id);
       showToast("success", preset.label);
    }
  };

  const allLabel = language === 'es' ? "Todos" : "All";

  const filtered = useMemo(() => {
    return data
      .filter(s => {
        if (filters.search && !s.ticker.includes(filters.search.toUpperCase()) && !s.name.toLowerCase().includes(filters.search.toLowerCase())) return false;
        
        if (filters.sector !== allLabel) {
            const lowSec = s.sector.toLowerCase();
            const fSec = filters.sector.toLowerCase();
            const sectorMap: Record<string, string[]> = {
              "tecnología": ["tech"], "servicios financieros": ["financ"], "energía": ["energy"],
              "salud": ["health"], "consumo discrecional": ["cyclical"], "industriales": ["industr"],
              "comunicaciones": ["communication"], "consumo defensivo": ["defensive"], "materiales básicos": ["basic"],
              "real estate": ["real estate"], "utilidades": ["utilit"]
            };
            const mapped = sectorMap[fSec] || [fSec];
            if (!mapped.some(m => lowSec.includes(m))) return false;
        }

        if (filters.marketCap !== allLabel) {
          const mc = s.market_cap;
          if (mc == null) return false;
          if (filters.marketCap.includes("Mega") && mc < 200e9) return false;
          if (filters.marketCap.includes("Large") && (mc < 10e9 || mc >= 200e9)) return false;
          if (filters.marketCap.includes("Mid") && (mc < 2e9 || mc >= 10e9)) return false;
          if (filters.marketCap.includes("Small") && (mc < 300e6 || mc >= 2e9)) return false;
          if (filters.marketCap.includes("Micro") && mc >= 300e6) return false;
        }

        if (filters.peRatio !== allLabel) {
          const pe = s.pe_ratio;
          if (pe == null) return false;
          if (filters.peRatio === "<10x" && (pe >= 10 || pe < 0)) return false;
          if (filters.peRatio === "10x - 20x" && (pe < 10 || pe >= 20)) return false;
          if (filters.peRatio === "20x - 30x" && (pe < 20 || pe >= 30)) return false;
          if (filters.peRatio === ">30x" && pe < 30) return false;
          if ((filters.peRatio === "Negativo (<0)" || filters.peRatio === "Negative (<0)") && pe >= 0) return false;
        }

        if (filters.dividendYield !== allLabel) {
          const dy = s.dividend_yield;
          if (dy == null) return false;
          if (filters.dividendYield === ">0%" && dy <= 0) return false;
          if (filters.dividendYield === ">2%" && dy <= 2) return false;
          if (filters.dividendYield === ">5%" && dy <= 5) return false;
          if (filters.dividendYield === ">8%" && dy <= 8) return false;
        }

        if (filters.change !== allLabel) {
          const chg = s.change_percent;
          if (filters.change.includes("Positivo (") || filters.change.includes("Positive (")) { if (chg <= 0) return false; }
          if (filters.change.includes("Muy Positivo (") || filters.change.includes("Very Positive (")) { if (chg <= 3) return false; }
          if (filters.change.includes("Negativo (") || filters.change.includes("Negative (")) { if (chg >= 0) return false; }
          if (filters.change.includes("Muy Negativo (") || filters.change.includes("Very Negative (")) { if (chg >= -3) return false; }
        }

        if (filters.rsi !== allLabel) {
          const rsi = s.rsi_14;
          if (rsi == null) return false;
          if ((filters.rsi.includes("Sobrevendido") || filters.rsi.includes("Oversold")) && rsi >= 30) return false;
          if ((filters.rsi.includes("Sobrecomprado") || filters.rsi.includes("Overbought")) && rsi <= 70) return false;
          if (filters.rsi.includes("Neutral") && (rsi < 30 || rsi > 70)) return false;
        }

        if (filters.beta !== allLabel) {
          const b = s.beta;
          if (b == null) return false;
          if ((filters.beta.includes("Baja") || filters.beta.includes("Low")) && b >= 0.8) return false;
          if ((filters.beta.includes("Alta") || filters.beta.includes("High")) && b <= 1.2) return false;
          if ((filters.beta.includes("Mercado") || filters.beta.includes("Market")) && (b < 0.8 || b > 1.2)) return false;
        }

        if (filters.volume !== allLabel) {
          const vol = s.volume_avg;
          if (vol == null) return false;
          if (filters.volume === ">500K" && vol <= 500000) return false;
          if (filters.volume === ">1M" && vol <= 1000000) return false;
          if (filters.volume === ">5M" && vol <= 5000000) return false;
        }

        return true;
      })
      .sort((a, b) => {
        const av = (a[sortBy] ?? 0) as number;
        const bv = (b[sortBy] ?? 0) as number;
        return sortDir === "desc" ? bv - av : av - bv;
      });
  }, [data, filters, sortBy, sortDir, allLabel]);

  const handleSort = (col: keyof ScreenerItem) => {
    if (sortBy === col) setSortDir(d => (d === "asc" ? "desc" : "asc"));
    else { setSortBy(col); setSortDir("desc"); }
  };

  const formatCurrency = (val: number | null | undefined, isLarge = false) => {
    if (val == null) return "—";
    if (isLarge) {
        if (val >= 1e12) return `$${(val / 1e12).toFixed(2)}T`;
        if (val >= 1e9) return `$${(val / 1e9).toFixed(2)}B`;
        if (val >= 1e6) return `$${(val / 1e6).toFixed(2)}M`;
    }
    return `$${val.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  return (
    <div className="flex flex-col h-full bg-[#090A0F] text-[#E2E8F0] overflow-hidden selection:bg-mango-accent selection:text-[#090A0F] font-sans">
      
      {/* ─── QUANTUM HERO ─────────────────────────────────────────────────── */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
        className="relative px-10 pt-16 pb-24 bg-gradient-to-br from-[#090A0F] via-[#0B0E14] to-[#090A0F] border-b border-white/5 overflow-hidden shrink-0"
      >
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/5 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-mango-accent/20 to-transparent" />
        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-end gap-10">
          <div className="space-y-8">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full bg-mango-accent/10 border border-mango-accent/20 backdrop-blur-md">
                <Sparkles size={16} className="text-mango-accent animate-spin-slow" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">Alpha Engine L7</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-blue-500/5 border border-blue-500/10 flex items-center gap-3">
                <Globe size={14} className="text-blue-500" />
                <span className="text-[10px] font-black text-blue-500 uppercase tracking-widest">{region} GRID ACTIVE</span>
              </div>
            </div>
            <h1 className="text-6xl lg:text-9xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('screener_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-xl text-gray-400 max-w-3xl font-medium leading-relaxed">{t('screener_subtitle')}</p>
          </div>

          <div className="bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-[3rem] p-10 flex items-center gap-14 shadow-[0_20px_50px_rgba(0,0,0,0.5)]">
             <div>
                <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-3 flex items-center gap-2">
                   <Binary size={14} /> {t('screener_results_count')}
                </p>
                <div className="text-6xl font-black tracking-tighter">{filtered.length}</div>
             </div>
             <div className="w-px h-16 bg-[#FF8C00]/10" />
             <div>
                <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-3 flex items-center gap-2">
                   <Activity size={14} /> Criteria Flux
                </p>
                <div className="text-4xl font-black text-mango-accent">{Object.values(filters).filter(v => v !== allLabel && v !== "").length}</div>
             </div>
          </div>
        </div>
      </motion.div>

      {/* ─── TACTICAL CONTROL CENTER ──────────────────────────────────────── */}
      <div className="px-10 -mt-12 relative z-20 shrink-0">
        <div className="bg-[#16181D]/90 backdrop-blur-3xl rounded-[3.5rem] border border-white/10 shadow-[0_40px_100px_rgba(0,0,0,0.8)] overflow-hidden flex flex-col">
           <div className="px-10 py-5 bg-[#090A0F] border-b border-white/5 flex items-center gap-10 overflow-x-auto hide-scrollbar">
              <span className="text-[10px] font-black text-white/40 uppercase tracking-[0.4em] shrink-0">Engage Presets:</span>
              <div className="flex gap-5">
                {SMART_PRESETS.map(preset => (
                  <button 
                    key={preset.id} onClick={() => applyPreset(preset)}
                    className={`flex items-center gap-3 px-6 py-3 rounded-2xl text-[10px] font-black uppercase tracking-widest transition-all duration-500 whitespace-nowrap border ${
                      activePreset === preset.id 
                        ? "bg-mango-accent text-[#090A0F] border-transparent shadow-[0_0_20px_rgba(255,140,0,0.4)]" 
                        : "bg-white/[0.02] border-white/5 text-gray-500 hover:text-white hover:border-white/20 hover:bg-white/[0.05]"
                    }`}
                  >
                    <preset.icon size={14} />
                    {preset.label}
                  </button>
                ))}
              </div>
           </div>

           <div className="p-8 border-b border-white/5 flex flex-col xl:flex-row justify-between items-center gap-10">
              <div className="flex p-2 bg-[#090A0F] rounded-[2rem] border border-white/5 w-full xl:w-auto overflow-x-auto hide-scrollbar">
                 {([
                   { key: "General" as const, label: t('screener_tab_general') },
                   { key: "Fundamentals" as const, label: t('screener_tab_fundamentals') },
                   { key: "Technicals" as const, label: t('screener_tab_technicals') },
                   { key: "Dividends" as const, label: t('screener_tab_dividends') }
                 ]).map(tab => (
                   <button
                     key={tab.key} onClick={() => setActiveTab(tab.key)}
                     className={`px-10 py-4 rounded-2xl text-[11px] font-black uppercase tracking-[0.2em] transition-all duration-300 whitespace-nowrap ${
                       activeTab === tab.key 
                        ? "bg-white/10 text-white shadow-lg" 
                        : "text-gray-500 hover:text-white hover:bg-white/5"
                     }`}
                   >
                     {tab.label}
                   </button>
                 ))}
              </div>

              <div className="flex items-center gap-6 w-full xl:w-auto">
                 <div className="relative flex-1 xl:w-[400px]">
                    <Search size={20} className="absolute left-8 top-1/2 -translate-y-1/2 text-gray-500 z-10" />
                    <input 
                      value={filters.search} onChange={e => updateFilter("search", e.target.value)}
                      placeholder={t('search_placeholder')}
                      className="w-full pl-20 pr-10 py-6 bg-[#090A0F] border border-white/5 rounded-[2.2rem] text-xs font-black uppercase tracking-widest text-white focus:bg-white/[0.02] focus:border-mango-accent/40 outline-none transition-all placeholder:text-gray-600"
                    />
                 </div>
                 <button onClick={fetchData} className="p-5 bg-mango-accent text-[#090A0F] rounded-2xl shadow-[0_0_20px_rgba(255,140,0,0.3)] hover:shadow-[0_0_30px_rgba(255,140,0,0.5)] transition-all">
                    <RefreshCcw size={22} className={loading ? "animate-spin" : ""} />
                 </button>
              </div>
           </div>

           <div className="p-10 flex gap-10 overflow-x-auto hide-scrollbar bg-white/[0.01]">
              {activeTab === "General" && (
                <>
                  <DropdownFilter label={t('screener_sector_node')} icon={LayoutGrid} filterKey="sector" options={FILTER_OPTIONS.sector} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_equity_valuation')} icon={DollarSign} filterKey="marketCap" options={FILTER_OPTIONS.marketCap} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_volume_flux')} icon={Activity} filterKey="volume" options={FILTER_OPTIONS.volume} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_daily_change')} icon={TrendingUp} filterKey="change" options={FILTER_OPTIONS.change} filters={filters} updateFilter={updateFilter} />
                </>
              )}
              {activeTab === "Fundamentals" && (
                <>
                  <DropdownFilter label={t('screener_pe_valuation')} icon={ActivitySquare} filterKey="peRatio" options={FILTER_OPTIONS.peRatio} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_asset_tier')} icon={DollarSign} filterKey="marketCap" options={FILTER_OPTIONS.marketCap} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_yield_rating')} icon={DollarSign} filterKey="dividendYield" options={FILTER_OPTIONS.dividendYield} filters={filters} updateFilter={updateFilter} />
                </>
              )}
              {activeTab === "Technicals" && (
                <>
                  <DropdownFilter label={t('screener_rsi_momentum')} icon={Activity} filterKey="rsi" options={FILTER_OPTIONS.rsi} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_filter_beta')} icon={Zap} filterKey="beta" options={FILTER_OPTIONS.beta} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_daily_change')} icon={TrendingUp} filterKey="change" options={FILTER_OPTIONS.change} filters={filters} updateFilter={updateFilter} />
                </>
              )}
              {activeTab === "Dividends" && (
                <>
                  <DropdownFilter label={t('screener_net_yield')} icon={DollarSign} filterKey="dividendYield" options={FILTER_OPTIONS.dividendYield} filters={filters} updateFilter={updateFilter} />
                  <DropdownFilter label={t('screener_filter_market_cap')} icon={DollarSign} filterKey="marketCap" options={FILTER_OPTIONS.marketCap} filters={filters} updateFilter={updateFilter} />
                </>
              )}
           </div>
        </div>
      </div>

      {/* ─── MATRIX MATRIX MATRIX ─────────────────────────────────────────── */}
      <div className="flex-1 px-10 mt-12 mb-10 min-h-0 flex flex-col">
         <div className="flex-1 bg-[#16181D]/60 backdrop-blur-3xl rounded-[4rem] border border-white/5 shadow-[0_20px_50px_rgba(0,0,0,0.5)] overflow-hidden flex flex-col relative">
            <LoadingWrapper isLoading={loading} onRetry={fetchData} variant="table" className="flex-1 flex flex-col min-h-0">
               <div className="flex-1 overflow-auto custom-scrollbar">
                  <table className="w-full text-left border-collapse">
                     <thead className="sticky top-0 z-40 bg-[#090A0F]/95 backdrop-blur-3xl">
                        <tr className="text-[10px] font-black uppercase tracking-[0.4em] text-gray-500 border-b border-white/5">
                           <th className="px-12 py-10 sticky left-0 z-50 bg-[#090A0F]/95">Intelligence Node</th>
                           <th className="px-8 py-10 text-right cursor-pointer group hover:text-white transition-colors" onClick={() => handleSort("price")}>Price <ArrowRightLeft size={10} className="inline ml-2 opacity-20 group-hover:opacity-100 group-hover:text-mango-accent" /></th>
                           <th className="px-8 py-10 text-right cursor-pointer group hover:text-white transition-colors" onClick={() => handleSort("change_percent")}>Delta % <ArrowRightLeft size={10} className="inline ml-2 opacity-20 group-hover:opacity-100 group-hover:text-mango-accent" /></th>
                           <th className="px-8 py-10 text-center">Velocity (7D)</th>
                           <th className="px-8 py-10 text-right cursor-pointer group hover:text-white transition-colors" onClick={() => handleSort("volume_avg")}>Volume <ArrowRightLeft size={10} className="inline ml-2 opacity-20 group-hover:opacity-100 group-hover:text-mango-accent" /></th>
                           <th className="px-8 py-10 text-right cursor-pointer group hover:text-white transition-colors" onClick={() => handleSort("market_cap")}>Market Density <ArrowRightLeft size={10} className="inline ml-2 opacity-20 group-hover:opacity-100 group-hover:text-mango-accent" /></th>
                           <th className="px-12 py-10 text-right">Engage</th>
                        </tr>
                     </thead>
                     <tbody className="divide-y divide-white/5">
                        {filtered.map((s) => {
                          const isUp = s.change_percent >= 0;
                          return (
                            <tr key={s.ticker} onClick={() => handleSearch(s.ticker)} className="group hover:bg-white/[0.02] transition-all cursor-pointer">
                               <td className="px-12 py-8 sticky left-0 z-20 bg-[#16181D] group-hover:bg-[#1A1D24] transition-colors border-r border-white/5">
                                  <div className="flex items-center gap-6">
                                     <StockLogo symbol={s.ticker} size="medium" className="group-hover:scale-110 group-hover:rotate-3 transition-transform drop-shadow-[0_0_10px_rgba(255,140,0,0.3)]" />
                                     <div>
                                        <div className="flex items-center gap-3">
                                           <span className="text-xl font-black tracking-tighter text-white group-hover:text-mango-accent transition-colors">{s.ticker}</span>
                                           {ARG_TICKERS.includes(s.ticker) && <span className="px-2 py-0.5 rounded-lg bg-blue-500/20 border border-blue-500/30 text-blue-400 text-[8px] font-black">ADR</span>}
                                        </div>
                                        <span className="text-[10px] font-black text-gray-500 uppercase tracking-widest block mt-1">{s.name}</span>
                                     </div>
                                  </div>
                               </td>
                               <td className="px-8 py-8 text-right font-black text-lg tracking-tighter text-white">${s.price.toFixed(2)}</td>
                               <td className="px-8 py-8 text-right">
                                  <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-2xl border ${isUp ? "bg-green-500/10 border-green-500/20 text-green-400" : "bg-red-500/10 border-red-500/20 text-red-400"}`}>
                                     {isUp ? <TrendingUp size={14} strokeWidth={3} /> : <TrendingDown size={14} strokeWidth={3} />}
                                     <span className="text-sm font-black">{isUp ? "+" : ""}{s.change_percent.toFixed(2)}%</span>
                                  </div>
                               </td>
                               <td className="px-8 py-8 text-center">
                                  <div className="w-32 h-12 mx-auto opacity-50 group-hover:opacity-100 transition-all drop-shadow-[0_0_8px_rgba(0,0,0,0.5)]">
                                     <Sparkline data={s.trend_7d || []} color={isUp ? "#10b981" : "#ef4444"} />
                                  </div>
                               </td>
                               <td className="px-8 py-8 text-right text-gray-400 font-black text-xs">{formatCurrency(s.volume_avg, true).replace('$','')}</td>
                               <td className="px-8 py-8 text-right font-black text-base tracking-tighter text-gray-300">{formatCurrency(s.market_cap, true)}</td>
                               <td className="px-12 py-8 text-right">
                                  <button onClick={(e) => { e.stopPropagation(); handleSearch(s.ticker); }} className="p-4 bg-white/5 border border-white/10 rounded-2xl text-white hover:bg-mango-accent hover:border-mango-accent hover:text-[#090A0F] shadow-[0_0_15px_rgba(255,140,0,0)] hover:shadow-[0_0_20px_rgba(255,140,0,0.4)] transition-all group-hover:translate-x-2">
                                     <ArrowUpRight size={20} strokeWidth={3} />
                                  </button>
                               </td>
                            </tr>
                          );
                        })}
                     </tbody>
                  </table>
               </div>
            </LoadingWrapper>

            <div className="p-10 bg-[#090A0F] border-t border-white/5 flex flex-col md:flex-row justify-between items-center gap-10">
               <div className="flex gap-14">
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em]">Engine Protocol</p>
                     <div className="flex items-center gap-3">
                        <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.8)]" />
                        <span className="text-xs font-black text-white uppercase tracking-widest">Active Nexus Sync</span>
                     </div>
                  </div>
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em]">Grid Latency</p>
                     <span className="text-xs font-black text-white uppercase tracking-widest">0.04ms Alpha-Stream</span>
                  </div>
               </div>
               <div className="flex items-center gap-6">
                  <div className="text-right">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em] mb-1">Density Index</p>
                     <p className="text-xs font-black text-mango-accent uppercase tracking-widest drop-shadow-[0_0_10px_rgba(255,140,0,0.5)]">Quantum Secured</p>
                  </div>
                  <ShieldCheck size={32} className="text-mango-accent drop-shadow-[0_0_15px_rgba(255,140,0,0.5)]" />
               </div>
            </div>
         </div>
      </div>
    </div>
  );
}
