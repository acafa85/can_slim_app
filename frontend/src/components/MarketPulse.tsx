"use client";

import React, { useState, useEffect, useCallback, useMemo } from "react";
import axios from "axios";
import { 
  TrendingUp, 
  TrendingDown, 
  Activity, 
  BarChart3, 
  Clock, 
  Crosshair,
  Server,
  Layers,
  Globe,
  Zap,
  Shield,
  Search,
  Maximize2,
  RefreshCcw,
  Wifi
} from "lucide-react";
import { 
  Area, 
  AreaChart, 
  ResponsiveContainer, 
  YAxis,
  Tooltip
} from "recharts";
import { motion, AnimatePresence } from "framer-motion";
import { StockLogo } from "./StockLogo";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface IEXMover {
  ticker: string;
  name: string;
  price: number;
  change: number;
  change_percent: number;
  volume: number;
  image: string;
  lastSaleTimestamp: number;
}

interface IEXQuote {
  ticker: string;
  name: string;
  logo: string;
  last: number;
  bidPrice: number;
  bidSize: number;
  askPrice: number;
  askSize: number;
  mid: number;
  volume: number;
  change: number;
  change_percent: number;
  lastSaleTimestamp: number;
}

export function MarketPulse() {
  const { region } = useView();
  const { t } = useLanguage();
  const [movers, setMovers] = useState<{ gainers: IEXMover[], losers: IEXMover[], active: IEXMover[] }>({
    gainers: [],
    losers: [],
    active: []
  });
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [liveQuote, setLiveQuote] = useState<IEXQuote | null>(null);
  const [ping, setPing] = useState<number>(0);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const fetchMovers = useCallback(async () => {
    const start = Date.now();
    setIsRefreshing(true);
    try {
      const res = await axios.get(`${API_URL}/iex/top-movers`);
      if (res.data.status === "success") {
        setMovers(res.data.data);
        setLastUpdate(new Date());
        setPing(Date.now() - start);
      }
    } catch (err) {
      console.error("IEX Movers fetch failed", err);
    } finally {
      setTimeout(() => setIsRefreshing(false), 500);
    }
  }, []);

  const fetchQuote = useCallback(async (ticker: string) => {
    try {
      const res = await axios.get(`${API_URL}/iex/quote/${ticker}`);
      if (res.data.status === "success") {
        setLiveQuote(res.data.data);
      }
    } catch (err) {
      console.error("IEX Quote fetch failed", err);
    }
  }, []);

  useEffect(() => {
    if (region !== "US" && region !== "GLOBAL") return;
    fetchMovers();
    const interval = setInterval(fetchMovers, 5000); 
    return () => clearInterval(interval);
  }, [fetchMovers, region]);

  useEffect(() => {
    if (selectedTicker && (region === "US" || region === "GLOBAL")) {
      setLiveQuote(null);
      fetchQuote(selectedTicker);
      const interval = setInterval(() => fetchQuote(selectedTicker), 2000);
      return () => clearInterval(interval);
    }
  }, [selectedTicker, fetchQuote, region]);

  const totalVolume = useMemo(() => {
    return movers.active.reduce((acc, curr) => acc + (curr.volume || 0), 0);
  }, [movers.active]);

  const marketMood = useMemo(() => {
    const gainersCount = movers.gainers.length;
    const losersCount = movers.losers.length;
    if (gainersCount > losersCount + 3) return "BULLISH";
    if (losersCount > gainersCount + 3) return "BEARISH";
    return "NEUTRAL";
  }, [movers]);

  if (region !== "US" && region !== "GLOBAL") {
    return (
      <div className="p-8 lg:p-12 flex flex-col items-center justify-center min-h-[70vh] text-center space-y-8 bg-mango-bg">
        <motion.div 
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          className="w-32 h-32 rounded-3xl bg-gradient-to-br from-mango-accent/20 to-transparent flex items-center justify-center border border-mango-accent/30 shadow-[0_0_50px_rgba(255,140,0,0.15)] relative overflow-hidden group"
        >
          <div className="absolute inset-0 bg-mango-accent/5 animate-pulse" />
          <Globe size={56} className="text-mango-accent relative z-10 group-hover:rotate-12 transition-transform duration-500" />
        </motion.div>
        <div className="space-y-4 max-w-xl">
          <h2 className="text-4xl font-black text-mango-primary uppercase tracking-tighter">Region Lock: IEX Feed</h2>
          <p className="text-[#A07820] text-lg font-medium leading-relaxed">
            Market Pulse utilizes direct <span className="text-mango-accent">IEX Cloud L1</span> protocols. 
            Switch to <span className="text-mango-primary font-bold border-b border-mango-accent">United States</span> to initialize live order flow tracking.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-4 lg:p-8 space-y-8 min-h-screen bg-mango-bg text-mango-primary selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* --- Quantum Hero Header --- */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative rounded-[2.5rem] bg-mango-card p-8 lg:p-12 overflow-hidden border border-mango-border shadow-2xl"
      >
        <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-mango-accent/5 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-[300px] h-[300px] bg-blue-500/5 blur-[100px] rounded-full translate-y-1/2 -translate-x-1/3 pointer-events-none" />
        
        <div className="relative z-10 flex flex-col xl:flex-row justify-between items-start xl:items-center gap-12">
          <div className="space-y-6 max-w-3xl">
            <div className="flex flex-wrap items-center gap-3">
              <div className="inline-flex items-center gap-2.5 px-3 py-1.5 rounded-full bg-mango-accent/10 border border-mango-accent/20">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-mango-accent opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-mango-accent"></span>
                </span>
                <span className="text-[10px] font-black uppercase tracking-widest text-mango-accent">
                  Live IEX-TOPS Nexus
                </span>
              </div>
              <div className="px-3 py-1.5 rounded-full bg-mango-card-elevated/50 border border-mango-border flex items-center gap-2">
                <Wifi size={10} className="text-blue-400" />
                <span className="text-[10px] font-bold text-blue-400 uppercase tracking-widest">{ping}ms Latency</span>
              </div>
              <button 
                onClick={fetchMovers}
                className={`p-1.5 rounded-full bg-mango-card-elevated/50 border border-mango-border hover:bg-mango-card-elevated transition-colors ${isRefreshing ? 'animate-spin' : ''}`}
              >
                <RefreshCcw size={12} className="text-[#A07820]" />
              </button>
            </div>
            
            <h1 className="text-5xl lg:text-7xl font-black tracking-tighter text-mango-primary">
              Market <span className="text-transparent bg-clip-text bg-gradient-to-r from-mango-accent via-[#FFD700] to-mango-accent animate-gradient-x">Pulse</span>.
            </h1>
            
            <p className="text-lg text-[#A07820] max-w-2xl font-medium leading-relaxed">
              Decoding real-time liquidity vortices and institutional order flow. 
              Monitor sub-second price discovery across the United States exchange network.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 w-full xl:w-auto">
             <div className="bg-mango-card-elevated p-6 rounded-[2rem] border border-mango-border shadow-xl group hover:border-mango-accent/30 transition-all duration-500">
                <div className="flex items-center justify-between mb-4">
                   <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.2em]">Aggregated Volume</p>
                   <div className="p-2 bg-mango-accent/10 rounded-xl group-hover:scale-110 transition-transform">
                    <BarChart3 size={16} className="text-mango-accent" />
                   </div>
                </div>
                <div className="flex items-baseline gap-1">
                  <p className="text-4xl font-black text-mango-primary tabular-nums tracking-tighter">
                    {(totalVolume / 1000000).toFixed(2)}
                  </p>
                  <span className="text-xl font-bold text-[#8B6914]">M</span>
                </div>
                <div className="mt-3 w-full h-1 bg-mango-card-elevated/50 rounded-full overflow-hidden">
                  <motion.div 
                    initial={{ width: 0 }}
                    animate={{ width: "70%" }}
                    className="h-full bg-mango-accent"
                  />
                </div>
             </div>
             
             <div className="bg-mango-card-elevated p-6 rounded-[2rem] border border-mango-border shadow-xl group hover:border-mango-border transition-all duration-500">
                <div className="flex items-center justify-between mb-4">
                   <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.2em]">Market Sentiment</p>
                   <div className={`p-2 rounded-xl group-hover:scale-110 transition-transform ${
                     marketMood === 'BULLISH' ? 'bg-mango-success/10' : marketMood === 'BEARISH' ? 'bg-mango-error/10' : 'bg-gray-500/10'
                   }`}>
                    <Activity size={16} className={marketMood === 'BULLISH' ? 'text-mango-success' : marketMood === 'BEARISH' ? 'text-mango-error' : 'text-[#A07820]'} />
                   </div>
                </div>
                <p className={`text-4xl font-black tracking-tighter ${
                  marketMood === 'BULLISH' ? 'text-mango-success shadow-mango-success/10' : 
                  marketMood === 'BEARISH' ? 'text-mango-error shadow-mango-error/10' : 
                  'text-mango-primary'
                }`}>
                   {marketMood}
                </p>
                <p className="text-[10px] font-bold text-[#8B6914] uppercase tracking-widest mt-2">IEX Aggregate Bias</p>
             </div>
          </div>
        </div>
      </motion.div>

      {/* --- Live Ticker Ribbon --- */}
      <div className="relative h-14 bg-mango-card border-y border-mango-border overflow-hidden flex items-center shadow-inner">
         <div className="absolute inset-y-0 left-0 w-32 bg-gradient-to-r from-mango-bg to-transparent z-10" />
         <div className="absolute inset-y-0 right-0 w-32 bg-gradient-to-l from-mango-bg to-transparent z-10" />
         
         <div className="flex whitespace-nowrap animate-marquee-slow hover:pause-animation">
            {[...(movers?.gainers || []), ...(movers?.losers || []), ...(movers?.active || [])].map((m, idx) => (
              <div 
                key={`tape-${m.ticker}-${idx}`} 
                onClick={() => setSelectedTicker(m.ticker)}
                className="flex items-center gap-4 px-8 border-r border-mango-border group cursor-pointer hover:bg-mango-card-elevated/50 transition-colors"
              >
                 <div className="w-6 h-6 rounded-md bg-mango-card-elevated/50 flex items-center justify-center p-1">
                    <StockLogo symbol={m.ticker} size="small" />
                 </div>
                 <span className="text-xs font-black text-mango-primary group-hover:text-mango-accent transition-colors tracking-widest">{m.ticker}</span>
                 <span className={`text-xs font-mono font-bold ${(m.change_percent ?? 0) >= 0 ? "text-mango-success" : "text-mango-error"}`}>
                   {(m.change_percent ?? 0) >= 0 ? "▲" : "▼"} {Math.abs(m.change_percent ?? 0).toFixed(2)}%
                 </span>
                 <span className="text-xs font-mono text-[#8B6914]">${(m.price ?? 0).toFixed(2)}</span>
              </div>
            ))}
         </div>
      </div>

      {/* --- Main Intelligence Columns --- */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
         <PulseColumn 
            title="Surge Scanners" 
            subtitle="IEX Top Gainers"
            accentColor="var(--mango-success)"
            icon={<TrendingUp size={20} />} 
            movers={movers.gainers} 
            onSelect={setSelectedTicker}
         />
         <PulseColumn 
            title="Gravity Alerts" 
            subtitle="IEX Top Losers"
            accentColor="var(--mango-error)"
            icon={<TrendingDown size={20} />} 
            movers={movers.losers} 
            onSelect={setSelectedTicker}
         />
         <PulseColumn 
            title="Liquidity Flux" 
            subtitle="High Volume Nodes"
            accentColor="#6366f1"
            icon={<Layers size={20} />} 
            movers={movers.active} 
            onSelect={setSelectedTicker}
         />
      </div>

      {/* --- Real-time Modals --- */}
      <AnimatePresence>
        {selectedTicker && (
          <QuantumLiveModal 
            ticker={selectedTicker} 
            quote={liveQuote} 
            onClose={() => setSelectedTicker(null)} 
          />
        )}
      </AnimatePresence>

    </div>
  );
}

function PulseColumn({ title, subtitle, accentColor, icon, movers, onSelect }: { 
  title: string, 
  subtitle: string,
  accentColor: string,
  icon: React.ReactNode, 
  movers: IEXMover[], 
  onSelect: (ticker: string) => void
}) {
  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-mango-card rounded-[2.5rem] border border-mango-border flex flex-col h-[750px] shadow-2xl relative overflow-hidden group/col"
    >
       <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-white/10 to-transparent opacity-50" />
       
       {/* Column Header */}
       <div className="p-8 border-b border-mango-border bg-gradient-to-b from-mango-card-elevated/30 to-transparent">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
               <div 
                 className="p-3 rounded-2xl border transition-all duration-500 shadow-lg"
                 style={{ 
                   backgroundColor: `${accentColor}15`, 
                   borderColor: `${accentColor}30`,
                   color: accentColor,
                   boxShadow: `0 0 20px ${accentColor}10`
                 }}
               >
                  {icon}
               </div>
               <div>
                  <h3 className="text-lg font-black text-mango-primary uppercase tracking-tighter">{title}</h3>
                  <p className="text-[10px] font-bold text-[#8B6914] uppercase tracking-[0.2em] mt-0.5">{subtitle}</p>
               </div>
            </div>
            <div className="flex -space-x-2">
              {movers.slice(0, 3).map((m) => (
                <div key={`avatar-${m.ticker}`} className="w-6 h-6 rounded-full bg-mango-bg border border-mango-border p-1">
                  <StockLogo symbol={m.ticker} size="small" />
                </div>
              ))}
            </div>
          </div>
       </div>

       {/* Scannable List */}
       <div className="flex-1 overflow-y-auto custom-scrollbar p-4 space-y-3">
          {movers.map((m, idx) => (
             <motion.div 
               initial={{ opacity: 0, x: -10 }}
               animate={{ opacity: 1, x: 0 }}
               transition={{ delay: idx * 0.04 }}
               key={m.ticker} 
               onClick={() => onSelect(m.ticker)}
               className="group flex items-center justify-between p-5 bg-mango-card-elevated border border-mango-border/30 rounded-[1.5rem] hover:border-mango-border hover:bg-mango-card-elevated/80 cursor-pointer transition-all duration-300 relative overflow-hidden"
             >
                <div 
                  className="absolute left-0 top-0 w-1 h-full opacity-0 group-hover:opacity-100 transition-opacity"
                  style={{ backgroundColor: accentColor }}
                />
                
                <div className="flex items-center gap-5 relative z-10">
                   <div className="w-12 h-12 rounded-2xl bg-mango-bg border border-mango-border flex items-center justify-center p-2 group-hover:scale-110 transition-transform duration-500 shadow-inner">
                      <StockLogo symbol={m.ticker} size="medium" />
                   </div>
                   <div>
                      <p className="font-black text-base text-mango-primary group-hover:text-mango-accent transition-colors tracking-tighter">{m.ticker}</p>
                      <p className="text-[11px] text-[#8B6914] font-bold truncate max-w-[100px] uppercase">{m.name}</p>
                   </div>
                </div>
                
                <div className="text-right relative z-10">
                   <p className="text-base font-mono font-black text-mango-primary">${(m.price ?? 0).toFixed(2)}</p>
                   <div className={`mt-1 flex items-center justify-end gap-1.5 ${
                      (m.change_percent ?? 0) >= 0 ? "text-mango-success" : "text-mango-error"
                   }`}>
                      <span className="text-[10px] font-mono font-black">
                        {(m.change_percent ?? 0) >= 0 ? "+" : ""}{(m.change_percent ?? 0).toFixed(2)}%
                      </span>
                   </div>
                </div>
             </motion.div>
          ))}
          
          {movers.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center space-y-4 opacity-40">
               <div className="w-12 h-12 rounded-full border-2 border-mango-border border-t-mango-accent animate-spin" />
               <p className="text-[10px] font-black uppercase tracking-[0.3em]">Synching Stream</p>
            </div>
          )}
       </div>
    </motion.div>
  );
}

function QuantumLiveModal({ ticker, quote, onClose }: { ticker: string, quote: IEXQuote | null, onClose: () => void }) {
  const [sparkData, setSparkData] = useState<{time: string, value: number}[]>([]);
  
  useEffect(() => {
    if (quote?.last) {
      const now = new Date().toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
      setSparkData(prev => {
        const newData = [...prev, { time: now, value: quote.last }];
        if (newData.length > 30) return newData.slice(newData.length - 30);
        return newData;
      });
    }
  }, [quote?.last]);

  return (
    <motion.div 
      initial={{ opacity: 0 }} 
      animate={{ opacity: 1 }} 
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-[100] flex items-center justify-center p-4 lg:p-8 overflow-hidden"
    >
       <div className="absolute inset-0 bg-black/90 backdrop-blur-2xl" onClick={onClose} />
       
       {/* Ambient Glows */}
       <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-mango-accent/5 blur-[150px] rounded-full pointer-events-none" />
       
       <motion.div 
         initial={{ scale: 0.9, opacity: 0, y: 30 }}
         animate={{ scale: 1, opacity: 1, y: 0 }}
         exit={{ scale: 0.9, opacity: 0, y: 30 }}
         className="bg-mango-card w-full max-w-6xl rounded-[3rem] shadow-[0_0_100px_rgba(0,0,0,0.8)] relative z-10 border border-mango-border flex flex-col overflow-hidden max-h-[90vh]"
       >
          <button 
            onClick={onClose}
            className="absolute top-8 right-8 z-20 w-10 h-10 rounded-full bg-mango-card-elevated/50 border border-mango-border flex items-center justify-center hover:bg-mango-card-elevated transition-colors"
          >
            <span className="text-xl font-light">×</span>
          </button>

          {!quote ? (
             <div className="h-[600px] flex flex-col items-center justify-center space-y-8">
                <div className="relative w-20 h-20">
                  <div className="absolute inset-0 rounded-full border-b-2 border-mango-accent animate-spin" />
                  <div className="absolute inset-2 rounded-full border-t-2 border-blue-500 animate-spin-slow" />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <Zap size={24} className="text-mango-accent animate-pulse" />
                  </div>
                </div>
                <div className="text-center">
                  <p className="text-xl font-black text-mango-primary uppercase tracking-tighter">Initializing Nexus Stream</p>
                  <p className="text-sm font-bold text-[#8B6914] mt-2 uppercase tracking-widest">Awaiting Direct Tick from {ticker}</p>
                </div>
             </div>
          ) : (
             <>
                {/* Modal Header */}
                <div className="p-10 border-b border-mango-border bg-gradient-to-b from-mango-card-elevated/30 to-transparent flex flex-col lg:flex-row justify-between items-center gap-10">
                   <div className="flex items-center gap-8">
                      <div className="w-24 h-24 bg-white rounded-[2rem] p-3 shadow-2xl ring-4 ring-white/5 group hover:rotate-6 transition-transform duration-500">
                         <StockLogo symbol={ticker} size="large" />
                      </div>
                      <div>
                         <div className="flex items-center gap-4">
                            <h2 className="text-5xl font-black text-mango-primary tracking-tighter">{ticker}</h2>
                            <span className="px-3 py-1 bg-mango-accent/10 border border-mango-accent/20 rounded-full text-[10px] font-black text-mango-accent uppercase tracking-[0.2em] shadow-[0_0_15px_rgba(255,140,0,0.1)]">
                               Institutional L1
                            </span>
                         </div>
                         <p className="text-base text-[#A07820] font-bold mt-2 uppercase tracking-wide">{quote.name}</p>
                      </div>
                   </div>
                   
                   <div className="text-center lg:text-right">
                      <p className="text-[11px] font-black text-[#8B6914] uppercase tracking-[0.3em] mb-2">Live Execution Price</p>
                      <div className="flex flex-col items-center lg:items-end">
                         <span className="text-7xl font-mono font-black text-mango-primary tracking-tighter drop-shadow-2xl">
                            ${(quote.last ?? 0).toFixed(2)}
                         </span>
                         <div className={`mt-2 px-4 py-1.5 rounded-full text-base font-mono font-black border-2 flex items-center gap-2 ${
                           (quote.change ?? 0) >= 0 
                           ? "bg-mango-success/10 text-mango-success border-mango-success/20 shadow-[0_0_20px_rgba(255,140,0,0.1)]" 
                           : "bg-mango-error/10 text-mango-error border-mango-error/20 shadow-[0_0_20px_rgba(255,75,75,0.1)]"
                         }`}>
                            {(quote.change ?? 0) >= 0 ? "▲" : "▼"} {Math.abs(quote.change ?? 0).toFixed(2)} ({(quote.change_percent ?? 0).toFixed(2)}%)
                         </div>
                      </div>
                   </div>
                </div>

                {/* Modal Content */}
                <div className="flex-1 p-10 grid grid-cols-1 lg:grid-cols-3 gap-10 overflow-y-auto custom-scrollbar">
                   
                   {/* Col 1: Depth & Metrics */}
                   <div className="space-y-8">
                      <div>
                        <div className="flex items-center gap-3 mb-6">
                           <Crosshair size={16} className="text-mango-accent" />
                           <h4 className="text-xs font-black text-mango-primary uppercase tracking-[0.3em]">Order Depth Monitoring</h4>
                        </div>
                        
                        <div className="space-y-4">
                           <div className="bg-mango-card-elevated border border-mango-success/20 rounded-[2rem] p-6 relative overflow-hidden group">
                              <div className="absolute top-0 right-0 w-24 h-24 bg-mango-success/5 rounded-bl-full group-hover:scale-110 transition-transform duration-700" />
                              <p className="text-[10px] font-black text-mango-success uppercase tracking-[0.2em] mb-4">Inside Bid</p>
                              <p className="text-4xl font-mono font-black text-mango-primary tracking-tighter">
                                 ${(quote.bidPrice ?? quote.last ?? 0).toFixed(2)}
                              </p>
                              <div className="mt-4 flex items-center justify-between">
                                <span className="text-xs font-bold text-[#8B6914] uppercase">Liquidity</span>
                                <span className="text-sm font-mono font-black text-mango-primary">{quote.bidSize || 0} Lot</span>
                              </div>
                           </div>
                           
                           <div className="bg-mango-card-elevated border border-mango-error/20 rounded-[2rem] p-6 relative overflow-hidden group">
                              <div className="absolute top-0 left-0 w-24 h-24 bg-mango-error/5 rounded-br-full group-hover:scale-110 transition-transform duration-700" />
                              <p className="text-[10px] font-black text-mango-error uppercase tracking-[0.2em] mb-4">Inside Ask</p>
                              <p className="text-4xl font-mono font-black text-mango-primary tracking-tighter">
                                 ${(quote.askPrice ?? quote.last ?? 0).toFixed(2)}
                              </p>
                              <div className="mt-4 flex items-center justify-between">
                                <span className="text-xs font-bold text-[#8B6914] uppercase">Liquidity</span>
                                <span className="text-sm font-mono font-black text-mango-primary">{quote.askSize || 0} Lot</span>
                              </div>
                           </div>
                        </div>
                      </div>

                      <div className="bg-mango-card-elevated border border-mango-border rounded-[2rem] p-8 shadow-inner">
                         <div className="flex justify-between items-center mb-6">
                            <span className="text-[11px] font-black text-[#8B6914] uppercase tracking-[0.2em]">Spread Spread</span>
                            <span className="text-xl font-mono font-black text-mango-primary">
                               ${((quote.askPrice ?? 0) - (quote.bidPrice ?? 0)).toFixed(4)}
                            </span>
                         </div>
                         <div className="w-full h-2 bg-black/50 rounded-full overflow-hidden flex ring-1 ring-white/5">
                            <motion.div 
                              initial={{ width: "0%" }}
                              animate={{ width: "55%" }}
                              className="h-full bg-mango-success/60" 
                            />
                            <div className="h-full bg-[#FF8C00]/8 w-[2%]" />
                            <motion.div 
                              initial={{ width: "0%" }}
                              animate={{ width: "43%" }}
                              className="h-full bg-mango-error/60" 
                            />
                         </div>
                         <div className="flex justify-between mt-4">
                            <span className="text-[10px] font-black text-mango-success/60 uppercase tracking-tighter">Bulls</span>
                            <span className="text-[10px] font-black text-mango-error/60 uppercase tracking-tighter">Bears</span>
                         </div>
                      </div>
                   </div>

                   {/* Col 2 & 3: Live Visualizer */}
                   <div className="lg:col-span-2 space-y-8">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                           <Activity size={16} className="text-blue-400" />
                           <h4 className="text-xs font-black text-mango-primary uppercase tracking-[0.3em]">Quantum Tick Stream</h4>
                        </div>
                        <div className="flex items-center gap-4">
                          <div className="flex items-center gap-2">
                            <div className="w-2 h-2 rounded-full bg-mango-accent animate-pulse" />
                            <span className="text-[10px] font-black text-[#A07820] uppercase">Sub-second Feed</span>
                          </div>
                        </div>
                      </div>

                      <div className="bg-mango-card-elevated border border-mango-border rounded-[3rem] p-8 h-[450px] relative overflow-hidden shadow-2xl">
                         <div className="absolute inset-0 bg-gradient-to-b from-white/[0.02] to-transparent pointer-events-none" />
                         {sparkData.length > 1 ? (
                           <ResponsiveContainer width="100%" height="100%">
                              <AreaChart data={sparkData}>
                                 <defs>
                                    <linearGradient id="modalGradient" x1="0" y1="0" x2="0" y2="1">
                                       <stop offset="0%" stopColor={(quote.change ?? 0) >= 0 ? "var(--mango-success)" : "var(--mango-error)"} stopOpacity={0.2}/>
                                       <stop offset="100%" stopColor={(quote.change ?? 0) >= 0 ? "var(--mango-success)" : "var(--mango-error)"} stopOpacity={0}/>
                                    </linearGradient>
                                 </defs>
                                 <Tooltip 
                                    contentStyle={{ backgroundColor: '#FFF3E0', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
                                    itemStyle={{ color: '#fff', fontWeight: 'bold' }}
                                    labelStyle={{ color: '#666' }}
                                 />
                                 <Area 
                                   type="monotone" 
                                   dataKey="value" 
                                   stroke={(quote.change ?? 0) >= 0 ? "var(--mango-success)" : "var(--mango-error)"} 
                                   strokeWidth={4} 
                                   fill="url(#modalGradient)" 
                                   isAnimationActive={false}
                                 />
                                 <YAxis hide domain={['auto', 'auto']} />
                              </AreaChart>
                           </ResponsiveContainer>
                         ) : (
                           <div className="h-full flex flex-col items-center justify-center space-y-6">
                              <div className="w-16 h-16 border-2 border-mango-border border-t-blue-500 rounded-full animate-spin" />
                              <p className="text-xs font-black text-[#8B6914] uppercase tracking-[0.4em]">Aggregating Ticks</p>
                           </div>
                         )}
                      </div>

                      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                         <div className="bg-mango-card-elevated border border-mango-border rounded-[2rem] p-6 hover:border-mango-border transition-colors">
                            <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.2em] mb-2">Daily Flux</p>
                            <p className="text-2xl font-mono font-black text-mango-primary tracking-tighter">{quote.volume.toLocaleString()}</p>
                            <p className="text-[10px] font-bold text-[#8B6914] mt-1 uppercase">Shares Exchanged</p>
                         </div>
                         <div className="bg-mango-card-elevated border border-mango-border rounded-[2rem] p-6 hover:border-mango-border transition-colors">
                            <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.2em] mb-2">Protocol</p>
                            <div className="flex items-center gap-2">
                              <Server size={14} className="text-mango-accent" />
                              <p className="text-xl font-black text-mango-primary tracking-tighter uppercase">IEX TOPS</p>
                            </div>
                            <p className="text-[10px] font-bold text-[#8B6914] mt-1 uppercase">Direct Node 01</p>
                         </div>
                         <div className="bg-mango-card-elevated border border-mango-border rounded-[2rem] p-6 hover:border-mango-border transition-colors">
                            <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.2em] mb-2">Sync Status</p>
                            <div className="flex items-center gap-2">
                              <div className="w-2 h-2 rounded-full bg-mango-success animate-pulse" />
                              <p className="text-xl font-black text-mango-primary tracking-tighter uppercase">NOMINAL</p>
                            </div>
                            <p className="text-[10px] font-bold text-[#8B6914] mt-1 uppercase">Last Tick {new Date(quote.lastSaleTimestamp || Date.now()).toLocaleTimeString()}</p>
                         </div>
                      </div>
                   </div>
                </div>
             </>
          )}
       </motion.div>
    </motion.div>
  );
}
