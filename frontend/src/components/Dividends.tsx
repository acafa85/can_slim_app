"use client";

import React, { useState, useEffect, useMemo } from "react";
import axios from "axios";
import { 
  Banknote, Calendar as CalendarIcon, ShieldCheck, Zap,
  Search, ChevronRight, Clock, LayoutGrid, List as ListIcon,
  Download, AlertCircle, Sparkles, TrendingUp, BadgeDollarSign
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";
import { StockLogo } from "./StockLogo";
import { motion, AnimatePresence } from "framer-motion";
import { ResponsiveContainer, AreaChart, Area, Tooltip, XAxis } from "recharts";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface DividendData {
  ticker: string;
  name: string;
  image: string;
  exDate: string;
  paymentDate: string;
  amount: number;
  yield?: number;
  dividendYield?: number;
  sector?: string;
  safety_score?: number;
  growth_5y?: number;
  consistency_years?: number;
  annual_history?: { year: string; amount: number }[];
}

export function Dividends() {
  const { handleSearch } = useView();
  const { t } = useLanguage();
  const { showToast } = useToast();
  const [dividends, setDividends] = useState<DividendData[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState<"all" | "high-yield" | "growth" | "aristocrats" | "safe">("all");
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");

  const fetchData = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_URL}/dividends/calendar`);
      if (response.data.status === "success") {
        setDividends(response.data.data || []);
      }
    } catch (err) {
      console.error("Error fetching dividends:", err);
      showToast("error", "Error connecting to Dividend Nexus");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const filteredDividends = useMemo(() => {
    let result = dividends.filter(d => 
      d.ticker.toLowerCase().includes(searchQuery.toLowerCase()) || 
      d.name.toLowerCase().includes(searchQuery.toLowerCase())
    );

    if (activeFilter === "high-yield") {
      result = result.filter(d => (d.dividendYield || d.yield || 0) > 0.04);
    } else if (activeFilter === "growth") {
      result = result.filter(d => (d.growth_5y || 0) > 8);
    } else if (activeFilter === "aristocrats") {
      result = result.filter(d => (d.consistency_years || 0) >= 20);
    } else if (activeFilter === "safe") {
      result = result.filter(d => (d.safety_score || 0) >= 75);
    }

    return result;
  }, [dividends, searchQuery, activeFilter]);

  const stats = useMemo(() => {
    const avgYield = dividends.reduce((acc, curr) => acc + (curr.dividendYield || curr.yield || 0), 0) / (dividends.length || 1);
    const topSafety = dividends.filter(d => (d.safety_score || 0) >= 75).length;
    return { avgYield, topSafety };
  }, [dividends]);

  const formatCurrency = (val: number) => `$${val.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 })}`;
  const formatPercent = (val: number | undefined) => val ? `${(val * 100).toFixed(2)}%` : "0.00%";
  const formatGrowth = (val: number | undefined) => val ? `${val.toFixed(1)}%` : "0.0%";

  const getSafetyColor = (score: number | undefined) => {
    if (!score) return "text-[#8B6914] drop-shadow-[0_0_8px_rgba(139,105,20,0.5)]";
    if (score >= 75) return "text-[#00F0FF] drop-shadow-[0_0_8px_rgba(0,240,255,0.5)]";
    if (score >= 50) return "text-amber-400 drop-shadow-[0_0_8px_rgba(251,191,36,0.5)]";
    return "text-red-500 drop-shadow-[0_0_8px_rgba(239,68,68,0.5)]";
  };

  if (loading && dividends.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[80vh] gap-8 bg-transparent">
        <div className="relative">
           <motion.div 
            animate={{ rotate: 360 }}
            transition={{ duration: 3, repeat: Infinity, ease: "linear" }}
            className="w-40 h-40 border-[1px] border-white/5 border-t-mango-accent rounded-full shadow-[0_0_50px_rgba(255,140,0,0.2)]" 
           />
           <div className="absolute inset-0 flex items-center justify-center">
             <Banknote size={48} className="text-mango-accent animate-pulse" />
           </div>
           <div className="absolute -inset-10 bg-mango-accent/10 blur-[80px] rounded-full pointer-events-none" />
        </div>
        <div className="text-center space-y-3 relative z-10">
            <h2 className="text-2xl font-black text-white uppercase tracking-[0.4em] drop-shadow-[0_0_10px_rgba(255,255,255,0.3)]">Initializing Vault</h2>
            <p className="text-mango-accent/80 font-bold text-xs uppercase tracking-[0.3em] animate-pulse">Synchronizing Global Yield Curves</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-4 lg:p-8 space-y-8 min-h-screen bg-transparent text-white font-sans selection:bg-mango-accent selection:text-[#090A0F]">
      
      {/* HEADER SECTION - GAINIFY STYLE */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative rounded-[2rem] bg-[#0B0D14]/80 backdrop-blur-2xl p-8 lg:p-10 overflow-hidden border border-white/10 shadow-[0_30px_100px_rgba(0,0,0,0.8)]"
      >
        <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-gradient-to-br from-mango-accent/10 via-[#00F0FF]/5 to-transparent blur-[120px] rounded-full -translate-y-1/2 translate-x-1/4 pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-purple-500/5 blur-[100px] rounded-full translate-y-1/2 -translate-x-1/4 pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-center gap-10">
          <div className="space-y-6 max-w-2xl">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center gap-3 px-4 py-1.5 rounded-full bg-mango-accent/10 border border-mango-accent/20 shadow-[0_0_20px_rgba(255,140,0,0.15)]">
                <div className="w-2 h-2 rounded-full bg-mango-accent animate-pulse shadow-[0_0_10px_rgba(255,140,0,0.8)]" />
                <span className="text-[10px] font-black uppercase tracking-[0.3em] text-mango-accent">Quantum Income</span>
              </div>
              <div className="px-4 py-1.5 rounded-full bg-white/5 border border-white/10 flex items-center gap-2">
                <Clock size={12} className="text-[#00F0FF]" />
                <span className="text-[10px] font-bold text-[#00F0FF] uppercase tracking-widest">Real-Time Sync</span>
              </div>
            </div>
            
            <h1 className="text-5xl lg:text-7xl font-black tracking-tighter text-white leading-tight">
              Dividend <span className="text-transparent bg-clip-text bg-gradient-to-r from-mango-accent via-[#FFD700] to-mango-accent drop-shadow-[0_0_25px_rgba(255,140,0,0.4)]">Nexus</span>.
            </h1>
            
            <p className="text-sm text-gray-400 font-bold tracking-widest leading-relaxed uppercase">
              Predictive payout modeling. Institutional-grade yield mapping across global equity markets powered by deep intelligence.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-4 w-full lg:w-auto">
             <div className="bg-white/[0.02] p-6 rounded-3xl border border-white/10 shadow-[inset_0_0_30px_rgba(0,0,0,0.5)] group hover:border-mango-accent/40 hover:bg-white/[0.04] transition-all duration-500 w-full sm:w-48">
                <div className="flex items-center justify-between mb-4">
                   <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.2em]">Avg Yield</p>
                   <TrendingUp size={16} className="text-mango-accent group-hover:scale-110 transition-transform" />
                </div>
                <p className="text-4xl font-mono font-black text-white tracking-tighter drop-shadow-[0_0_15px_rgba(255,255,255,0.2)]">
                  {formatPercent(stats.avgYield)}
                </p>
                <div className="mt-4 h-1.5 w-full bg-white/5 rounded-full overflow-hidden">
                  <motion.div initial={{ width: 0 }} animate={{ width: "65%" }} className="h-full bg-gradient-to-r from-mango-accent/50 to-mango-accent shadow-[0_0_15px_rgba(255,140,0,1)]" />
                </div>
             </div>
             
             <div className="bg-white/[0.02] p-6 rounded-3xl border border-white/10 shadow-[inset_0_0_30px_rgba(0,0,0,0.5)] group hover:border-[#00F0FF]/40 hover:bg-white/[0.04] transition-all duration-500 w-full sm:w-48">
                <div className="flex items-center justify-between mb-4">
                   <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.2em]">High Safety</p>
                   <ShieldCheck size={16} className="text-[#00F0FF] group-hover:scale-110 transition-transform" />
                </div>
                <div className="flex items-baseline gap-2">
                  <p className="text-4xl font-mono font-black text-white tracking-tighter drop-shadow-[0_0_15px_rgba(255,255,255,0.2)]">
                    {stats.topSafety}
                  </p>
                  <span className="text-xs font-black text-gray-500 uppercase tracking-widest">Assets</span>
                </div>
                <p className="text-[10px] font-black text-[#00F0FF] uppercase tracking-widest mt-4 drop-shadow-[0_0_5px_rgba(0,240,255,0.5)]">Tier 1 Quality</p>
             </div>
          </div>
        </div>
      </motion.div>

      {/* FILTER BAR - GAINIFY STYLE */}
      <div className="flex flex-col lg:flex-row gap-6 items-center justify-between">
          <div className="flex flex-wrap items-center gap-2 p-2 bg-[#0B0D14]/80 backdrop-blur-xl rounded-[2rem] border border-white/10 shadow-[0_10px_40px_rgba(0,0,0,0.5)] w-full lg:w-auto overflow-x-auto no-scrollbar">
              {[
                { id: "all", label: "All Events", icon: <LayoutGrid size={14} /> },
                { id: "safe", label: "High Safety", icon: <ShieldCheck size={14} /> },
                { id: "high-yield", label: "High Yield", icon: <TrendingUp size={14} /> },
                { id: "growth", label: "Growth Flux", icon: <Zap size={14} /> },
                { id: "aristocrats", label: "Aristocrats", icon: <BadgeDollarSign size={14} /> }
              ].map(f => (
                <button
                  key={f.id}
                  onClick={() => setActiveFilter(f.id as typeof activeFilter)}
                  className={`flex items-center gap-2.5 px-6 py-3.5 rounded-[1.5rem] transition-all text-[11px] font-black uppercase tracking-widest shrink-0 ${
                    activeFilter === f.id 
                    ? "bg-gradient-to-r from-mango-accent/20 to-mango-accent/5 text-white shadow-[inset_0_0_20px_rgba(255,140,0,0.2)] border border-mango-accent/30" 
                    : "text-gray-500 hover:text-white hover:bg-white/[0.05] border border-transparent"
                  }`}
                >
                  {f.icon} {f.label}
                </button>
              ))}
          </div>

          <div className="flex items-center gap-4 w-full lg:w-auto">
            <div className="relative flex-1 lg:w-[350px] group">
                <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-mango-accent transition-colors" size={18} />
                <input 
                  type="text"
                  placeholder="FILTER TICKER OR NAME..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-[#0B0D14]/80 backdrop-blur-xl border border-white/10 rounded-[2rem] py-4 pl-16 pr-6 text-[11px] font-black uppercase tracking-[0.2em] text-white focus:outline-none focus:border-mango-accent/50 focus:bg-white/[0.05] transition-all placeholder:text-gray-600 shadow-[inset_0_0_20px_rgba(0,0,0,0.5)]"
                />
            </div>
            <div className="flex bg-[#0B0D14]/80 backdrop-blur-xl p-1.5 rounded-[2rem] border border-white/10 shadow-[inset_0_0_20px_rgba(0,0,0,0.5)] hidden sm:flex">
                <button onClick={() => setViewMode("grid")} className={`p-3 rounded-3xl transition-all ${viewMode === "grid" ? "bg-white/10 text-white shadow-md" : "text-gray-600 hover:text-white"}`}>
                  <LayoutGrid size={18} />
                </button>
                <button onClick={() => setViewMode("list")} className={`p-3 rounded-3xl transition-all ${viewMode === "list" ? "bg-white/10 text-white shadow-md" : "text-gray-600 hover:text-white"}`}>
                  <ListIcon size={18} />
                </button>
            </div>
          </div>
      </div>

      {/* MAIN GRID - PREMIUM GLASS BENTO */}
      <main className="flex-1">
          {filteredDividends.length === 0 ? (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex flex-col items-center justify-center py-40 bg-[#0B0D14]/40 backdrop-blur-xl rounded-[3rem] border border-dashed border-white/10 space-y-6">
                <AlertCircle size={64} className="text-gray-600/50" />
                <div className="text-center">
                  <h3 className="text-2xl font-black text-white uppercase tracking-[0.3em]">No Assets Match</h3>
                  <p className="text-xs font-bold text-gray-500 mt-3 uppercase tracking-[0.2em]">Adjust filters to expand neural scan</p>
                </div>
            </motion.div>
          ) : (
            <div className={viewMode === "grid" 
              ? "grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-6" 
              : "flex flex-col gap-4"
            }>
              <AnimatePresence mode="popLayout">
                {filteredDividends.map((div, i) => (
                  <motion.div
                    layout
                    initial={{ opacity: 0, y: 30 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.95 }}
                    transition={{ duration: 0.5, delay: i * 0.05, ease: "easeOut" }}
                    key={`${div.ticker}-${div.exDate}`}
                    onClick={() => handleSearch(div.ticker)}
                    className={`
                      group relative cursor-pointer overflow-hidden transition-all duration-500
                      ${viewMode === "grid" 
                        ? "bg-[#0B0D14]/80 backdrop-blur-2xl rounded-[2.5rem] border border-white/5 hover:border-mango-accent/40 p-1 hover:-translate-y-2 shadow-[0_20px_50px_rgba(0,0,0,0.5)] hover:shadow-[0_30px_60px_rgba(255,140,0,0.15)]" 
                        : "bg-[#0B0D14]/80 backdrop-blur-2xl rounded-[2rem] border border-white/5 p-6 flex flex-row items-center justify-between hover:border-mango-accent/30 hover:bg-white/[0.03] shadow-[0_10px_30px_rgba(0,0,0,0.5)]"}
                    `}
                  >
                    {/* Inner Content Wrapper for Grid (creates the bezel effect) */}
                    {viewMode === "grid" && (
                      <div className="bg-[#12141C] h-full rounded-[2.3rem] p-7 relative z-10 flex flex-col gap-6 overflow-hidden">
                        {/* Glow Effects */}
                        <div className="absolute top-0 right-0 w-40 h-40 bg-mango-accent/20 blur-[60px] opacity-0 group-hover:opacity-100 transition-opacity duration-700 pointer-events-none" />
                        <div className="absolute bottom-0 left-0 w-32 h-32 bg-[#00F0FF]/10 blur-[50px] opacity-0 group-hover:opacity-100 transition-opacity duration-700 pointer-events-none" />

                        {/* Card Header */}
                        <div className="flex justify-between items-start z-10 relative">
                            <div className="flex items-center gap-4">
                                <div className="w-14 h-14 bg-[#0B0D14] border border-white/10 rounded-[1.2rem] p-2.5 shadow-[inset_0_0_20px_rgba(255,255,255,0.02)] group-hover:rotate-12 group-hover:scale-110 transition-all duration-500 flex items-center justify-center">
                                    <StockLogo symbol={div.ticker} src={div.image} size="medium" />
                                </div>
                                <div>
                                    <h3 className="text-2xl font-black tracking-tighter text-white group-hover:text-mango-accent transition-colors drop-shadow-[0_0_10px_rgba(255,255,255,0.1)]">{div.ticker}</h3>
                                    <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.2em] truncate max-w-[120px]">{div.name}</p>
                                </div>
                            </div>
                            <div className="bg-white/5 px-3 py-1.5 rounded-full border border-white/10 backdrop-blur-md">
                                <span className="text-[9px] font-black text-gray-400 uppercase tracking-widest">
                                    {div.sector?.split(' ')[0] || "Corp"}
                                </span>
                            </div>
                        </div>

                        {/* Core Metrics Bento */}
                        <div className="bg-[#0B0D14] p-5 rounded-[1.8rem] border border-white/5 shadow-[inset_0_0_20px_rgba(0,0,0,0.8)] relative z-10 group-hover:border-mango-accent/20 transition-colors">
                            <div className="flex justify-between items-end">
                                <div>
                                    <p className="text-[9px] font-black text-gray-500 uppercase tracking-[0.2em] mb-1.5 flex items-center gap-1.5">
                                      <Banknote size={10} className="text-gray-400" /> Payout
                                    </p>
                                    <p className="text-3xl font-mono font-black text-white tracking-tighter drop-shadow-[0_0_15px_rgba(255,255,255,0.1)]">
                                      {formatCurrency(div.amount)}
                                    </p>
                                </div>
                                <div className="text-right">
                                    <p className="text-[9px] font-black text-gray-500 uppercase tracking-[0.2em] mb-1.5">Yield</p>
                                    <p className="text-2xl font-mono font-black text-mango-success drop-shadow-[0_0_15px_rgba(34,197,94,0.4)]">
                                      {formatPercent(div.dividendYield || div.yield)}
                                    </p>
                                </div>
                            </div>
                        </div>

                        {/* Analysis Row */}
                        <div className="grid grid-cols-2 gap-3 relative z-10">
                            <div className="bg-white/[0.02] p-4 rounded-[1.5rem] border border-white/5 flex flex-col items-start hover:bg-white/[0.04] transition-colors">
                                <div className="flex items-center gap-2 mb-2 w-full">
                                  <ShieldCheck size={12} className={getSafetyColor(div.safety_score)} />
                                  <span className="text-[9px] font-black text-gray-500 uppercase tracking-widest">Safety Score</span>
                                </div>
                                <p className={`text-xl font-mono font-black ${getSafetyColor(div.safety_score)}`}>
                                    {div.safety_score || 0}%
                                </p>
                            </div>
                            <div className="bg-white/[0.02] p-4 rounded-[1.5rem] border border-white/5 flex flex-col items-start hover:bg-white/[0.04] transition-colors">
                                <div className="flex items-center gap-2 mb-2 w-full">
                                  <Zap size={12} className="text-[#00F0FF]" />
                                  <span className="text-[9px] font-black text-gray-500 uppercase tracking-widest">5Y Growth</span>
                                </div>
                                <p className="text-xl font-mono font-black text-white drop-shadow-[0_0_10px_rgba(255,255,255,0.2)]">
                                    {formatGrowth(div.growth_5y)}
                                </p>
                            </div>
                        </div>

                        {/* Micro-Chart */}
                        {div.annual_history && div.annual_history.length > 0 && (
                          <div className="h-16 w-full relative z-10 mt-auto opacity-70 group-hover:opacity-100 transition-opacity">
                              <ResponsiveContainer width="100%" height="100%">
                                  <AreaChart data={div.annual_history}>
                                      <defs>
                                        <linearGradient id={`color-${div.ticker}`} x1="0" y1="0" x2="0" y2="1">
                                          <stop offset="5%" stopColor="#FF8C00" stopOpacity={0.3}/>
                                          <stop offset="95%" stopColor="#FF8C00" stopOpacity={0}/>
                                        </linearGradient>
                                      </defs>
                                      <Tooltip 
                                        contentStyle={{ backgroundColor: '#0B0D14', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px', fontSize: '10px', fontWeight: 'bold' }}
                                        itemStyle={{ color: '#FF8C00' }}
                                        cursor={false}
                                      />
                                      <Area type="monotone" dataKey="amount" stroke="#FF8C00" strokeWidth={2} fillOpacity={1} fill={`url(#color-${div.ticker})`} />
                                  </AreaChart>
                              </ResponsiveContainer>
                          </div>
                        )}

                        {/* Footer Dates */}
                        <div className="mt-auto pt-4 border-t border-white/5 flex justify-between items-center text-[10px] font-black uppercase tracking-widest relative z-10">
                            <div className="flex items-center gap-2">
                                <CalendarIcon size={12} className="text-gray-500" />
                                <span className="text-gray-500">Ex:</span>
                                <span className="text-white drop-shadow-[0_0_5px_rgba(255,255,255,0.3)]">{div.exDate || "TBA"}</span>
                            </div>
                            <div className="flex items-center gap-2 bg-mango-accent/10 px-3 py-1.5 rounded-full border border-mango-accent/20">
                                <Clock size={10} className="text-mango-accent" />
                                <span className="text-mango-accent">Pay: {div.paymentDate || "TBA"}</span>
                            </div>
                        </div>
                      </div>
                    )}

                    {viewMode === "list" && (
                      <div className="flex items-center w-full gap-6">
                        <div className="flex items-center gap-4 w-[25%]">
                            <div className="w-12 h-12 bg-[#0B0D14] rounded-2xl p-2 shadow-[inset_0_0_15px_rgba(255,255,255,0.05)] border border-white/10 flex items-center justify-center">
                                <StockLogo symbol={div.ticker} src={div.image} size="small" />
                            </div>
                            <div>
                                <h4 className="text-xl font-black text-white leading-none">{div.ticker}</h4>
                                <p className="text-[10px] font-black text-gray-500 uppercase tracking-widest mt-1.5 truncate">{div.name}</p>
                            </div>
                        </div>

                        <div className="w-[15%]">
                            <p className="text-[9px] font-black text-gray-600 uppercase tracking-widest mb-1">Amount</p>
                            <p className="text-lg font-mono font-black text-white">{formatCurrency(div.amount)}</p>
                        </div>

                        <div className="w-[15%]">
                            <p className="text-[9px] font-black text-gray-600 uppercase tracking-widest mb-1">Yield</p>
                            <p className="text-lg font-mono font-black text-mango-success drop-shadow-[0_0_10px_rgba(34,197,94,0.3)]">{formatPercent(div.dividendYield || div.yield)}</p>
                        </div>

                        <div className="w-[12%] hidden lg:block">
                            <p className="text-[9px] font-black text-gray-600 uppercase tracking-widest mb-1">Safety</p>
                            <p className={`text-lg font-mono font-black ${getSafetyColor(div.safety_score)}`}>{div.safety_score}%</p>
                        </div>

                        <div className="flex-1 text-right flex items-center justify-end gap-8">
                            <div className="text-left hidden sm:block">
                                <p className="text-[9px] font-black text-gray-600 uppercase tracking-widest mb-1">Ex-Date</p>
                                <p className="text-sm font-black text-white">{div.exDate}</p>
                            </div>
                            <div className="w-10 h-10 rounded-full bg-white/5 flex items-center justify-center group-hover:bg-mango-accent/20 group-hover:border-mango-accent/50 border border-transparent transition-all">
                                <ChevronRight size={18} className="text-gray-500 group-hover:text-mango-accent group-hover:translate-x-0.5 transition-all" />
                            </div>
                        </div>
                      </div>
                    )}
                  </motion.div>
                ))}
              </AnimatePresence>
            </div>
          )}
      </main>

      {/* FOOTER ACTION BAR */}
      <footer className="p-6 lg:p-8 bg-[#0B0D14]/90 backdrop-blur-3xl rounded-[2.5rem] border border-white/10 flex flex-col md:flex-row justify-between items-center gap-6 shadow-[0_20px_100px_rgba(0,0,0,0.8)] relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-r from-mango-accent/5 to-transparent pointer-events-none" />
          
          <div className="flex items-center gap-6 relative z-10">
              <div className="flex -space-x-4">
                  {filteredDividends.slice(0, 5).map((d, i) => (
                    <div key={i} className="w-12 h-12 rounded-full border-2 border-[#0B0D14] bg-[#12141C] p-2 overflow-hidden shadow-2xl flex items-center justify-center">
                      <StockLogo symbol={d.ticker} src={d.image} size="small" />
                    </div>
                  ))}
                  {filteredDividends.length > 5 && (
                    <div className="w-12 h-12 rounded-full border-2 border-[#0B0D14] bg-white/10 flex items-center justify-center text-[11px] font-black text-white shadow-2xl backdrop-blur-md">
                      +{filteredDividends.length - 5}
                    </div>
                  )}
              </div>
              <div className="space-y-1.5">
                  <div className="flex items-center gap-2">
                    <Sparkles size={14} className="text-mango-accent animate-pulse" />
                    <p className="text-[11px] font-black text-white uppercase tracking-[0.2em]">Live Tracking</p>
                  </div>
                  <p className="text-[9px] font-bold text-gray-500 uppercase tracking-[0.2em]">Monitoring {filteredDividends.length} upcoming distributions</p>
              </div>
          </div>

          <div className="flex gap-4 w-full md:w-auto relative z-10">
              <button onClick={() => showToast("info", t('toast_feature_dev'))} className="flex-1 md:flex-none flex items-center justify-center gap-3 px-8 py-4 bg-white/[0.03] hover:bg-white/[0.08] rounded-[1.5rem] transition-all border border-white/10 text-[11px] font-black uppercase tracking-[0.2em] text-white">
                <Download size={14} />
                Export
              </button>
              <button onClick={() => showToast("info", t('toast_feature_dev'))} className="flex-1 md:flex-none flex items-center justify-center gap-3 px-8 py-4 bg-gradient-to-r from-mango-accent to-[#FFD700] text-[#0B0D14] rounded-[1.5rem] hover:scale-105 transition-all shadow-[0_0_30px_rgba(255,140,0,0.4)] hover:shadow-[0_0_50px_rgba(255,140,0,0.6)] text-[11px] font-black uppercase tracking-[0.2em]">
                <BadgeDollarSign size={16} />
                Create Alerts
              </button>
          </div>
      </footer>
    </div>
  );
}
