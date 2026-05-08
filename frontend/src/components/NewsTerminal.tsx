"use client";

import React, { useState, useEffect, useMemo } from "react";
import axios from "axios";
import { 
  Newspaper, Search, TrendingUp, TrendingDown, Clock, Tag, Zap, Globe, 
  Bookmark, ChevronRight, Filter, RefreshCcw, Sparkles, ExternalLink, 
  ShieldCheck, Brain, Cpu, Binary, Layers
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";
import { motion, AnimatePresence } from "framer-motion";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface NewsArticle {
  title: string;
  description: string;
  url: string;
  publishedDate: string;
  source: string;
  tickers: string[];
  tags: string[];
  sentiment?: {
    sentimentScore: number;
  };
}

export function NewsTerminal() {
  const { handleSearch, region } = useView();
  const { language, t } = useLanguage();
  const { showToast } = useToast();
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [activeTag, setActiveTag] = useState<string | null>(null);

  const tags = useMemo(() => [
    { id: "earnings", label: language === 'es' ? "Resultados" : "Earnings" },
    { id: "m&a", label: "M&A" },
    { id: "fed", label: language === 'es' ? "Bancos Centrales" : "Central Banks" },
    { id: "tech", label: "Tech" },
    { id: "energy", label: language === 'es' ? "Energía" : "Energy" },
    { id: "crypto", label: "Crypto" },
  ], [language]);

  const fetchNews = async () => {
    setLoading(true);
    try {
      let url = `${API_URL}/news/?limit=50&lang=${language}`;
      if (activeTag) url += `&tags=${activeTag}`;
      if (region === "CN") url += `&tags=china`;
      const response = await axios.get(url);
      if (response.data.status === "success") setNews(response.data.data);
    } catch { showToast("error", "Failed to sync intelligence flux"); }
    finally { setLoading(false); }
  };

  useEffect(() => { fetchNews(); }, [activeTag, region, language]);

  const filteredNews = news.filter(n => 
    n.title.toLowerCase().includes(search.toLowerCase()) || 
    n.description?.toLowerCase().includes(search.toLowerCase()) ||
    n.tickers.some(t => t.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div className="flex flex-col h-full bg-transparent text-white overflow-hidden selection:bg-mango-accent selection:text-[#090A0F]">
      
      {/* ─── INFORMATION HERO ───────────────────────────────────────────── */ }
      <motion.div 
        initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
        className="relative px-10 pt-16 pb-24 bg-[#16181D]/60 backdrop-blur-3xl border-b border-white/5 overflow-hidden shrink-0 shadow-[0_0_100px_rgba(0,0,0,0.5)]"
      >
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/5 blur-[160px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-end gap-10">
          <div className="space-y-8">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full bg-mango-accent/10 border border-mango-accent/20 backdrop-blur-md">
                <Sparkles size={16} className="text-mango-accent animate-spin-slow" />
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">Global Pulse L9</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-blue-500/5 border border-blue-500/10 flex items-center gap-3">
                <Globe size={14} className="text-blue-500" />
                <span className="text-[10px] font-black text-blue-500 uppercase tracking-widest">SENSORY FEED ACTIVE</span>
              </div>
            </div>
            <h1 className="text-6xl lg:text-9xl font-black tracking-tighter leading-[0.85] uppercase drop-shadow-[0_0_15px_rgba(255,255,255,0.2)]">
              {t('news_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent drop-shadow-[0_0_15px_rgba(255,140,0,0.5)] block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-lg text-gray-400 max-w-3xl font-black tracking-widest leading-relaxed uppercase text-[10px]">{t('news_subtitle')}</p>
          </div>

          <div className="flex flex-col gap-6">
             <div className="bg-white/[0.02] border border-white/5 rounded-3xl p-6 flex items-center shadow-[inset_0_0_30px_rgba(0,0,0,0.5)]">
                {[
                  { label: "Stream Density", val: news.length, icon: Binary, color: "text-mango-accent" },
                  { label: "Sync Latency", val: "14ms", icon: Cpu, color: "text-blue-500" },
                ].map((s,i) => (
                  <div key={i} className="flex flex-col gap-1 px-8 border-r border-white/5 last:border-0">
                    <div className="flex items-center gap-2">
                      <s.icon size={12} className={s.color} />
                      <span className="text-[9px] font-black uppercase tracking-[0.2em] text-gray-500">{s.label}</span>
                    </div>
                    <span className={`text-2xl font-black tabular-nums tracking-tighter ${s.color} drop-shadow-[0_0_8px_currentColor]`}>{s.val}</span>
                  </div>
                ))}
             </div>
          </div>
        </div>
      </motion.div>

      {/* ─── TACTICAL INTERFACE ─────────────────────────────────────────── */}
      <div className="px-10 -mt-12 relative z-20 shrink-0">
        <div className="bg-[#16181D]/80 backdrop-blur-3xl rounded-[3.5rem] border border-white/5 shadow-[0_40px_100px_rgba(0,0,0,0.8)] p-6 flex flex-col xl:flex-row items-center gap-8">
           <div className="relative flex-1 w-full">
              <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-gray-500" size={20} />
              <input
                value={search} onChange={e => setSearch(e.target.value)}
                placeholder="SCAN INFORMATION NODES..."
                className="w-full bg-[#090A0F]/50 border border-white/5 rounded-[2rem] py-5 pl-14 pr-6 text-[10px] font-black uppercase tracking-[0.2em] text-white outline-none focus:border-mango-accent/50 transition-all placeholder:text-gray-600 shadow-[inset_0_0_20px_rgba(0,0,0,0.5)]"
              />
           </div>

           <div className="flex bg-[#090A0F]/50 p-2 rounded-[2rem] border border-white/5 overflow-x-auto hide-scrollbar max-w-full shadow-[inset_0_0_20px_rgba(0,0,0,0.5)]">
              <button
                onClick={() => setActiveTag(null)}
                className={`px-8 py-4 rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] transition-all whitespace-nowrap border ${!activeTag ? "bg-white/10 text-white shadow-[0_0_15px_rgba(255,255,255,0.05)] border-white/10" : "text-gray-500 hover:text-white border-transparent"}`}
              >
                {t('news_global_feed')}
              </button>
              {tags.map(t => (
                <button
                  key={t.id} onClick={() => setActiveTag(t.id)}
                  className={`px-8 py-4 rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] transition-all whitespace-nowrap border ${activeTag === t.id ? "bg-white/10 text-white shadow-[0_0_15px_rgba(255,255,255,0.05)] border-white/10" : "text-gray-500 hover:text-white border-transparent"}`}
                >
                  {t.label}
                </button>
              ))}
           </div>
        </div>
      </div>

      {/* ─── INFORMATION MATRIX ─────────────────────────────────────────── */}
      <div className="flex-1 px-10 mt-12 mb-10 min-h-0 flex flex-col">
         <div className="flex-1 bg-[#16181D]/40 backdrop-blur-xl rounded-[4rem] border border-white/5 shadow-[0_20px_100px_rgba(0,0,0,0.8)] overflow-hidden flex flex-col relative">
            <div className="flex-1 overflow-auto custom-scrollbar p-10">
               {loading ? (
                 <div className="h-full flex flex-col items-center justify-center gap-8">
                    <div className="relative w-32 h-32">
                       <div className="absolute inset-0 border-b-4 border-mango-accent rounded-full animate-spin shadow-[0_0_20px_rgba(255,140,0,0.5)]" />
                       <div className="absolute inset-4 border-t-4 border-blue-500 rounded-full animate-spin-slow" />
                       <div className="absolute inset-0 flex items-center justify-center">
                          <Newspaper size={40} className="text-gray-500 animate-pulse" />
                       </div>
                    </div>
                    <div className="text-center space-y-2">
                       <p className="text-[10px] font-black text-white uppercase tracking-[0.4em] drop-shadow-[0_0_8px_rgba(255,255,255,0.2)]">{t('news_parsing')}</p>
                       <p className="text-[9px] font-black text-gray-500 uppercase tracking-[0.2em]">Syncing Institutional Channels</p>
                    </div>
                 </div>
               ) : (
                 <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-10">
                    <AnimatePresence>
                       {filteredNews.map((article, i) => (
                         <motion.div
                           layout key={i}
                           initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}
                           className="group relative bg-white border border-[#FF8C00]/10 rounded-[3rem] p-10 flex flex-col hover:border-mango-accent hover:shadow-2xl transition-all duration-500 overflow-hidden"
                         >
                            <div className="flex justify-between items-start mb-8">
                               <div className="flex flex-wrap gap-2">
                                  <div className="px-4 py-2 bg-[#FF8C00]/5 rounded-xl border border-[#FF8C00]/10 text-[9px] font-black text-[#8B6914] uppercase tracking-widest">{article.source}</div>
                                  {article.tickers.slice(0, 2).map(tk => (
                                    <button key={tk} onClick={() => handleSearch(tk)} className="px-4 py-2 bg-indigo-50 text-indigo-500 rounded-xl border border-indigo-100 text-[9px] font-black uppercase tracking-widest hover:bg-indigo-500 hover:text-white transition-all">{tk}</button>
                                  ))}
                               </div>
                               <div className="flex items-center gap-2 text-[9px] font-black text-[#8B6914] opacity-40 uppercase tracking-widest">
                                  <Clock size={12} />
                                  {new Date(article.publishedDate).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                               </div>
                            </div>

                            <a href={article.url} target="_blank" rel="noopener noreferrer" className="flex-1 group/link">
                               <h3 className="text-3xl font-black text-[#2D1B06] leading-[1.1] tracking-tighter group-hover/link:text-mango-accent transition-colors line-clamp-3 mb-6 uppercase">
                                  {article.title}
                               </h3>
                               <p className="text-sm text-[#8B6914] font-medium leading-relaxed opacity-60 line-clamp-4">
                                  {article.description || "Quantum impact assessment pending. Access the full report for detailed institutional analysis."}
                               </p>
                            </a>

                            <div className="pt-8 border-t border-white/5 mt-8 flex justify-between items-center">
                               <div className="flex items-center gap-6">
                                  {article.sentiment && (
                                    <div className={`flex items-center gap-3 px-4 py-2 rounded-2xl border ${article.sentiment.sentimentScore > 0 ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400" : "bg-rose-500/10 border-rose-500/20 text-rose-400"}`}>
                                       {article.sentiment.sentimentScore > 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                                       <span className="text-[9px] font-black uppercase tracking-widest">{article.sentiment.sentimentScore > 0 ? t('news_bullish') : t('news_bearish')}</span>
                                    </div>
                                  )}
                                  <div className="flex items-center gap-2 text-[9px] font-black text-gray-500 uppercase tracking-widest">
                                     <Tag size={12} />
                                     {article.tags[0] || "GENERAL"}
                                  </div>
                               </div>
                               <a href={article.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 px-6 py-3 bg-white text-[#090A0F] rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] hover:scale-105 transition-all shadow-[0_0_20px_rgba(255,255,255,0.2)]">
                                  {t('news_access_report')} <ChevronRight size={14} />
                                </a>
                            </div>
                         </motion.div>
                       ))}
                    </AnimatePresence>
                 </div>
               )}
            </div>

            <div className="p-10 bg-[#090A0F] border-t border-white/5 flex flex-col md:flex-row justify-between items-center gap-10 shrink-0">
               <div className="flex gap-14">
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em]">Intelligence Channel</p>
                     <div className="flex items-center gap-3">
                        <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.8)]" />
                        <span className="text-[10px] font-black text-white uppercase tracking-widest">Quantum Encryption Active</span>
                     </div>
                  </div>
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em]">Information Load</p>
                     <span className="text-[10px] font-black text-white uppercase tracking-widest">{news.length} Active Nodes Analyzed</span>
                  </div>
               </div>
               <div className="flex items-center gap-6">
                  <ShieldCheck size={32} className="text-mango-accent opacity-40 drop-shadow-[0_0_10px_rgba(255,140,0,0.5)]" />
                  <Layers size={32} className="text-white/20" />
               </div>
            </div>
         </div>
      </div>
    </div>
  );
}
