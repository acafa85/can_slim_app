"use client";

import React, { useState, useEffect, useRef, useCallback, useMemo } from "react";
import axios from "axios";
import { 
  LayoutDashboard, Search, Bell, LineChart, Calendar, Eye, Lightbulb, Users, Cpu, Brain,
  SlidersHorizontal, ChevronsLeft, Flame, BarChart3, Target, ShieldCheck, Coins, FileText,
  PieChart, Activity, Sparkles, Globe, Binary, Layers, Command, Zap
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useView } from "@/context/ViewContext";
import type { View } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useTheme } from "@/context/ThemeContext";
import { SearchDiscovery } from "./SearchDiscovery";
import { StockLogo } from "./StockLogo";
import { RegionSelector } from "./RegionSelector";
import { motion, AnimatePresence } from "framer-motion";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface SearchSuggestion { symbol: string; name: string; exch: string; type: string; region?: "US" | "China" | "Global"; permaTicker?: string; openFIGI?: string; isActive?: boolean; }
export interface SidebarGroupItem { view: View; icon: LucideIcon; labelKey: string; badge?: string; }
export interface SidebarGroup { labelKey: string; items: SidebarGroupItem[]; }

export const SIDEBAR_GROUPS: SidebarGroup[] = [
  {
    labelKey: "nav_core",
    items: [
      { view: "dashboard", icon: LayoutDashboard, labelKey: "dashboard" },
      { view: "mangoai", icon: Brain, labelKey: "mango_ai", badge: "PRO" },
    ],
  },
  {
    labelKey: "nav_analysis",
    items: [
      { view: "screener", icon: SlidersHorizontal, labelKey: "screener" },
      { view: "charting", icon: LineChart, labelKey: "charts" },
      { view: "watchlist", icon: Eye, labelKey: "watchlist" },
    ],
  },
  {
    labelKey: "nav_intelligence",
    items: [
      { view: "alerts", icon: Bell, labelKey: "alerts", badge: "NEW" },
      { view: "calendar", icon: Calendar, labelKey: "calendar" },
      { view: "news", icon: Globe, labelKey: "nav_news" },
    ],
  },
  {
    labelKey: "nav_alpha",
    items: [
      { view: "ideas", icon: Lightbulb, labelKey: "ideas" },
      { view: "topinvestors", icon: Zap, labelKey: "top_investors" },
      { view: "trending", icon: Flame, labelKey: "trending" },
    ],
  },
];

export function LayoutContent({ children }: { children: React.ReactNode }) {
  const { view, setView, handleSearch, ticker, analysisTab, setAnalysisTab } = useView();
  const { t, language } = useLanguage();
  const { theme } = useTheme();
  const isSystemTheme = theme === "system";
  const [searchInput, setSearchInput] = useState("");
  const [suggestions, setSuggestions] = useState<SearchSuggestion[]>([]);
  const [collapsed, setCollapsed] = useState(false);
  const [showDiscovery, setShowDiscovery] = useState(false);
  const searchRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("mango_sidebar_collapsed");
      if (saved !== null) setCollapsed(saved === "true");
    } catch {}
  }, []);

  const toggleCollapsed = useCallback(() => {
    setCollapsed(c => {
      const next = !c;
      try { localStorage.setItem("mango_sidebar_collapsed", String(next)); } catch {}
      return next;
    });
  }, []);

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (searchInput.length > 1) {
        try {
          const resp = await axios.get(`${API_URL}/analysis/search/${searchInput}`);
          setSuggestions(resp.data || []);
        } catch {}
      } else { setSuggestions([]); }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) {
        setShowDiscovery(false); setSuggestions([]);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const onSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchInput) {
      handleSearch(searchInput); setSearchInput("");
      setShowDiscovery(false); setSuggestions([]);
    }
  };

  return (
    <div className="flex h-screen bg-[#FFFAF5] text-[#2D1B06] overflow-hidden selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* ─── SIDEBAR SURVEILLANCE ────────────────────────────────────────── */}
      <aside 
        className={`${collapsed ? "w-24" : "w-80"} bg-white border-r border-[#FF8C00]/10 flex flex-col h-full transition-all duration-700 ease-[cubic-bezier(0.2,0,0,1)] flex-shrink-0 z-30 shadow-2xl relative overflow-hidden`}
      >
        <div className="absolute top-0 left-0 w-full h-64 bg-gradient-to-b from-mango-accent/5 to-transparent pointer-events-none" />
        
        {/* Logo Hub */}
        <div className={`p-10 ${collapsed ? "px-0 flex justify-center" : "pb-6"} shrink-0 relative`}>
          <div className="flex items-center gap-4 cursor-pointer group" onClick={() => setView("dashboard")}>
             <div className="w-14 h-14 bg-[#2D1B06] rounded-[1.5rem] flex items-center justify-center text-3xl shadow-2xl group-hover:rotate-6 transition-transform duration-500 relative">
                🥭
                <div className="absolute inset-0 bg-mango-accent/20 blur-xl opacity-0 group-hover:opacity-100 transition-opacity" />
             </div>
             {!collapsed && (
               <div className="flex flex-col">
                  <span className="text-3xl font-black tracking-tighter leading-none uppercase">Mango</span>
                  <span className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.4em] mt-2 opacity-60">Neural Terminal</span>
               </div>
             )}
          </div>
        </div>

        {/* Navigation Core */}
        <div className={`flex-1 overflow-y-auto custom-scrollbar min-h-0 ${collapsed ? "px-4" : "px-8"}`}>
           <nav className="mt-8 space-y-10 pb-10">
              {SIDEBAR_GROUPS.map((group, idx) => (
                <div key={idx} className="space-y-4">
                   {!collapsed && group.labelKey && (
                     <span className="px-4 text-[9px] font-black text-[#8B6914] uppercase tracking-[0.4em] opacity-40">{t(group.labelKey as any)}</span>
                   )}
                   <div className="space-y-1">
                      {group.items.map(item => {
                        const Icon = item.icon;
                        const isActive = view === item.view || (item.view === "dashboard" && view === "analysis");
                        return (
                          <SidebarItem
                            key={item.view}
                            icon={<Icon size={20} />}
                            label={t(item.labelKey as any)}
                            active={isActive}
                            onClick={() => setView(item.view)}
                            collapsed={collapsed}
                            badge={item.badge}
                          />
                        );
                      })}
                   </div>
                </div>
              ))}

              {/* ASSET CONTEXT NEXUS */}
              {!collapsed && view === "analysis" && ticker && (
                <motion.div initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} className="pt-10 border-t border-[#FF8C00]/10 space-y-6">
                   <div className="flex items-center gap-3 px-4">
                      <StockLogo symbol={ticker} size="small" />
                      <span className="text-[10px] font-black text-mango-accent uppercase tracking-[0.3em]">{ticker} Intel</span>
                   </div>
                   <nav className="space-y-1">
                      {[
                        { id: "overview", label: t('overview'), icon: LayoutDashboard },
                        { id: "key_financials", label: language === 'es' ? "Finanzas Clave" : "Key Financials", icon: BarChart3 },
                        { id: "financials", label: t('financials'), icon: PieChart },
                        { id: "valuation", label: t('valuation'), icon: Target },
                        { id: "scoring", label: language === 'es' ? "Rating Mango" : "Mango Rating", icon: Sparkles },
                        { id: "ownership", label: t('ownership'), icon: ShieldCheck },
                        { id: "ai_report", label: t('ai_report'), icon: Brain },
                      ].map(tab => (
                        <AssetMenuItem
                          key={tab.id}
                          label={tab.label}
                          active={analysisTab === tab.id}
                          onClick={() => setAnalysisTab(tab.id as any)}
                          icon={<tab.icon size={16} />}
                        />
                      ))}
                   </nav>
                </motion.div>
              )}
           </nav>
        </div>

        {/* Tactical Footer */}
        <div className={`p-8 border-t border-[#FF8C00]/5 shrink-0 bg-white/50 backdrop-blur-xl ${collapsed ? "flex flex-col items-center gap-4" : "space-y-4"}`}>
           <SidebarItem icon={<ShieldCheck size={20} />} label={t('settings' as any)} active={view === "settings"} onClick={() => setView("settings")} collapsed={collapsed} />
           <button 
             onClick={toggleCollapsed}
             className="w-full py-4 rounded-2xl flex items-center justify-center gap-4 text-[#8B6914] hover:bg-[#FF8C00]/5 transition-all group"
           >
              <ChevronsLeft size={20} className={`transition-transform duration-700 ${collapsed ? "rotate-180 text-mango-accent" : "group-hover:-translate-x-2"}`} />
              {!collapsed && <span className="text-[10px] font-black uppercase tracking-[0.3em]">Collapse</span>}
           </button>
        </div>
      </aside>

      {/* ─── MAIN TERMINAL ──────────────────────────────────────────────── */}
      <main className="flex-1 flex flex-col h-screen overflow-hidden relative">
        <header className="h-24 bg-white/80 backdrop-blur-3xl border-b border-[#FF8C00]/10 flex items-center justify-between px-12 shrink-0 z-20">
           <div className="flex items-center gap-10 flex-1">
              <div className="hidden xl:block shrink-0">
                 <RegionSelector />
              </div>
              <div ref={searchRef} className="relative w-full max-w-2xl group">
                 <div className="absolute -inset-1 bg-gradient-to-r from-mango-accent/20 to-blue-500/20 rounded-full blur opacity-0 group-focus-within:opacity-100 transition duration-700" />
                 <form onSubmit={onSearchSubmit} className="relative">
                    <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-[#2D1B06]/30 group-focus-within:text-mango-accent transition-colors" size={20} />
                    <input
                      value={searchInput} onFocus={() => setShowDiscovery(true)} onChange={e => setSearchInput(e.target.value)}
                      placeholder={t('search_placeholder')}
                      className="w-full bg-[#FF8C00]/5 border border-[#FF8C00]/10 rounded-full py-4 pl-16 pr-6 text-sm font-black uppercase tracking-widest focus:border-mango-accent outline-none transition-all placeholder:text-[#2D1B06]/20"
                    />
                    <div className="absolute right-6 top-1/2 -translate-y-1/2 flex items-center gap-2 pointer-events-none opacity-20">
                       <Command size={14} /> <span className="text-[10px] font-black">K</span>
                    </div>
                 </form>

                 <AnimatePresence>
                    {suggestions.length > 0 && (
                      <motion.div 
                        initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 20 }}
                        className="absolute top-full left-0 right-0 mt-6 bg-white rounded-[3rem] border border-[#FF8C00]/15 shadow-4xl overflow-hidden z-[100] backdrop-blur-3xl"
                      >
                         <div className="p-6 border-b border-[#FF8C00]/10 flex justify-between items-center bg-[#FF8C00]/5">
                            <span className="text-[10px] font-black uppercase text-[#8B6914] tracking-[0.4em]">Intelligence Matrix</span>
                            <span className="text-[8px] font-black text-mango-accent animate-pulse uppercase tracking-widest">Live Stream</span>
                         </div>
                         <div className="divide-y divide-[#FF8C00]/5 max-h-[480px] overflow-auto custom-scrollbar">
                            {suggestions.map(s => (
                              <div 
                                key={s.symbol} onClick={() => { handleSearch(s.symbol); setSearchInput(""); setSuggestions([]); setShowDiscovery(false); }}
                                className="flex items-center justify-between p-6 hover:bg-[#FF8C00]/5 cursor-pointer group transition-all"
                              >
                                 <div className="flex items-center gap-6">
                                    <StockLogo symbol={s.symbol} size="medium" className="group-hover:scale-110 transition-transform" />
                                    <div>
                                       <div className="flex items-center gap-3">
                                          <p className="text-lg font-black text-[#2D1B06] group-hover:text-mango-accent transition-colors">{s.symbol}</p>
                                          <span className="text-[10px] px-2 py-0.5 bg-[#FF8C00]/5 rounded border border-[#FF8C00]/10 text-[#8B6914] font-black uppercase tracking-widest">{s.exch}</span>
                                       </div>
                                       <p className="text-xs text-[#8B6914] font-medium opacity-60 line-clamp-1">{s.name}</p>
                                    </div>
                                 </div>
                                 <ChevronRight size={20} className="text-[#2D1B06]/20 group-hover:text-mango-accent group-hover:translate-x-2 transition-all" />
                              </div>
                            ))}
                         </div>
                      </motion.div>
                    )}
                 </AnimatePresence>
                 {showDiscovery && suggestions.length === 0 && <SearchDiscovery onClose={() => setShowDiscovery(false)} />}
              </div>
           </div>

           <div className="flex items-center gap-10">
              <div className="hidden 2xl:flex flex-col items-end">
                 <span className="text-[9px] font-black text-[#8B6914] uppercase tracking-[0.4em] opacity-40">Matrix Status</span>
                 <div className="flex items-center gap-3 mt-1">
                    <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse shadow-[0_0_12px_rgba(16,185,129,0.5)]" />
                    <span className="text-[10px] font-black text-[#2D1B06] uppercase tracking-widest">Nominal Analysis Active</span>
                 </div>
              </div>
              <div className="w-14 h-14 bg-[#2D1B06] text-white rounded-2xl flex items-center justify-center font-black text-sm shadow-2xl hover:scale-110 transition-all cursor-pointer relative group">
                 AD
                 <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-emerald-500 rounded-full border-4 border-white shadow-lg" />
              </div>
           </div>
        </header>

        <div className="flex-1 overflow-hidden relative">
           <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_0%,rgba(255,140,0,0.02)_0%,transparent_50%)] pointer-events-none" />
           <div className="h-full w-full overflow-y-auto custom-scrollbar scroll-smooth">
              {children}
           </div>
        </div>
      </main>
    </div>
  );
}

const SidebarItem = React.memo(function SidebarItem({ icon, label, active = false, badge, onClick, collapsed }: any) {
  return (
    <div
      role="button" tabIndex={0} onClick={onClick}
      className={`flex items-center gap-5 px-5 py-4 rounded-[1.5rem] cursor-pointer transition-all duration-500 relative group overflow-hidden
        ${active ? "bg-[#2D1B06] text-white shadow-2xl scale-[1.02]" : "text-[#8B6914] hover:bg-[#FF8C00]/5 hover:text-[#2D1B06]"}
        ${collapsed ? "justify-center" : ""}
      `}
    >
      <div className={`${active ? "text-mango-accent" : "group-hover:text-mango-accent group-hover:scale-125"} transition-all duration-500`}>{icon}</div>
      {!collapsed && (
        <>
          <span className={`text-sm font-black uppercase tracking-widest truncate ${active ? "text-white" : ""}`}>{label}</span>
          {badge && (
            <span className={`ml-auto text-[8px] font-black px-2 py-1 rounded-lg uppercase tracking-tighter shadow-sm
              ${badge === "PRO" ? "bg-indigo-500 text-white" : "bg-mango-accent text-[#2D1B06]"}`}>
              {badge}
            </span>
          )}
        </>
      )}
      {active && <div className="absolute left-0 top-1/4 bottom-1/4 w-1 bg-mango-accent rounded-r-full" />}
    </div>
  );
});

const AssetMenuItem = React.memo(function AssetMenuItem({ icon, label, active = false, onClick }: any) {
  return (
    <div
      role="button" tabIndex={0} onClick={onClick}
      className={`flex items-center gap-4 px-5 py-3 rounded-2xl cursor-pointer transition-all duration-500 relative group
        ${active ? "bg-[#FF8C00]/10 text-[#2D1B06]" : "text-[#8B6914] hover:bg-[#FF8C00]/5 hover:text-[#2D1B06]"}
      `}
    >
      <div className={active ? "text-mango-accent" : "group-hover:text-mango-accent transition-colors"}>{icon}</div>
      <span className={`text-[11px] font-black uppercase tracking-widest truncate ${active ? "opacity-100" : "opacity-60"}`}>{label}</span>
      {active && <div className="absolute right-4 w-1.5 h-1.5 bg-mango-accent rounded-full animate-pulse" />}
    </div>
  );
});
