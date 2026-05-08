"use client";

import React, { useState, useEffect, useCallback, useMemo } from "react";
import { 
  Gem, Search, RefreshCcw, TrendingUp, TrendingDown, 
  Target, Zap, Activity, Globe, ShieldCheck, 
  ArrowUpRight, BarChart3, Binary, LayoutGrid,
  Filter, ChevronDown, Rocket, Timer
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { apiClient } from "@/lib/apiClient";
import { useToast } from "@/context/ToastContext";
import { StockLogo } from "./StockLogo";
import { motion, AnimatePresence } from "framer-motion";

interface GemaResult {
  symbol: string;
  is_gem: boolean;
  setup_type: string;
  setup_description: string;
  final_score: number;
  pkscreener_score: number;
  canslim_score: number;
  recommendation: string;
  entry_strategy: string;
  stop_loss: string;
  target: string;
  summary: string;
  consolidation: {
    range_pct: number;
    consolidation_strength: string;
  };
  breakout: {
    volume_ratio: number;
    pct_above_bo: number;
  };
  patterns: {
    pattern_string: string;
  };
}

interface Universe {
  id: string;
  name: string;
  description: string;
}

export function GemaTerminal() {
  const { handleSearch } = useView();
  const { showToast } = useToast();
  const { language, t } = useLanguage();

  const [universes, setUniverses] = useState<Universe[]>([]);
  const [selectedUniverse, setSelectedUniverse] = useState<string>("SP500");
  const [data, setData] = useState<GemaResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [scanning, setScanning] = useState(false);
  
  const [minPrice, setMinPrice] = useState<number>(10);
  const [minMarketCap, setMinMarketCap] = useState<number>(500000000);

  const fetchUniverses = useCallback(async () => {
    try {
      const resp = await apiClient.get<Universe[]>("/gema/universes");
      setUniverses(resp.data || []);
      if (resp.data && resp.data.length > 0 && !selectedUniverse) {
        setSelectedUniverse(resp.data[0].id);
      }
    } catch (err) {
      console.error("Error fetching universes:", err);
    }
  }, [selectedUniverse]);

  useEffect(() => {
    fetchUniverses();
  }, [fetchUniverses]);

  const runScreener = useCallback(async () => {
    if (!selectedUniverse) return;
    
    setLoading(true);
    setScanning(true);
    try {
      const resp = await apiClient.get<{results: GemaResult[]}>(
        `/gema/screen/${selectedUniverse}?min_price=${minPrice}&min_market_cap=${minMarketCap}`
      );
      setData(resp.data?.results || []);
      showToast("success", t('toast_gema_scan_complete'));
    } catch (err: any) {
      showToast("error", err.message || t('toast_gema_error'));
    } finally {
      setLoading(false);
      setScanning(false);
    }
  }, [selectedUniverse, minPrice, minMarketCap, language, showToast]);

  useEffect(() => {
    runScreener();
  }, [selectedUniverse]);

  const filteredData = useMemo(() => {
    return data.sort((a, b) => b.final_score - a.final_score);
  }, [data]);

  return (
    <div className="flex flex-col h-full bg-[#FFFAF5] text-[#2D1B06] overflow-hidden selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* --- Gema Hero Header --- */}
      <div className="relative px-8 pt-10 pb-16 bg-[#FFF3E0] border-b border-[#FF8C00]/10 overflow-hidden">
        <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-mango-accent/5 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        
        <div className="relative z-10 flex flex-col xl:flex-row justify-between items-start xl:items-end gap-10">
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-3">
              <div className="inline-flex items-center gap-2.5 px-3 py-1.5 rounded-full bg-mango-accent/10 border border-mango-accent/20">
                <Gem size={14} className="text-mango-accent" />
                <span className="text-[10px] font-black uppercase tracking-[0.3em] text-mango-accent">
                  {t('gema_title')}
                </span>
              </div>
              <div className="px-3 py-1.5 rounded-full bg-[#FF8C00]/5 border border-[#FF8C00]/15 flex items-center gap-2">
                <Binary size={10} className="text-purple-400" />
                <span className="text-[10px] font-bold text-purple-400 uppercase tracking-widest">ADVANCED BREAKOUT DETECTION</span>
              </div>
            </div>
            
            <h1 className="text-5xl lg:text-7xl font-black tracking-tighter text-[#2D1B06]">
              Market <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#FF8C00] via-[#FFD700] to-[#FF8C00] animate-gradient-x">Gems</span>.
            </h1>
            
            <p className="text-lg text-[#8B6914] max-w-3xl font-medium leading-relaxed">
              {language === 'es' 
                ? "Screener avanzado de breakouts y consolidaciones basado en la metodología PKScreener. Encuentra 'La Gema' del mercado analizando volumen, patrones y momentum."
                : "Advanced breakout and consolidation screener based on PKScreener methodology. Find 'The Gem' of the market by analyzing volume, patterns, and momentum."}
            </p>
          </div>

          <div className="flex gap-6 w-full xl:w-auto">
            <div className="bg-[#FF8C00]/3 backdrop-blur-3xl border border-[#FF8C00]/10 rounded-[2.5rem] p-8 flex items-center gap-12 shadow-3xl">
              <div>
                <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-2 flex items-center gap-2">
                    <LayoutGrid size={14} /> Universe
                </p>
                <div className="relative">
                  <select 
                    value={selectedUniverse}
                    onChange={(e) => setSelectedUniverse(e.target.value)}
                    className="bg-transparent border-none text-2xl font-black text-[#2D1B06] outline-none cursor-pointer appearance-none pr-8"
                  >
                    {universes.map(u => (
                      <option key={u.id} value={u.id} className="bg-[#FFFAF5] text-[#2D1B06]">{u.name}</option>
                    ))}
                  </select>
                  <ChevronDown size={18} className="absolute right-0 top-1/2 -translate-y-1/2 text-mango-accent pointer-events-none" />
                </div>
              </div>
              <div className="w-px h-12 bg-[#FF8C00]/8" />
              <div>
                <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-2 flex items-center gap-2">
                    <Target size={14} /> Top Score
                </p>
                <div className="text-3xl font-mono font-black text-mango-accent">
                  {filteredData.length > 0 ? filteredData[0].final_score : "0"}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* --- Main Content --- */}
      <div className="flex-1 px-8 -mt-10 mb-10 min-h-0 flex flex-col relative z-20">
         <div className="flex-1 bg-[#FFF3E0] rounded-[3.5rem] border border-[#FF8C00]/15 shadow-[0_40px_100px_rgba(0,0,0,0.6)] overflow-hidden relative flex flex-col">
            
            {/* Header / Controls */}
            <div className="px-10 py-8 border-b border-[#FF8C00]/10 bg-[#FF8C00]/8 flex justify-between items-center">
              <div className="flex items-center gap-8">
                <div className="space-y-1">
                  <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-[0.4em]">Current Scan</p>
                  <h3 className="text-xl font-black text-[#2D1B06] tracking-tight flex items-center gap-3">
                    {universes.find(u => u.id === selectedUniverse)?.name || selectedUniverse}
                    {scanning && <RefreshCcw size={16} className="animate-spin text-mango-accent" />}
                  </h3>
                </div>
              </div>

              <div className="flex items-center gap-4">
                 <button 
                  onClick={runScreener}
                  disabled={loading}
                  className="px-8 py-3.5 bg-mango-accent text-mango-primary rounded-2xl text-[11px] font-black uppercase tracking-[0.2em] transition-all hover:scale-105 active:scale-95 disabled:opacity-50 flex items-center gap-3 shadow-lg shadow-mango-accent/20"
                 >
                   <Rocket size={16} />
                   {loading ? (language === 'es' ? "ESCANEO..." : "SCANNING...") : (language === 'es' ? "RE-ESCANEAR" : "RE-SCAN")}
                 </button>
              </div>
            </div>

            {loading ? (
              <div className="flex-1 flex flex-col items-center justify-center space-y-8">
                 <div className="relative w-32 h-32 scale-125">
                    <div className="absolute inset-0 rounded-full border-b-2 border-mango-accent animate-spin" />
                    <div className="absolute inset-4 rounded-full border-t-2 border-blue-500 animate-spin-slow" />
                    <div className="absolute inset-0 flex items-center justify-center">
                       <Gem size={40} className="text-mango-accent/50 animate-pulse" />
                    </div>
                 </div>
                 <div className="text-center space-y-3">
                    <h2 className="text-2xl font-black text-[#2D1B06] uppercase tracking-[0.5em]">Searching for Gems</h2>
                    <p className="text-[10px] font-bold text-[#8B6914] uppercase tracking-[0.3em] animate-pulse">Analyzing Pattern Structures & Volume Flows...</p>
                 </div>
              </div>
            ) : data.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center p-12 text-center">
                <div className="w-20 h-20 rounded-3xl bg-[#FF8C00]/5 flex items-center justify-center mb-6 border border-[#FF8C00]/15">
                  <Search size={32} className="text-[#8B6914]" />
                </div>
                <h3 className="text-2xl font-black text-[#2D1B06] mb-2 uppercase tracking-tighter">No Gems Found</h3>
                <p className="text-[#8B6914] max-w-md font-medium">Try adjusting your filters or selecting a different market universe to scan.</p>
              </div>
            ) : (
              <div className="flex-1 overflow-auto custom-scrollbar p-8">
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                  {filteredData.map((gem, idx) => (
                    <motion.div
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: idx * 0.05 }}
                      key={gem.symbol}
                      onClick={() => handleSearch(gem.symbol)}
                      className="bg-[#FF8C00]/3 border border-[#FF8C00]/10 rounded-[2.5rem] p-8 hover:bg-white/[0.04] hover:border-mango-accent/30 transition-all cursor-pointer group relative overflow-hidden"
                    >
                      {/* Score Badge */}
                      <div className="absolute top-8 right-8 flex flex-col items-end">
                        <div className="text-4xl font-mono font-black text-[#2D1B06] tracking-tighter group-hover:text-mango-accent transition-colors">
                          {gem.final_score}
                        </div>
                        <div className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest">Gem Score</div>
                      </div>

                      <div className="flex items-center gap-6 mb-8">
                        <div className="w-16 h-16 bg-white rounded-2xl p-2.5 shadow-2xl group-hover:rotate-6 transition-transform flex-shrink-0">
                          <StockLogo symbol={gem.symbol} size="medium" />
                        </div>
                        <div>
                          <h4 className="text-3xl font-black text-[#2D1B06] tracking-tighter">{gem.symbol}</h4>
                          <div className="flex items-center gap-2 mt-1">
                            <span className={`text-[10px] font-black px-2 py-0.5 rounded-lg border uppercase tracking-widest
                              ${gem.setup_type === 'BREAKOUT' ? 'bg-mango-success/10 border-mango-success/20 text-mango-success' : 'bg-blue-500/10 border-blue-500/20 text-blue-400'}
                            `}>
                              {gem.setup_type}
                            </span>
                            {gem.is_gem && <span className="bg-mango-accent/10 border border-mango-accent/20 text-mango-accent text-[10px] font-black px-2 py-0.5 rounded-lg uppercase tracking-widest">💎 GEMA</span>}
                          </div>
                        </div>
                      </div>

                      <div className="space-y-4 mb-8">
                        <p className="text-[11px] text-[#A07820] font-bold leading-relaxed line-clamp-2">
                          {gem.summary}
                        </p>
                        
                        <div className="grid grid-cols-2 gap-4">
                          <div className="bg-[#FF8C00]/5 rounded-2xl p-4 border border-[#FF8C00]/10">
                            <p className="text-[8px] font-black text-[#8B6914] uppercase tracking-widest mb-1 flex items-center gap-1.5">
                              <Timer size={10} /> {language === 'es' ? 'Rango Consol.' : 'Consol. Range'}
                            </p>
                            <p className="text-sm font-mono font-black text-[#2D1B06]">{gem.consolidation.range_pct}%</p>
                          </div>
                          <div className="bg-[#FF8C00]/5 rounded-2xl p-4 border border-[#FF8C00]/10">
                            <p className="text-[8px] font-black text-[#8B6914] uppercase tracking-widest mb-1 flex items-center gap-1.5">
                              <Activity size={10} /> Vol. Ratio
                            </p>
                            <p className="text-sm font-mono font-black text-[#2D1B06]">{gem.breakout.volume_ratio}x</p>
                          </div>
                        </div>
                      </div>

                      <div className="pt-6 border-t border-[#FF8C00]/10 flex justify-between items-center">
                        <div className="space-y-1">
                          <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Action Strategy</p>
                          <p className="text-xs font-black text-mango-accent uppercase tracking-tight">{gem.recommendation.split(' - ')[0]}</p>
                        </div>
                        <div className="w-10 h-10 rounded-xl bg-[#FF8C00]/5 flex items-center justify-center text-[#8B6914] group-hover:text-[#2D1B06] group-hover:bg-mango-accent group-hover:text-mango-primary transition-all">
                          <ArrowUpRight size={20} />
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </div>
              </div>
            )}

            {/* Matrix Footer */}
            <div className="p-10 bg-[#FFF3E0] border-t border-[#FF8C00]/10 flex justify-between items-center">
               <div className="flex gap-12">
                  <div className="space-y-1">
                     <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Analyzer Protocol</p>
                     <div className="flex items-center gap-2">
                        <div className="w-1.5 h-1.5 rounded-full bg-mango-accent animate-pulse shadow-[0_0_8px_rgba(255,140,0,0.6)]" />
                        <span className="text-[10px] font-black text-[#2D1B06] uppercase tracking-widest">PKScreener L7 Matrix</span>
                     </div>
                  </div>
                  <div className="space-y-1">
                     <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Scan Status</p>
                     <span className="text-[10px] font-black text-[#2D1B06] uppercase tracking-widest">{scanning ? "Processing Stream..." : "Idle / Monitoring"}</span>
                  </div>
               </div>
               
               <div className="hidden lg:flex items-center gap-5">
                  <div className="text-right">
                    <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Results Density</p>
                    <p className="text-xs font-black text-[#2D1B06] tracking-tighter">{data.length} Assets Analyzed</p>
                  </div>
               </div>
            </div>
         </div>
      </div>
    </div>
  );
}
