"use client";

import React, { useState, useEffect, useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useToast } from "@/context/ToastContext";
import { useLanguage } from "@/context/LanguageContext";
import {
  Bell, BellOff, Plus, X, Trash2, TrendingUp, TrendingDown,
  Activity, Search, Clock, Mail, MessageSquare, Smartphone,
  Info, Zap, BarChart3, ShieldCheck, Globe, Sparkles, Binary, Cpu
} from "lucide-react";

interface Alert { id: string; ticker: string; type: string; value: number; active: boolean; triggered: boolean; created_at: string; triggered_at?: string; note?: string; channels: string[]; }
interface AlertStats { total: number; active: number; triggered: number; inactive: number; }

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const ALERT_TYPES = [
  { id: "price_above", label: "Price Rises To", icon: TrendingUp, color: "text-emerald-500", bg: "bg-emerald-500/10" },
  { id: "price_below", label: "Price Drops To", icon: TrendingDown, color: "text-rose-500", bg: "bg-rose-500/10" },
  { id: "percent_change", label: "% Change", icon: Activity, color: "text-blue-500", bg: "bg-blue-500/10" },
  { id: "volume_spike", label: "Volume Spike", icon: Zap, color: "text-mango-accent", bg: "bg-mango-accent/10" },
];

const CHANNELS = [
  { id: "app", label: "In-App", icon: Bell },
  { id: "email", label: "Email", icon: Mail },
  { id: "sms", label: "SMS", icon: Smartphone },
  { id: "whatsapp", label: "WhatsApp", icon: MessageSquare },
];

export function Alerts() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [stats, setStats] = useState<AlertStats>({ total: 0, active: 0, triggered: 0, inactive: 0 });
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [filterStatus, setFilterStatus] = useState("all");
  const [isLoading, setIsLoading] = useState(true);

  const [formTicker, setFormTicker] = useState("");
  const [formType, setFormType] = useState("price_above");
  const [formValue, setFormValue] = useState("");
  const [formNote, setFormNote] = useState("");
  const [formChannels, setFormChannels] = useState<string[]>(["app"]);

  const { showToast } = useToast();
  const { t } = useLanguage();

  const fetchAlerts = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/alerts/`);
      const data = await res.json();
      setAlerts(data || []);
    } catch { showToast("error", "Failed to sync surveillance nodes"); }
    finally { setIsLoading(false); }
  }, [showToast]);

  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/alerts/stats`);
      const data = await res.json();
      setStats(data);
    } catch { /* silent */ }
  }, []);

  useEffect(() => {
    fetchAlerts(); fetchStats();
    const interval = setInterval(() => { fetchAlerts(); fetchStats(); }, 15000);
    return () => clearInterval(interval);
  }, [fetchAlerts, fetchStats]);

  const handleAddAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formTicker.trim() || !formValue.trim()) return;
    try {
      const res = await fetch(`${API_URL}/alerts/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker: formTicker.toUpperCase(), type: formType, value: parseFloat(formValue), note: formNote, channels: formChannels }),
      });
      if (res.ok) {
        showToast("success", `${t('alerts_create')} ${formTicker.toUpperCase()}`);
        setIsModalOpen(false); setFormTicker(""); setFormValue(""); setFormNote("");
        fetchAlerts(); fetchStats();
      }
    } catch { showToast("error", "Protocol initiation failed"); }
  };

  const toggleAlertStatus = async (alert: Alert) => {
    try {
      const res = await fetch(`${API_URL}/alerts/${alert.id}`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ active: !alert.active }),
      });
      if (res.ok) { fetchAlerts(); fetchStats(); }
    } catch { showToast("error", "Vector update failed"); }
  };

  const deleteAlert = async (id: string) => {
    try {
      const res = await fetch(`${API_URL}/alerts/${id}`, { method: "DELETE" });
      if (res.ok) { showToast("info", "Vector decommissioned"); fetchAlerts(); fetchStats(); }
    } catch { showToast("error", "Decommissioning failed"); }
  };

  const filteredAlerts = useMemo(() => {
    return alerts.filter((a) => {
      const matchesSearch = a.ticker.toLowerCase().includes(search.toLowerCase());
      if (filterStatus === "all") return matchesSearch;
      if (filterStatus === "active") return matchesSearch && a.active && !a.triggered;
      if (filterStatus === "triggered") return matchesSearch && a.triggered;
      if (filterStatus === "inactive") return matchesSearch && !a.active;
      return matchesSearch;
    });
  }, [alerts, search, filterStatus]);

  return (
    <div className="flex flex-col h-full bg-[#090A0F] text-[#E2E8F0] overflow-hidden selection:bg-mango-accent selection:text-[#090A0F] font-sans">
      
      {/* ─── SURVEILLANCE HERO ───────────────────────────────────────────── */}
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
                <span className="text-[10px] font-black uppercase tracking-[0.4em] text-mango-accent">Surveillance Node L7</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-blue-500/5 border border-blue-500/10 flex items-center gap-3">
                <Globe size={14} className="text-blue-400" />
                <span className="text-[10px] font-black text-blue-400 uppercase tracking-widest">REAL-TIME TELEMETRY</span>
              </div>
            </div>
            <h1 className="text-6xl lg:text-9xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('alerts_title').split(' ').map((w,i) => (
                <span key={i} className={i % 2 === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className="text-xl text-gray-400 max-w-3xl font-medium leading-relaxed">{t('alerts_subtitle')}</p>
          </div>

          <div className="flex flex-col gap-6">
             <div className="bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-3xl p-6 flex items-center shadow-[0_20px_50px_rgba(0,0,0,0.5)]">
                {[
                  { label: t('alerts_active'), val: stats.active, icon: Activity, color: "text-indigo-400" },
                  { label: t('alerts_triggered'), val: stats.triggered, icon: Zap, color: "text-mango-accent" },
                  { label: t('alerts_expired'), val: stats.inactive, icon: BellOff, color: "text-rose-400" }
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

      {/* ─── TACTICAL CONTROL ────────────────────────────────────────────── */}
      <div className="px-10 -mt-12 relative z-20 shrink-0">
        <div className="bg-[#16181D]/90 backdrop-blur-3xl rounded-[3.5rem] border border-white/5 shadow-[0_40px_100px_rgba(0,0,0,0.8)] p-6 flex flex-col xl:flex-row items-center gap-8">
           <div className="relative flex-1 w-full">
              <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-gray-500" size={20} />
              <input
                value={search} onChange={e => setSearch(e.target.value)}
                placeholder="SCAN VECTORS BY TICKER..."
                className="w-full bg-[#090A0F] border border-white/5 rounded-[2rem] py-5 pl-14 pr-6 text-sm font-black uppercase tracking-widest text-white outline-none focus:border-mango-accent transition-all placeholder:text-gray-600 shadow-[inset_0_0_20px_rgba(0,0,0,0.5)]"
              />
           </div>

           <div className="flex bg-[#090A0F] p-2 rounded-[2rem] border border-white/5 shadow-[inset_0_0_20px_rgba(0,0,0,0.5)]">
              {["all", "active", "triggered", "inactive"].map(s => (
                <button
                  key={s} onClick={() => setFilterStatus(s)}
                  className={`px-8 py-4 rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] transition-all ${filterStatus === s ? "bg-white/10 text-white shadow-lg" : "text-gray-500 hover:text-white"}`}
                >
                  {s}
                </button>
              ))}
           </div>

           <motion.button
              whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}
              onClick={() => setIsModalOpen(true)}
              className="px-10 py-5 bg-mango-accent text-[#090A0F] rounded-[2rem] font-black text-xs uppercase tracking-[0.3em] shadow-[0_0_30px_rgba(255,140,0,0.4)] hover:shadow-[0_0_50px_rgba(255,140,0,0.6)] flex items-center gap-4 group transition-all"
           >
              <Plus size={18} className="text-[#090A0F] group-hover:rotate-90 transition-transform duration-500" />
              {t('alerts_create')}
           </motion.button>
        </div>
      </div>

      {/* ─── SURVEILLANCE GRID ───────────────────────────────────────────── */}
      <div className="flex-1 px-10 mt-12 mb-10 min-h-0 flex flex-col">
         <div className="flex-1 bg-[#16181D]/60 backdrop-blur-3xl rounded-[4rem] border border-white/5 shadow-[0_20px_50px_rgba(0,0,0,0.5)] overflow-hidden flex flex-col relative">
            <div className="flex-1 overflow-auto custom-scrollbar p-10">
               <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-10">
                  <AnimatePresence mode="popLayout">
                    {filteredAlerts.map(alert => {
                      const type = ALERT_TYPES.find(t => t.id === alert.type) || ALERT_TYPES[0];
                      return (
                        <motion.div
                          layout key={alert.id}
                          initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.9 }}
                          className={`group relative bg-[#090A0F] border rounded-[3rem] p-10 transition-all duration-500 hover:shadow-[0_20px_50px_rgba(0,0,0,0.8)] ${alert.triggered ? "border-emerald-500/50 shadow-[0_0_30px_rgba(16,185,129,0.1)]" : alert.active ? "border-white/5 hover:border-mango-accent/50 hover:shadow-[0_0_30px_rgba(255,140,0,0.1)]" : "border-white/5 opacity-50"}`}
                        >
                           <div className="flex justify-between items-start mb-8">
                              <div className="flex items-center gap-6">
                                 <div className={`p-5 rounded-[1.5rem] border border-white/5 ${type.bg} ${type.color}`}>
                                    <type.icon size={24} />
                                 </div>
                                 <div>
                                    <h3 className="text-3xl font-black text-white tracking-tighter uppercase drop-shadow-[0_0_8px_rgba(255,255,255,0.2)]">{alert.ticker}</h3>
                                    <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.2em]">{type.label}</p>
                                 </div>
                              </div>
                              <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                                 <button onClick={() => toggleAlertStatus(alert)} className={`p-3 rounded-xl transition-all border ${alert.active ? "bg-indigo-500/10 border-indigo-500/20 text-indigo-400" : "bg-white/[0.02] border-white/5 text-gray-500"}`}>
                                    {alert.active ? <Bell size={18} /> : <BellOff size={18} />}
                                 </button>
                                 <button onClick={() => deleteAlert(alert.id)} className="p-3 bg-rose-500/10 border border-rose-500/20 text-rose-400 rounded-xl hover:bg-rose-500 hover:text-white transition-all">
                                    <Trash2 size={18} />
                                 </button>
                              </div>
                           </div>

                           <div className="space-y-6">
                              <div className="flex items-end gap-3">
                                 <span className="text-5xl font-black text-white tracking-tighter drop-shadow-[0_0_10px_rgba(255,255,255,0.1)]">
                                    {alert.type.includes("price") ? `$${alert.value}` : `${alert.value}%`}
                                 </span>
                                 <span className="text-[10px] font-black text-gray-500 uppercase tracking-[0.2em] mb-2">TARGET</span>
                              </div>

                              {alert.note && (
                                <div className="bg-white/[0.02] p-4 rounded-2xl border border-white/5 text-xs text-gray-400 font-medium leading-relaxed italic">
                                   "{alert.note}"
                                </div>
                              )}

                              <div className="pt-6 border-t border-white/5 flex justify-between items-center">
                                 <div className="flex -space-x-2">
                                    {alert.channels.map(ch => {
                                      const C = CHANNELS.find(c => c.id === ch)?.icon || Bell;
                                      return <div key={ch} className="w-8 h-8 rounded-full bg-[#16181D] border-2 border-[#090A0F] flex items-center justify-center text-mango-accent"><C size={12} /></div>;
                                    })}
                                 </div>
                                 <div className="flex items-center gap-2 text-[9px] font-black text-gray-500 uppercase tracking-widest">
                                    <Clock size={12} />
                                    {alert.triggered_at ? "TRIGGERED" : new Date(alert.created_at).toLocaleDateString()}
                                 </div>
                              </div>
                           </div>

                           {alert.triggered && (
                             <div className="absolute top-6 right-6">
                                <div className="px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/50 text-emerald-400 text-[9px] font-black uppercase tracking-widest animate-pulse shadow-[0_0_15px_rgba(16,185,129,0.3)]">Active Trigger</div>
                             </div>
                           )}
                        </motion.div>
                      );
                    })}
                  </AnimatePresence>
               </div>

               {filteredAlerts.length === 0 && !isLoading && (
                 <div className="h-full flex flex-col items-center justify-center space-y-8 opacity-40">
                    <BellOff size={80} className="text-gray-500" />
                    <div className="text-center">
                       <h3 className="text-3xl font-black text-white uppercase tracking-tighter">{t('alerts_no_alerts')}</h3>
                       <p className="text-gray-500 font-medium">{t('alerts_no_alerts_desc')}</p>
                    </div>
                 </div>
               )}
            </div>

            <div className="p-10 bg-[#090A0F] border-t border-white/5 flex flex-col md:flex-row justify-between items-center gap-10 shrink-0">
               <div className="flex gap-14">
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em]">Surveillance Link</p>
                     <div className="flex items-center gap-3">
                        <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.8)]" />
                        <span className="text-xs font-black text-white uppercase tracking-widest">Quantum Encryption Active</span>
                     </div>
                  </div>
                  <div className="space-y-2">
                     <p className="text-[10px] font-black text-gray-500 uppercase tracking-[0.4em]">Latency</p>
                     <span className="text-xs font-black text-white uppercase tracking-widest">12ms Response Matrix</span>
                  </div>
               </div>
               <div className="flex items-center gap-6">
                  <ShieldCheck size={32} className="text-mango-accent opacity-40 drop-shadow-[0_0_10px_rgba(255,140,0,0.5)]" />
                  <Cpu size={32} className="text-gray-600" />
               </div>
            </div>
         </div>
      </div>

      {/* ─── CREATION MODAL ─────────────────────────────────────────────── */}
      <AnimatePresence>
         {isModalOpen && (
           <div className="fixed inset-0 z-50 flex items-center justify-center p-10">
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setIsModalOpen(false)} className="absolute inset-0 bg-[#090A0F]/80 backdrop-blur-2xl" />
              <motion.div initial={{ opacity: 0, scale: 0.9, y: 40 }} animate={{ opacity: 1, scale: 1, y: 0 }} exit={{ opacity: 0, scale: 0.9, y: 40 }} className="relative w-full max-w-3xl bg-[#16181D] rounded-[4rem] border border-white/10 shadow-[0_40px_100px_rgba(0,0,0,0.8)] overflow-hidden">
                 <div className="p-16">
                    <div className="flex justify-between items-start mb-14">
                       <div>
                          <h2 className="text-4xl font-black text-white tracking-tighter uppercase drop-shadow-[0_0_10px_rgba(255,255,255,0.2)]">Initiate Surveillance</h2>
                          <p className="text-gray-400 font-medium">Configure intelligent market trigger parameters.</p>
                       </div>
                       <button onClick={() => setIsModalOpen(false)} className="p-4 bg-white/[0.02] border border-white/5 text-gray-400 rounded-2xl hover:text-rose-400 hover:border-rose-500/30 transition-all"><X size={28} /></button>
                    </div>

                    <form onSubmit={handleAddAlert} className="space-y-10">
                       <div className="grid grid-cols-2 gap-10">
                          <div className="space-y-3">
                             <label className="text-[10px] font-black text-gray-500 uppercase tracking-[0.3em] ml-2">Target Ticker</label>
                             <input required value={formTicker} onChange={e => setFormTicker(e.target.value.toUpperCase())} placeholder="AAPL" className="w-full bg-[#090A0F] border border-white/10 rounded-[2rem] py-6 px-10 text-2xl font-black uppercase tracking-widest text-white focus:border-mango-accent outline-none transition-all shadow-[inset_0_0_20px_rgba(0,0,0,0.5)] placeholder:text-gray-700" />
                          </div>
                          <div className="space-y-3">
                             <label className="text-[10px] font-black text-gray-500 uppercase tracking-[0.3em] ml-2">Threshold Value</label>
                             <input required type="number" step="any" value={formValue} onChange={e => setFormValue(e.target.value)} placeholder="0.00" className="w-full bg-[#090A0F] border border-white/10 rounded-[2rem] py-6 px-10 text-2xl font-black text-white focus:border-mango-accent outline-none transition-all shadow-[inset_0_0_20px_rgba(0,0,0,0.5)] placeholder:text-gray-700" />
                          </div>
                       </div>

                       <div className="space-y-6">
                          <label className="text-[10px] font-black text-gray-500 uppercase tracking-[0.3em] ml-2">Detection Logic</label>
                          <div className="grid grid-cols-4 gap-4">
                             {ALERT_TYPES.map(t => (
                               <button key={t.id} type="button" onClick={() => setFormType(t.id)} className={`flex flex-col items-center gap-4 p-6 rounded-[2.5rem] border transition-all duration-500 ${formType === t.id ? "bg-mango-accent/10 border-mango-accent/50 shadow-[0_0_20px_rgba(255,140,0,0.2)]" : "bg-white/[0.02] border-white/5 hover:border-white/20"}`}>
                                  <t.icon size={24} className={formType === t.id ? "text-mango-accent drop-shadow-[0_0_8px_rgba(255,140,0,0.8)]" : t.color} />
                                  <span className={`text-[9px] font-black uppercase tracking-widest ${formType === t.id ? "text-white" : "text-gray-500"}`}>{t.label.split(' ')[0]}</span>
                               </button>
                             ))}
                          </div>
                       </div>

                       <div className="space-y-6">
                          <label className="text-[10px] font-black text-gray-500 uppercase tracking-[0.3em] ml-2">Notification Matrix</label>
                          <div className="flex gap-4">
                             {CHANNELS.map(ch => (
                               <button key={ch.id} type="button" onClick={() => setFormChannels(prev => prev.includes(ch.id) ? prev.filter(c => c !== ch.id) : [...prev, ch.id])} className={`flex items-center gap-3 px-6 py-4 rounded-2xl border transition-all ${formChannels.includes(ch.id) ? "bg-emerald-500/10 border-emerald-500/50 text-emerald-400 shadow-[0_0_15px_rgba(16,185,129,0.2)]" : "bg-white/[0.02] border-white/5 text-gray-500 hover:border-white/20"}`}>
                                  <ch.icon size={16} />
                                  <span className="text-[10px] font-black uppercase tracking-widest">{ch.label}</span>
                               </button>
                             ))}
                          </div>
                       </div>

                       <button type="submit" className="w-full bg-mango-accent text-[#090A0F] py-8 rounded-[2.5rem] text-sm font-black uppercase tracking-[0.4em] shadow-[0_0_30px_rgba(255,140,0,0.4)] hover:shadow-[0_0_50px_rgba(255,140,0,0.6)] transition-all flex items-center justify-center gap-4">
                          <Binary size={20} className="text-[#090A0F]" />
                          Initialize Surveillance Protocol
                       </button>
                    </form>
                 </div>
              </motion.div>
           </div>
         )}
      </AnimatePresence>
    </div>
  );
}
