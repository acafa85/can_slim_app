"use client";

import React, { useState, useEffect, useMemo } from "react";
import axios from "axios";
import { 
  TrendingUp, 
  TrendingDown, 
  Globe, 
  ShieldCheck,
  Zap,
  Info,
  Search,
  MapPin,
  Layers,
  ChevronRight,
  Activity
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { StockLogo } from "./StockLogo";
import { motion, AnimatePresence } from "framer-motion";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface ETFData {
  symbol: string;
  name: string;
  image: string;
  price: number;
  change_amount: number;
  change_percent: number;
  volume: number;
  expense_ratio: number | null;
  fees_description: string;
}

interface ETFCategories {
  [category: string]: ETFData[];
}

export function IndicesETFs() {
  const { handleSearch } = useView();
  const { t } = useLanguage();
  const [regions, setRegions] = useState<string[]>([]);
  const [activeRegion, setActiveRegion] = useState<string>("Global & World");
  const [categories, setCategories] = useState<ETFCategories>({});
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");

  // 1. Fetch available regions
  useEffect(() => {
    const fetchRegions = async () => {
      try {
        const res = await axios.get(`${API_URL}/etfs/regions`);
        if (res.data.status === "success") {
          setRegions(res.data.regions);
        }
      } catch (err) {
        console.error("Error fetching ETF regions", err);
      }
    };
    fetchRegions();
  }, []);

  // 2. Fetch ETFs for active region
  useEffect(() => {
    const fetchETFs = async () => {
      if (!activeRegion) return;
      setLoading(true);
      try {
        const response = await axios.get(`${API_URL}/etfs/region/${encodeURIComponent(activeRegion)}`);
        if (response.data.status === "success") {
          setCategories(response.data.categories);
        }
      } catch (err) {
        console.error("Error fetching ETFs:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchETFs();
    const interval = setInterval(fetchETFs, 60000); // 1 min refresh
    return () => clearInterval(interval);
  }, [activeRegion]);

  const filteredCategories = useMemo(() => {
    if (!searchQuery) return categories;
    const lowerQ = searchQuery.toLowerCase();
    const filtered: ETFCategories = {};
    for (const [cat, etfs] of Object.entries(categories)) {
      const matched = etfs.filter(
        e => e.symbol.toLowerCase().includes(lowerQ) || (e.name && e.name.toLowerCase().includes(lowerQ))
      );
      if (matched.length > 0) {
        filtered[cat] = matched;
      }
    }
    return filtered;
  }, [categories, searchQuery]);

  const formatCurrency = (val: number | undefined | null) => {
    if (val === undefined || val === null || val === 0) return "$ —";
    return `$${val.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  const formatPercent = (val: number | undefined | null) => {
    if (val === undefined || val === null || val === 0) return "0.00%";
    return `${val >= 0 ? '+' : ''}${val.toFixed(2)}%`;
  };

  return (
    <div className="p-4 lg:p-8 flex flex-col min-h-screen bg-mango-bg text-mango-primary selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* ─── Hero / Header ─── */}
      <div className="relative rounded-[2rem] bg-gradient-to-b from-mango-card to-mango-bg p-8 lg:p-12 overflow-hidden border border-mango-border shadow-2xl mb-8">
        <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] opacity-[0.03] pointer-events-none mix-blend-screen" />
        <div className="absolute top-0 right-0 w-1/2 h-full bg-gradient-to-l from-mango-accent/10 to-transparent pointer-events-none" />
        <div className="absolute top-0 left-0 w-full h-px bg-gradient-to-r from-transparent via-mango-accent/50 to-transparent" />
        
        <div className="relative z-10 flex flex-col xl:flex-row justify-between items-start xl:items-center gap-8">
          
          <div className="space-y-6 max-w-3xl">
            <div className="inline-flex items-center gap-3 px-3 py-1.5 rounded-md bg-mango-card-elevated border border-mango-border">
              <Globe size={14} className="text-indigo-400" />
              <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-mango-text-muted">
                Institutional Macro Funds
              </span>
              <div className="h-3 w-px bg-white/20 mx-2" />
              <span className="text-[10px] font-mono text-mango-text-muted animate-pulse">INSTITUTIONAL FEED</span>
            </div>
            
            <h1 className="text-4xl lg:text-6xl font-black tracking-tighter text-[#2D1B06] drop-shadow-lg">
              Global <span className="text-transparent bg-clip-text bg-gradient-to-br from-mango-accent to-[#ffd700]">Indices & ETFs.</span>
            </h1>
            
            <p className="text-sm lg:text-base text-slate-400 max-w-xl font-medium leading-relaxed">
              Explora liquidez institucional, expense ratios y performance a nivel global. Selecciona la región objetivo para auditar fondos indexados líderes.
            </p>
          </div>

          <div className="flex flex-col gap-4 w-full xl:w-auto">
             <div className="relative w-full xl:w-80">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
                <input 
                  type="text" 
                  placeholder="Search funds or tickers..." 
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-mango-card border border-mango-border rounded-2xl py-4 pl-12 pr-4 text-sm font-medium text-mango-primary placeholder-slate-500 focus:outline-none focus:border-mango-accent/50 focus:ring-1 focus:ring-mango-accent/50 transition-all"
                />
             </div>
             <div className="bg-mango-card p-4 rounded-2xl border border-mango-border flex items-center justify-between">
                <div className="flex items-center gap-3">
                   <ShieldCheck size={16} className="text-mango-success" />
                   <p className="text-xs font-medium text-slate-300">Tiingo Institution Feeds</p>
                </div>
                <div className="flex items-center gap-2">
                   <Zap size={14} className="text-mango-accent" />
                   <p className="text-xs font-mono text-slate-400">Bulk Optimized</p>
                </div>
             </div>
          </div>

        </div>
      </div>

      {/* ─── Layout: Sidebar (Regions) + Main Content (ETFs) ─── */}
      <div className="flex flex-col lg:flex-row gap-8">
        
        {/* Regions Sidebar */}
        <div className="lg:w-72 shrink-0">
           <div className="bg-mango-card border border-mango-border rounded-[2rem] p-4 sticky top-6">
              <div className="px-4 py-3 mb-2 flex items-center gap-3">
                 <MapPin size={16} className="text-mango-accent" />
                 <h3 className="text-sm font-black text-mango-primary uppercase tracking-widest">Macro Regions</h3>
              </div>
              
              <div className="space-y-1 flex flex-row lg:flex-col overflow-x-auto lg:overflow-visible pb-4 lg:pb-0 custom-scrollbar">
                 {regions.length === 0 ? (
                   Array.from({length: 5}).map((_, i) => (
                     <div key={i} className="h-12 bg-mango-card-elevated/50 rounded-xl animate-pulse min-w-[140px] lg:min-w-0 shrink-0" />
                   ))
                 ) : (
                   regions.map((reg) => {
                     const isActive = activeRegion === reg;
                     return (
                       <button
                         key={reg}
                         onClick={() => setActiveRegion(reg)}
                         className={`w-full text-left px-5 py-4 rounded-xl font-bold text-sm transition-all flex items-center justify-between group min-w-[160px] lg:min-w-0 shrink-0 ${
                           isActive 
                             ? "bg-mango-accent text-mango-primary shadow-lg shadow-mango-accent/10" 
                             : "text-slate-400 hover:bg-mango-card-elevated/50 hover:text-mango-primary"
                         }`}
                       >
                          <span>{reg}</span>
                          <ChevronRight size={16} className={`transition-transform ${isActive ? "opacity-100" : "opacity-0 group-hover:opacity-50 -translate-x-2 group-hover:translate-x-0"}`} />
                       </button>
                     );
                   })
                 )}
              </div>
           </div>
        </div>

        {/* Main Content */}
        <div className="flex-1 min-w-0">
           {loading ? (
             <div className="h-[500px] flex flex-col items-center justify-center border border-mango-border rounded-[2rem] bg-mango-card/50">
               <div className="relative w-16 h-16 mb-6">
                 <div className="absolute inset-0 rounded-full border-t-2 border-mango-accent animate-spin" />
                 <Globe className="absolute inset-0 m-auto text-mango-accent/50 animate-pulse" size={24} />
               </div>
               <p className="text-sm font-mono text-slate-500 uppercase tracking-widest">Scanning {activeRegion} Universe...</p>
             </div>
           ) : Object.keys(filteredCategories).length === 0 ? (
             <div className="h-[400px] flex flex-col items-center justify-center border border-mango-border rounded-[2rem] bg-mango-card/50 text-slate-500">
               <Search size={32} className="mb-4 opacity-50" />
               <p>No funds found matching your criteria in {activeRegion}.</p>
             </div>
           ) : (
             <div className="space-y-10">
               <AnimatePresence mode="popLayout">
                 {Object.entries(filteredCategories).map(([category, etfs], idx) => (
                   <motion.div 
                     initial={{ opacity: 0, y: 20 }}
                     animate={{ opacity: 1, y: 0 }}
                     exit={{ opacity: 0, scale: 0.95 }}
                     transition={{ duration: 0.4, delay: idx * 0.1 }}
                     key={category} 
                     className="space-y-6"
                   >
                     {/* Category Header */}
                     <div className="flex items-center gap-4 px-2">
                        <div className="p-2 bg-mango-card rounded-lg border border-mango-border">
                           <Layers size={16} className="text-indigo-400" />
                        </div>
                        <h2 className="text-2xl font-black tracking-tight text-[#2D1B06]">{category}</h2>
                        <div className="h-px bg-[#FF8C00]/8 flex-1 ml-4" />
                        <span className="text-[10px] font-mono text-slate-500 uppercase tracking-widest bg-mango-card px-3 py-1 rounded-full border border-mango-border">
                           {etfs.length} Assets
                        </span>
                     </div>

                     {/* ETFs Grid */}
                     <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                        {etfs.map((etf, i) => (
                          <motion.div 
                            initial={{ opacity: 0, scale: 0.95 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: (idx * 0.1) + (i * 0.05) }}
                            key={etf.symbol}
                            onClick={() => handleSearch(etf.symbol)}
                            className="group bg-mango-card rounded-[1.5rem] border border-mango-border p-6 hover:border-mango-accent/30 hover:bg-mango-card-elevated transition-all cursor-pointer relative overflow-hidden flex flex-col h-full"
                          >
                            {/* Trend background hint */}
                            <div className="absolute -top-6 -right-6 opacity-[0.02] group-hover:opacity-[0.05] transition-opacity duration-700 pointer-events-none">
                                {etf.change_percent >= 0 ? <TrendingUp size={150} /> : <TrendingDown size={150} />}
                            </div>

                            <div className="flex justify-between items-start mb-6 relative z-10">
                               <div className="flex items-center gap-4">
                                  <div className="w-12 h-12 rounded-xl bg-[#FF8C00]/8 border border-mango-border flex items-center justify-center p-2 shadow-inner group-hover:ring-1 ring-mango-accent/50 transition-all">
                                     <StockLogo symbol={etf.symbol} src={etf.image} size="medium" />
                                  </div>
                                  <div>
                                     <h3 className="text-xl font-black tracking-tight text-[#2D1B06] group-hover:text-mango-accent transition-colors">{etf.symbol}</h3>
                                     <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest truncate max-w-[140px]">{etf.name || "ETF Fund"}</p>
                                  </div>
                               </div>
                               <div className={`px-2 py-1 rounded-md border text-xs font-mono font-bold ${
                                  etf.change_percent >= 0 
                                  ? "bg-mango-success/10 border-mango-success/20 text-mango-success" 
                                  : "bg-mango-error/10 border-mango-error/20 text-mango-error"
                               }`}>
                                  {formatPercent(etf.change_percent)}
                               </div>
                            </div>

                            <div className="mb-6 relative z-10">
                               <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1">Last Market Price</p>
                               <p className="text-3xl font-mono font-black text-mango-primary tracking-tighter">
                                  {formatCurrency(etf.price)}
                               </p>
                            </div>

                            {/* Bottom Stats */}
                            <div className="grid grid-cols-2 gap-3 mt-auto pt-4 border-t border-mango-border relative z-10">
                               <div className="bg-[#FF8C00]/5 rounded-xl p-3 group-hover:bg-[#FF8C00]/8 transition-colors">
                                  <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest mb-1 flex items-center gap-1.5">
                                     <Info size={10} className="text-indigo-400" /> Expense Ratio
                                  </p>
                                  <p className="text-xs font-mono font-bold text-slate-300">
                                     {etf.expense_ratio !== null ? `${etf.expense_ratio.toFixed(2)}%` : "0.05% (Est.)"}
                                  </p>
                               </div>
                               <div className="bg-[#FF8C00]/5 rounded-xl p-3 group-hover:bg-[#FF8C00]/8 transition-colors">
                                  <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest mb-1 flex items-center gap-1.5">
                                     <Activity size={10} className="text-mango-accent" /> Volume
                                  </p>
                                  <p className="text-xs font-mono font-bold text-slate-300">
                                     {etf.volume > 0 ? `${(etf.volume / 1e6).toFixed(1)}M` : "High"}
                                  </p>
                               </div>
                            </div>

                            <div className="absolute bottom-0 left-0 w-0 h-1 bg-gradient-to-r from-mango-accent to-indigo-500 group-hover:w-full transition-all duration-700" />
                          </motion.div>
                        ))}
                     </div>
                   </motion.div>
                 ))}
               </AnimatePresence>
             </div>
           )}
        </div>

      </div>
    </div>
  );
}
