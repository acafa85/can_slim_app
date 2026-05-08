"use client";

import React, { useState, useEffect, useMemo, useCallback } from "react";
import axios from "axios";
import {
  TrendingUp, TrendingDown, Zap, Target, ArrowRight, Sparkles,
  RefreshCw, Plus, AlertCircle, Star, Globe, Cpu, Binary, Layers, ShieldCheck
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { StockLogo } from "./StockLogo";
import { motion, AnimatePresence } from "framer-motion";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface StockIdea { ticker: string; name: string; price: number; change_pct: number; ytd_pct: number; marketCap: number; peRatio: number; image: string; reason: string; badge: string; }
interface IdeaTheme { id: string; icon: string; title: string; subtitle: string; description: string; change_ytd: number; stocks: StockIdea[]; }

const BADGE_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  "TOP PICK": { bg: "bg-amber-50", text: "text-amber-700", border: "border-amber-200" },
  "MOMENTUM": { bg: "bg-emerald-50", text: "text-emerald-700", border: "border-emerald-200" },
  "CASH COW": { bg: "bg-blue-50", text: "text-blue-700", border: "border-blue-200" },
  "DEFENSIVE": { bg: "bg-slate-50", text: "text-slate-700", border: "border-slate-200" },
  "GROWTH": { bg: "bg-purple-50", text: "text-purple-700", border: "border-purple-200" },
  "VACA MUERTA": { bg: "bg-orange-50", text: "text-orange-700", border: "border-orange-200" },
  "TRENDING": { bg: "bg-rose-50", text: "text-rose-700", border: "border-rose-200" },
};

export function Ideas() {
  const { handleSearch, region } = useView();
  const { t } = useLanguage();
  const [themes, setThemes] = useState<IdeaTheme[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedTheme, setSelectedTheme] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<number | null>(null);
  const [watchlistTickers, setWatchlistTickers] = useState<Set<string>>(new Set());
  const [isRefreshing, setIsRefreshing] = useState(false);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("mango_watchlist");
      if (saved) {
        const parsed = JSON.parse(saved);
        setWatchlistTickers(new Set(parsed.map((i: any) => i.ticker)));
      }
    } catch {}
  }, []);

  const fetchIdeas = useCallback(async (isManualRefresh = false) => {
    if (region !== "AR" && region !== "US" && region !== "GLOBAL" && region !== "AR_BA") {
      setThemes([]); setLoading(false); return;
    }
    if (isManualRefresh) setIsRefreshing(true);
    try {
      setError(null);
      const res = await axios.get(`${API_URL}/ideas/`);
      if (res.data.status === "success") {
        setThemes(res.data.themes);
        if (res.data.themes.length > 0) setSelectedTheme(prev => prev || res.data.themes[0].id);
        if (res.data.generated_at) setLastUpdated(res.data.generated_at);
      }
    } catch (err: any) { setError(err.message || "Protocol Error"); }
    finally { setLoading(false); setIsRefreshing(false); }
  }, [region]);

  useEffect(() => { fetchIdeas(); }, [fetchIdeas]);

  const activeTheme = useMemo(() => themes.find(t => t.id === selectedTheme) || themes[0], [themes, selectedTheme]);

  const addToWatchlist = useCallback((stock: StockIdea) => {
    try {
      const saved = localStorage.getItem("mango_watchlist");
      const current = saved ? JSON.parse(saved) : [];
      if (!current.find((i: any) => i.ticker === stock.ticker)) {
        current.push({ ticker: stock.ticker, name: stock.name, addedAt: Date.now(), price: stock.price, change_pct: stock.change_pct });
        localStorage.setItem("mango_watchlist", JSON.stringify(current));
        setWatchlistTickers(prev => new Set([...prev, stock.ticker]));
      }
    } catch {}
  }, []);

  if (region !== "AR" && region !== "US" && region !== "GLOBAL" && region !== "AR_BA") {
    return (
      <div className="flex flex-col h-full bg-[#FFFAF5] items-center justify-center p-20 text-center space-y-10">
        <div className="w-40 h-40 rounded-full bg-mango-accent/5 flex items-center justify-center border border-mango-accent/10 shadow-4xl animate-pulse">
          <ShieldCheck size={80} className="text-mango-accent" />
        </div>
        <div className="space-y-4 max-w-2xl">
          <h2 className="text-5xl font-black text-[#2D1B06] uppercase tracking-tighter">Thematic Alpha Restricted</h2>
          <p className="text-xl text-[#8B6914] font-medium leading-relaxed opacity-60">Select <span className="text-mango-accent">AR</span> or <span className="text-mango-accent">US</span> regions to unlock neural thematic clusters.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-[#FFFAF5] text-[#2D1B06] overflow-hidden selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* ─── THEMATIC HERO ─────────────────────────────────────────────── */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
        className="relative px-10 pt-16 pb-24 bg-gradient-to-br from-[#FFF3E0] via-white to-white border-b border-[#FF8C00]/10 overflow-hidden shrink-0"
      >
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/5 blur-[160px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-end gap-10">
          <div className="space-y-8">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full bg-mango-accent/10 border border-mango-accent/20 backdrop-blur-md">
                <Sparkles size={16} className="text-mango-accent animate-spin-slow" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">Thematic Alpha v2</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-blue-500/5 border border-blue-500/10 flex items-center gap-3">
                <Globe size={14} className="text-blue-500" />
                <span className="text-[10px] font-black text-blue-500 uppercase tracking-widest">{t('ideas_alpha_unlocked')}</span>
              </div>
            </div>
            <h1 className="text-6xl lg:text-9xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('ideas_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-xl text-[#8B6914] max-w-3xl font-medium leading-relaxed opacity-80">{t('ideas_subtitle')}</p>
          </div>

          <div className="flex flex-col gap-6">
             <div className="bg-white/40 backdrop-blur-3xl border border-[#FF8C00]/10 rounded-3xl p-8 flex items-center gap-10 shadow-2xl">
                <div>
                   <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-2 opacity-50">Active Clusters</p>
                   <div className="text-5xl font-black tracking-tighter text-[#2D1B06]">{themes.length}</div>
                </div>
                <div className="w-px h-12 bg-[#FF8C00]/10" />
                <button onClick={() => fetchIdeas(true)} className="p-4 bg-[#2D1B06] text-white rounded-2xl hover:scale-110 transition-all shadow-xl">
                   <RefreshCw size={24} className={isRefreshing ? "animate-spin" : ""} />
                </button>
             </div>
          </div>
        </div>
      </motion.div>

      {/* ─── THEME NEXUS ────────────────────────────────────────────────── */}
      <div className="flex-1 px-10 -mt-12 mb-10 flex flex-col xl:flex-row gap-10 min-h-0">
         {/* Sidebar: Theme Selector */}
         <div className="w-full xl:w-1/3 flex flex-col gap-6 min-h-0">
            <div className="flex-1 bg-white/90 backdrop-blur-3xl rounded-[3.5rem] border border-[#FF8C00]/15 shadow-3xl overflow-hidden flex flex-col">
               <div className="p-8 border-b border-[#FF8C00]/10">
                  <h3 className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.4em]">{t('ideas_theme_nexus')}</h3>
               </div>
               <div className="flex-1 overflow-auto custom-scrollbar p-6 space-y-4">
                  {loading ? (
                    Array(6).fill(0).map((_,i) => (
                      <div key={i} className="h-24 bg-[#FF8C00]/5 rounded-[2rem] animate-pulse" />
                    ))
                  ) : (
                    themes.map(theme => (
                      <button
                        key={theme.id} onClick={() => setSelectedTheme(theme.id)}
                        className={`w-full flex items-center gap-6 p-6 rounded-[2.5rem] transition-all duration-500 border ${selectedTheme === theme.id ? "bg-[#2D1B06] border-[#2D1B06] text-white shadow-2xl scale-[1.02]" : "bg-white border-[#FF8C00]/10 text-[#2D1B06] hover:border-mango-accent hover:translate-x-2"}`}
                      >
                         <div className="text-4xl bg-white/10 p-2 rounded-2xl">{theme.icon}</div>
                         <div className="flex-1 text-left">
                            <h4 className="text-lg font-black tracking-tighter uppercase">{theme.title}</h4>
                            <p className={`text-[9px] font-black uppercase tracking-widest ${selectedTheme === theme.id ? "text-mango-accent" : "text-[#8B6914] opacity-60"}`}>{theme.subtitle}</p>
                         </div>
                         <div className={`text-sm font-black ${theme.change_ytd >= 0 ? "text-mango-success" : "text-rose-500"}`}>
                            {theme.change_ytd > 0 ? "+" : ""}{(theme.change_ytd * 100).toFixed(1)}%
                         </div>
                      </button>
                    ))
                  )}
               </div>
            </div>

            <div className="bg-indigo-600 rounded-[3rem] p-10 text-white relative overflow-hidden shadow-4xl group">
               <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 blur-3xl rounded-full translate-x-1/2 -translate-y-1/2 group-hover:scale-150 transition-transform duration-700" />
               <div className="relative z-10 space-y-6">
                  <div className="flex items-center gap-4">
                     <Zap size={24} className="text-mango-accent" />
                     <h3 className="text-2xl font-black tracking-tight uppercase">Alpha Terminal</h3>
                  </div>
                  <p className="text-sm font-medium opacity-80 leading-relaxed">Access deeper institutional metrics and autonomous valuation models.</p>
                  <button onClick={() => handleSearch("AAPL")} className="w-full bg-white text-[#2D1B06] py-5 rounded-2xl font-black text-[10px] uppercase tracking-[0.3em] shadow-xl hover:bg-mango-accent transition-all flex items-center justify-center gap-4">
                     Initialize Core <ArrowRight size={16} />
                  </button>
               </div>
            </div>
         </div>

         {/* Main Content: Theme Detail & Stocks */}
         <div className="flex-1 flex flex-col gap-10 min-h-0">
            <AnimatePresence mode="wait">
               {activeTheme && (
                 <motion.div 
                   key={activeTheme.id}
                   initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}
                   className="flex-1 flex flex-col gap-10 min-h-0"
                 >
                    <div className="bg-white/90 backdrop-blur-3xl rounded-[4rem] border border-[#FF8C00]/15 shadow-3xl p-12 shrink-0">
                       <div className="flex justify-between items-start gap-10">
                          <div className="space-y-6">
                             <div className="flex items-center gap-6">
                                <span className="text-6xl">{activeTheme.icon}</span>
                                <h2 className="text-5xl font-black text-[#2D1B06] tracking-tighter uppercase">{activeTheme.title}</h2>
                             </div>
                             <p className="text-xl text-[#8B6914] font-medium leading-relaxed max-w-3xl opacity-80">{activeTheme.description}</p>
                          </div>
                          <div className="bg-[#2D1B06] p-10 rounded-[3rem] text-center min-w-[200px] shadow-2xl">
                             <p className="text-[10px] font-black uppercase tracking-[0.4em] text-white/40 mb-4">{t('ideas_theme_momentum')}</p>
                             <p className={`text-5xl font-black tracking-tighter ${activeTheme.change_ytd >= 0 ? "text-mango-success" : "text-rose-500"}`}>
                                {activeTheme.change_ytd > 0 ? "+" : ""}{(activeTheme.change_ytd * 100).toFixed(1)}%
                             </p>
                          </div>
                       </div>
                    </div>

                    <div className="flex-1 overflow-auto custom-scrollbar pr-4 -mr-4">
                       <div className="grid grid-cols-1 md:grid-cols-2 gap-8 pb-10">
                          {activeTheme.stocks.map((stock, i) => {
                            const badge = BADGE_COLORS[stock.badge] || { bg: "bg-indigo-50", text: "text-indigo-600", border: "border-indigo-100" };
                            const inWatchlist = watchlistTickers.has(stock.ticker);
                            return (
                              <motion.div
                                key={stock.ticker} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
                                className="group bg-white rounded-[3rem] border border-[#FF8C00]/10 p-10 hover:border-mango-accent hover:shadow-4xl transition-all duration-500 relative"
                              >
                                 <div className="flex justify-between items-start mb-8">
                                    <div className="flex items-center gap-6">
                                       <StockLogo symbol={stock.ticker} src={stock.image} size="large" className="!rounded-2xl border-4 border-[#FF8C00]/5 shadow-xl group-hover:scale-110 transition-transform duration-500" />
                                       <div>
                                          <div className="flex items-center gap-3">
                                             <h4 className="text-3xl font-black text-[#2D1B06] tracking-tighter">{stock.ticker}</h4>
                                             <span className={`px-3 py-1 rounded-lg border text-[8px] font-black uppercase tracking-widest ${badge.bg} ${badge.text} ${badge.border}`}>{stock.badge}</span>
                                          </div>
                                          <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest opacity-60">{stock.name}</p>
                                       </div>
                                    </div>
                                    <div className="text-right">
                                       <p className="text-2xl font-black text-[#2D1B06] tracking-tighter">${stock.price.toFixed(2)}</p>
                                       <div className={`text-xs font-black flex items-center justify-end gap-1 ${stock.change_pct >= 0 ? "text-mango-success" : "text-rose-500"}`}>
                                          {stock.change_pct >= 0 ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
                                          {(stock.change_pct * 100).toFixed(2)}%
                                       </div>
                                    </div>
                                 </div>

                                 <div className="bg-[#FFFAF5] p-6 rounded-[2rem] border border-[#FF8C00]/5 text-sm text-[#8B6914] font-medium leading-relaxed italic mb-8 border-l-4 border-l-mango-accent/30">
                                    "{stock.reason}"
                                 </div>

                                 <div className="grid grid-cols-3 gap-6 pt-8 border-t border-[#FF8C00]/5">
                                    {[
                                      { label: t('ideas_market_cap'), val: `$${(stock.marketCap / 1e9).toFixed(1)}B` },
                                      { label: t('ideas_pe_ratio'), val: `${stock.peRatio.toFixed(1)}x` },
                                      { label: "Est. YTD", val: `${(stock.ytd_pct * 100).toFixed(1)}%`, color: stock.ytd_pct >= 0 ? "text-mango-success" : "text-rose-500" }
                                    ].map((m,i) => (
                                      <div key={i}>
                                         <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest opacity-40 mb-1">{m.label}</p>
                                         <p className={`text-sm font-black ${m.color || "text-[#2D1B06]"}`}>{m.val}</p>
                                      </div>
                                    ))}
                                 </div>

                                 <div className="absolute top-10 right-10 opacity-0 group-hover:opacity-100 transition-opacity">
                                    <button 
                                      onClick={(e) => { e.stopPropagation(); if(!inWatchlist) addToWatchlist(stock); }}
                                      className={`p-4 rounded-2xl transition-all shadow-xl ${inWatchlist ? "bg-mango-accent text-[#2D1B06]" : "bg-[#2D1B06] text-white hover:bg-mango-accent hover:text-[#2D1B06]"}`}
                                    >
                                       {inWatchlist ? <Star size={20} className="fill-current" /> : <Plus size={20} />}
                                    </button>
                                 </div>
                              </motion.div>
                            );
                          })}
                       </div>
                    </div>
                 </motion.div>
               )}
            </AnimatePresence>
         </div>
      </div>
    </div>
  );
}