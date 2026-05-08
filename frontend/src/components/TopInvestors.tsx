"use client";

import React, { useState, useEffect, useMemo, useCallback } from "react";
import axios from "axios";
import {
  Search, X, Plus, Zap, Activity, ShieldCheck, Target, Globe, ArrowRight,
  Sparkles, Layers, Cpu, Binary, Bookmark, ChevronRight, TrendingUp, TrendingDown
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";
import { StockLogo } from "./StockLogo";
import { WhaleLogo } from "./WhaleLogo";
import { motion, AnimatePresence } from "framer-motion";
import { ResponsiveContainer, PieChart as RePieChart, Pie, Cell, Tooltip as ReTooltip } from "recharts";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface HoldingDetail { ticker: string; name: string; shares?: number; value?: number; weight: number; logo?: string; }
interface InvestorData { id: string; name: string; fund: string; cik: string; type: string; description: string; image: string; rating: number | string; portfolioValue: number; aum: string; ytd: string; return1y: number; return3y: number; return5y: number; filingDate: string; quarter: string; avgHoldingPeriod: number; numHoldings: number; topHoldings: HoldingDetail[]; }

function formatPortfolioValue(value: number): string {
  if (value === undefined || value === null || value === 0) return "CLASSIFIED";
  if (value >= 1e12) return `$${(value / 1e12).toFixed(1)}T`;
  if (value >= 1e9) return `$${(value / 1e9).toFixed(1)}B`;
  if (value >= 1e6) return `$${(value / 1e6).toFixed(1)}M`;
  return `$${value.toLocaleString()}`;
}

export function TopInvestors() {
  const { handleSearch } = useView();
  const { t } = useLanguage();
  const { showToast } = useToast();
  const [investors, setInvestors] = useState<InvestorData[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState("All");
  const [selectedInvestor, setSelectedInvestor] = useState<InvestorData | null>(null);
  const [fullPortfolio, setFullPortfolio] = useState<HoldingDetail[]>([]);
  const [loadingPortfolio, setLoadingPortfolio] = useState(false);

  const fetchInvestors = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_URL}/investors/top`);
      if (res.data.status === "success") setInvestors(res.data.data || []);
    } catch { showToast("error", "Failed to sync whale nodes"); }
    finally { setLoading(false); }
  }, [showToast]);

  useEffect(() => { fetchInvestors(); }, [fetchInvestors]);

  const fetchFullPortfolio = async (investor: InvestorData) => {
    setSelectedInvestor(investor); setFullPortfolio([]); setLoadingPortfolio(true);
    try {
      const res = await axios.get(`${API_URL}/investors/${investor.id}/full-portfolio`);
      setFullPortfolio(res.data.holdings || []);
    } catch { setFullPortfolio([]); }
    finally { setLoadingPortfolio(false); }
  };

  const filteredInvestors = useMemo(() => {
    return investors.filter(inv => {
      const matchesSearch = inv.name.toLowerCase().includes(searchQuery.toLowerCase()) || inv.fund.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesFilter = activeFilter === "All" || inv.type === activeFilter;
      return matchesSearch && matchesFilter;
    });
  }, [investors, searchQuery, activeFilter]);

  const investorTypes = useMemo(() => ["All", ...Array.from(new Set(investors.map(inv => inv.type)))], [investors]);

  return (
    <div className="flex flex-col h-full bg-[#FFFAF5] text-[#2D1B06] overflow-hidden selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* ─── WHALE HERO ────────────────────────────────────────────────── */}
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
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">Tier 1 Surveillance</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-blue-500/5 border border-blue-500/10 flex items-center gap-3">
                <Globe size={14} className="text-blue-500" />
                <span className="text-[10px] font-black text-blue-500 uppercase tracking-widest">{t('whale_flow_nexus_active')}</span>
              </div>
            </div>
            <h1 className="text-6xl lg:text-9xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('whale_flow_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-xl text-[#8B6914] max-w-3xl font-medium leading-relaxed opacity-80">{t('whale_flow_subtitle')}</p>
          </div>

          <div className="flex flex-col gap-6">
             <div className="bg-white/40 backdrop-blur-3xl border border-[#FF8C00]/10 rounded-3xl p-8 flex items-center gap-10 shadow-2xl">
                <div>
                   <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-2 opacity-50">{t('whale_flow_stat_aum')}</p>
                   <div className="text-5xl font-black tracking-tighter text-[#2D1B06]">$4.8T</div>
                </div>
                <div className="w-px h-12 bg-[#FF8C00]/10" />
                <div>
                   <p className="text-[10px] text-[#8B6914] uppercase tracking-[0.4em] font-black mb-2 opacity-50">Whales Tracked</p>
                   <div className="text-5xl font-black tracking-tighter text-blue-500">{investors.length}</div>
                </div>
             </div>
          </div>
        </div>
      </motion.div>

      {/* ─── TACTICAL CONTROL ────────────────────────────────────────────── */}
      <div className="px-10 -mt-12 relative z-20 shrink-0">
        <div className="bg-white/90 backdrop-blur-3xl rounded-[3.5rem] border border-[#FF8C00]/15 shadow-[0_40px_100px_rgba(0,0,0,0.1)] p-6 flex flex-col xl:flex-row items-center gap-8">
           <div className="relative flex-1 w-full">
              <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-[#2D1B06]/30" size={20} />
              <input
                value={searchQuery} onChange={e => setSearchQuery(e.target.value)}
                placeholder={t('whale_flow_search_placeholder')}
                className="w-full bg-[#FF8C00]/5 border border-[#FF8C00]/10 rounded-[2rem] py-5 pl-14 pr-6 text-sm font-black uppercase tracking-widest outline-none focus:border-mango-accent transition-all placeholder:text-[#2D1B06]/20"
              />
           </div>

           <div className="flex bg-[#FF8C00]/5 p-2 rounded-[2rem] border border-[#FF8C00]/10 overflow-x-auto hide-scrollbar max-w-full">
              {investorTypes.map(type => (
                <button
                  key={type} onClick={() => setActiveFilter(type)}
                  className={`px-8 py-4 rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] transition-all whitespace-nowrap ${activeFilter === type ? "bg-white text-[#2D1B06] shadow-xl" : "text-[#8B6914] hover:text-[#2D1B06]"}`}
                >
                  {type === "All" ? t('all') : type}
                </button>
              ))}
           </div>
        </div>
      </div>

      {/* ─── WHALE GRID ─────────────────────────────────────────────────── */}
      <div className="flex-1 px-10 mt-12 mb-10 min-h-0 flex flex-col">
         <div className="flex-1 bg-white rounded-[4rem] border border-[#FF8C00]/10 shadow-3xl overflow-hidden flex flex-col relative">
            <div className="flex-1 overflow-auto custom-scrollbar p-10">
               {loading ? (
                 <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-10">
                    {Array(6).fill(0).map((_,i) => <div key={i} className="h-96 bg-[#FF8C00]/5 rounded-[3rem] animate-pulse" />)}
                 </div>
               ) : (
                 <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-10">
                    <AnimatePresence>
                       {filteredInvestors.map((inv, i) => (
                         <motion.div
                           layout key={inv.id}
                           initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}
                           className="group relative bg-white border border-[#FF8C00]/10 rounded-[3rem] p-10 flex flex-col hover:border-mango-accent hover:shadow-2xl transition-all duration-500 overflow-hidden"
                         >
                            <div className="flex justify-between items-start mb-8">
                               <div className="flex items-center gap-6">
                                  <div className="relative">
                                     <img src={inv.image} className="w-20 h-20 rounded-3xl object-cover border-2 border-white shadow-xl group-hover:scale-110 transition-transform duration-500" onError={e => (e.currentTarget.src = `https://ui-avatars.com/api/?name=${encodeURIComponent(inv.name)}&background=02031a&color=fff&size=128`)} alt="" />
                                     <div className="absolute -bottom-2 -right-2 bg-white p-1.5 rounded-full shadow-lg border border-gray-100">
                                        <WhaleLogo size="xs" />
                                     </div>
                                  </div>
                                  <div>
                                     <h3 className="text-2xl font-black text-[#2D1B06] tracking-tighter uppercase line-clamp-1">{inv.name}</h3>
                                     <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest opacity-60">{inv.fund}</p>
                                  </div>
                               </div>
                               <div className={`px-3 py-1 rounded-lg text-[9px] font-black uppercase tracking-widest ${inv.return1y >= 0 ? "bg-emerald-50 text-emerald-600" : "bg-rose-50 text-rose-600"}`}>
                                  {inv.return1y >= 0 ? "+" : ""}{inv.return1y}%
                               </div>
                            </div>

                            <div className="flex-1 space-y-6">
                               <div className="grid grid-cols-2 gap-4">
                                  <div className="bg-[#FF8C00]/5 p-5 rounded-2xl border border-[#FF8C00]/10">
                                     <p className="text-[8px] font-black text-[#8B6914] uppercase tracking-widest mb-1 opacity-50">Portfolio Value</p>
                                     <p className="text-xl font-black text-[#2D1B06] tracking-tight">{formatPortfolioValue(inv.portfolioValue)}</p>
                                  </div>
                                  <div className="bg-[#FF8C00]/5 p-5 rounded-2xl border border-[#FF8C00]/10">
                                     <p className="text-[8px] font-black text-[#8B6914] uppercase tracking-widest mb-1 opacity-50">Positions</p>
                                     <p className="text-xl font-black text-[#2D1B06] tracking-tight">{inv.numHoldings}</p>
                                  </div>
                               </div>

                               <div className="space-y-3">
                                  <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest opacity-40">Top Conviction Nodes</p>
                                  {inv.topHoldings.slice(0, 3).map((h, idx) => (
                                    <div key={idx} className="flex items-center justify-between group/h cursor-pointer" onClick={() => handleSearch(h.ticker)}>
                                       <div className="flex items-center gap-3">
                                          <StockLogo symbol={h.ticker} size="small" />
                                          <span className="text-xs font-black text-[#2D1B06] group-hover/h:text-mango-accent transition-colors">{h.ticker}</span>
                                       </div>
                                       <div className="flex items-center gap-4 flex-1 mx-6 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                                          <div className="h-full bg-gradient-to-r from-mango-accent to-blue-500" style={{ width: `${Math.min(h.weight * 2, 100)}%` }} />
                                       </div>
                                       <span className="text-[10px] font-black text-[#2D1B06] tabular-nums">{h.weight.toFixed(1)}%</span>
                                    </div>
                                  ))}
                               </div>
                            </div>

                            <button onClick={() => fetchFullPortfolio(inv)} className="mt-8 w-full py-5 bg-[#2D1B06] text-white rounded-2xl text-[10px] font-black uppercase tracking-[0.3em] shadow-xl hover:bg-mango-accent hover:text-[#2D1B06] transition-all flex items-center justify-center gap-4 group">
                               {t('whale_flow_deconstruct')} <ArrowRight size={16} className="group-hover:translate-x-2 transition-transform" />
                            </button>
                         </motion.div>
                       ))}
                    </AnimatePresence>
                 </div>
               )}
            </div>

            <div className="p-10 bg-[#2D1B06] flex flex-col md:flex-row justify-between items-center gap-10 shrink-0">
               <div className="flex gap-14">
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-white/40 uppercase tracking-[0.4em]">Flow Origin</p>
                     <div className="flex items-center gap-3">
                        <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.8)]" />
                        <span className="text-xs font-black text-white uppercase tracking-widest">SEC EDGAR SYNC ACTIVE</span>
                     </div>
                  </div>
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-white/40 uppercase tracking-[0.4em]">Deconstruction Engine</p>
                     <span className="text-xs font-black text-white uppercase tracking-widest">v4.2 Autonomous Matrix</span>
                  </div>
               </div>
               <div className="flex items-center gap-6">
                  <ShieldCheck size={32} className="text-mango-accent opacity-40" />
                  <Binary size={32} className="text-white/20" />
               </div>
            </div>
         </div>
      </div>

      {/* ─── DECONSTRUCTION NEXUS (MODAL) ─────────────────────────────────── */}
      <AnimatePresence>
         {selectedInvestor && (
           <div className="fixed inset-0 z-50 flex items-center justify-center p-10">
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setSelectedInvestor(null)} className="absolute inset-0 bg-[#2D1B06]/90 backdrop-blur-2xl" />
              <motion.div 
                initial={{ opacity: 0, scale: 0.9, y: 40 }} animate={{ opacity: 1, scale: 1, y: 0 }} exit={{ opacity: 0, scale: 0.9, y: 40 }}
                className="relative w-full max-w-7xl bg-white rounded-[4rem] shadow-4xl overflow-hidden max-h-[90vh] flex flex-col"
              >
                 <div className="p-16 bg-[#FFF3E0] border-b border-[#FF8C00]/10 flex justify-between items-center shrink-0">
                    <div className="flex items-center gap-10">
                       <img src={selectedInvestor.image} className="w-32 h-32 rounded-[2.5rem] object-cover border-4 border-white shadow-2xl" onError={e => (e.currentTarget.src = `https://ui-avatars.com/api/?name=${encodeURIComponent(selectedInvestor.name)}&background=02031a&color=fff&size=128`)} alt="" />
                       <div>
                          <h2 className="text-5xl font-black text-[#2D1B06] tracking-tighter uppercase">{selectedInvestor.name}</h2>
                          <div className="flex items-center gap-4 mt-2">
                             <span className="text-sm font-black text-mango-accent uppercase tracking-widest">{selectedInvestor.fund}</span>
                             <div className="w-1.5 h-1.5 bg-[#2D1B06]/20 rounded-full" />
                             <span className="text-xs font-black text-[#2D1B06]/40 uppercase tracking-widest">CIK: {selectedInvestor.cik}</span>
                          </div>
                       </div>
                    </div>
                    <button onClick={() => setSelectedInvestor(null)} className="p-6 bg-white/50 text-[#2D1B06] rounded-full hover:bg-rose-500 hover:text-white transition-all"><X size={32} /></button>
                 </div>

                 <div className="flex-1 overflow-auto custom-scrollbar p-16">
                    <div className="grid grid-cols-12 gap-16">
                       {/* Left: Thesis & Charts */}
                       <div className="col-span-12 xl:col-span-4 space-y-12">
                          <div className="bg-[#2D1B06] p-10 rounded-[3rem] text-white space-y-8 relative overflow-hidden">
                             <WhaleLogo size="lg" className="absolute -bottom-10 -right-10 opacity-10" />
                             <h4 className="text-[10px] font-black text-white/40 uppercase tracking-[0.4em]">Strategy Thesis</h4>
                             <p className="text-xl font-medium leading-relaxed italic opacity-80">"{selectedInvestor.description}"</p>
                          </div>

                          <div className="bg-white border border-[#FF8C00]/10 rounded-[3rem] p-10 shadow-xl">
                             <h4 className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.4em] mb-10">Concentration Matrix</h4>
                             <div className="h-64">
                                <ResponsiveContainer width="100%" height="100%">
                                   <RePieChart>
                                      <Pie data={fullPortfolio.slice(0, 5)} cx="50%" cy="50%" innerRadius={60} outerRadius={90} paddingAngle={8} dataKey="weight" stroke="none">
                                         {fullPortfolio.slice(0, 5).map((_, i) => <Cell key={i} fill={["#FF8C00", "#3B82F6", "#10B981", "#8B5CF6", "#F43F5E"][i]} />)}
                                      </Pie>
                                      <ReTooltip contentStyle={{ borderRadius: '20px', border: 'none', fontWeight: 'black' }} />
                                   </RePieChart>
                                </ResponsiveContainer>
                             </div>
                             <div className="grid grid-cols-2 gap-4 mt-10">
                                <div className="bg-[#FF8C00]/5 p-6 rounded-2xl text-center">
                                   <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest opacity-40 mb-1">Holdings</p>
                                   <p className="text-2xl font-black text-[#2D1B06]">{selectedInvestor.numHoldings}</p>
                                </div>
                                <div className="bg-[#FF8C00]/5 p-6 rounded-2xl text-center">
                                   <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest opacity-40 mb-1">Avg Period</p>
                                   <p className="text-2xl font-black text-[#2D1B06]">{selectedInvestor.avgHoldingPeriod}Q</p>
                                </div>
                             </div>
                          </div>
                       </div>

                       {/* Right: Holdings Table */}
                       <div className="col-span-12 xl:col-span-8">
                          <div className="flex justify-between items-center mb-10">
                             <h4 className="text-2xl font-black text-[#2D1B06] tracking-tighter uppercase">Deconstructed Holdings</h4>
                             <div className="px-4 py-2 bg-emerald-50 rounded-xl text-[10px] font-black text-emerald-600 uppercase tracking-widest flex items-center gap-2">
                                <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" />
                                SEC Verified · {selectedInvestor.quarter}
                             </div>
                          </div>

                          {loadingPortfolio ? (
                            <div className="h-96 flex flex-col items-center justify-center gap-6">
                               <RefreshCw size={48} className="text-mango-accent animate-spin" />
                               <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.4em]">Decrypting Institutional Vaults...</p>
                            </div>
                          ) : (
                            <div className="space-y-4">
                               {fullPortfolio.map((h, i) => (
                                 <div key={i} className="flex items-center justify-between p-6 bg-white border border-[#FF8C00]/5 rounded-[2rem] hover:border-mango-accent hover:shadow-xl transition-all group/item cursor-pointer" onClick={() => handleSearch(h.ticker)}>
                                    <div className="flex items-center gap-6">
                                       <div className="w-12 h-12 bg-[#FF8C00]/5 rounded-xl flex items-center justify-center text-[10px] font-black text-[#8B6914]">{i+1}</div>
                                       <StockLogo symbol={h.ticker} size="medium" />
                                       <div>
                                          <p className="text-lg font-black text-[#2D1B06] group-hover/item:text-mango-accent transition-colors">{h.ticker}</p>
                                          <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest opacity-40">{h.name}</p>
                                       </div>
                                    </div>
                                    <div className="flex items-center gap-10">
                                       <div className="text-right hidden md:block">
                                          <p className="text-[8px] font-black text-[#8B6914] uppercase tracking-widest opacity-40 mb-1">Allocation</p>
                                          <div className="flex items-center gap-4">
                                             <div className="w-32 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                                                <div className="h-full bg-gradient-to-r from-mango-accent to-blue-500" style={{ width: `${Math.min(h.weight * 3, 100)}%` }} />
                                             </div>
                                             <span className="text-sm font-black text-[#2D1B06]">{h.weight.toFixed(2)}%</span>
                                          </div>
                                       </div>
                                       <button className="p-3 bg-white border border-gray-100 rounded-xl hover:bg-mango-accent hover:text-[#2D1B06] transition-all"><Plus size={18} /></button>
                                    </div>
                                 </div>
                               ))}
                            </div>
                          )}
                       </div>
                    </div>
                 </div>

                 <div className="p-12 bg-gray-50 border-t border-gray-100 flex justify-between items-center shrink-0">
                    <div className="flex items-center gap-8">
                       <div className="flex flex-col">
                          <span className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest opacity-40 mb-1">Alpha Concentration</span>
                          <span className="text-xl font-black text-[#2D1B06]">{fullPortfolio.slice(0, 10).reduce((acc, h) => acc + (h.weight || 0), 0).toFixed(1)}% Top 10</span>
                       </div>
                       <div className="w-px h-10 bg-gray-200" />
                       <div className="flex items-center gap-3">
                          <ShieldCheck size={24} className="text-emerald-500" />
                          <span className="text-xs font-black text-[#2D1B06] uppercase tracking-widest">SEC COMPLIANT DECRYPTION</span>
                       </div>
                    </div>
                    <button onClick={() => setSelectedInvestor(null)} className="px-12 py-5 bg-[#2D1B06] text-white rounded-2xl text-[10px] font-black uppercase tracking-[0.3em] hover:bg-mango-accent hover:text-[#2D1B06] transition-all shadow-xl">Exit Nexus</button>
                 </div>
              </motion.div>
           </div>
         )}
      </AnimatePresence>
    </div>
  );
}
