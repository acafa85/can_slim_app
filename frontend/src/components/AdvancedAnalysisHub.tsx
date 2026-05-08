"use client";

import React, { useState } from "react";
import { 
  Sparkles, Gem, Target, Zap, Waves, Brain, 
  BarChart3, PieChart, Crown, ArrowUpRight, 
  Search, ShieldCheck, Cpu, Database, Binary,
  ChevronRight, LayoutGrid, Globe, Activity
} from "lucide-react";
import { useView, type View } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { motion } from "framer-motion";
import { GemaTerminal } from "./GemaTerminal";

type AdvancedTab = "hub" | "gema";

interface AnalysisEngine {
  id: string;
  name: string;
  description: string;
  icon: React.ElementType;
  color: string;
  badge: string;
  engineType: string;
  universes: string[];
}

export function AdvancedAnalysisHub() {
  const { setView } = useView();
  const { language, t } = useLanguage();
  const [activeTab, setActiveTab] = useState<AdvancedTab>("hub");

  // Maps engine id → valid View type for navigation
  // Only use views that exist in page.tsx route table
  const ENGINE_VIEW_MAP: Record<string, View> = {
    canslim:        "screener",
    whale:          "topinvestors",
    neural:         "neural",
    momentum:       "trending",      // Trend Pulse → Trending stocks view
    risk:           "marketpulse",
    adr_alpha:      "screener",      // ADR Alpha → Screener (filter by ARG)
    dividend_kings: "dividends",
    high_conviction:"ideas",         // High-Conviction → Trading Ideas
  };

  const engines: AnalysisEngine[] = [
    {
      id: "gema",
      name: language === 'es' ? "La Gema" : "The Gem",
      description: language === 'es'
        ? "Screener avanzado de breakouts y consolidaciones basado en PKScreener. Detecta setups de alta probabilidad."
        : "Advanced breakout and consolidation screener based on PKScreener. Detects high-probability setups.",
      icon: Gem,
      color: "#FF8C00",
      badge: "PRO",
      engineType: "Technical / Momentum",
      universes: ["SP500", "NASDAQ100", "US_ALL", "NYSE_ALL"]
    },
    {
      id: "canslim",
      name: "CAN SLIM Scoring",
      description: language === 'es'
        ? "Evaluación fundamental y técnica basada en la metodología de William O'Neil para líderes de mercado."
        : "Fundamental and technical evaluation based on William O'Neil's methodology for market leaders.",
      icon: Target,
      color: "#fbbf24",
      badge: "ELITE",
      engineType: "Fundamental / Growth",
      universes: ["SP500", "NASDAQ100", "US_ALL"]
    },
    {
      id: "whale",
      name: "Whale Tracker",
      description: language === 'es'
        ? "Rastreo de acumulación institucional y movimientos de 'Ballenas' en el mercado de opciones y equity."
        : "Tracking institutional accumulation and 'Whale' movements in options and equity markets.",
      icon: Waves,
      color: "#3b82f6",
      badge: "QUANT",
      engineType: "Flow Analysis",
      universes: ["SP500", "NASDAQ100"]
    },
    {
      id: "neural",
      name: "Neural Intelligence",
      description: language === 'es'
        ? "Reporte impulsado por IA para predicción de precios y sentimiento mediante modelos Transformers."
        : "AI-driven report for price prediction and sentiment using Transformer models.",
      icon: Brain,
      color: "#a855f7",
      badge: "AI",
      engineType: "Predictive Analytics",
      universes: ["TOP_50_US", "CRYPTO_TOP"]
    },
    {
      id: "momentum",
      name: "Trend Pulse",
      description: language === 'es'
        ? "Detección cuantitativa de fuerza de tendencia y fuerza relativa (RSI, Medias, Velocity)."
        : "Quantitative detection of trend strength and relative strength (RSI, MAs, Velocity).",
      icon: Zap,
      color: "#f43f5e",
      badge: "SPEED",
      engineType: "Quantitative",
      universes: ["US_ALL", "CRYPTO_ALL", "FOREX"]
    },
    {
      id: "risk",
      name: "Risk Lab",
      description: language === 'es'
        ? "Evaluación sistemática de riesgo de mercado, volatilidad y correlaciones institucionales."
        : "Systematic evaluation of market risk, volatility, and institutional correlations.",
      icon: ShieldCheck,
      color: "#10b981",
      badge: "STABLE",
      engineType: "Risk Management",
      universes: ["GLOBAL_INDICES", "US_SECTORS"]
    },
    {
      id: "adr_alpha",
      name: "Argentine ADR Alpha",
      description: language === 'es'
        ? "Screener especializado para ADRs Argentinos analizando arbitraje (CCL/MEP) y flujo de fondos local."
        : "Specialized screener for Argentine ADRs analyzing arbitrage (CCL/MEP) and local fund flows.",
      icon: Crown,
      color: "#0ea5e9",
      badge: "LATAM",
      engineType: "Arbitrage / Alpha",
      universes: ["ARG_ADRS", "LATAM_BLUE"]
    },
    {
      id: "dividend_kings",
      name: "Dividend King Screener",
      description: language === 'es'
        ? "Identificación de empresas con dividendos crecientes y flujos de caja ultra-estables (Dividend Aristocrats)."
        : "Identification of companies with growing dividends and ultra-stable cash flows (Dividend Aristocrats).",
      icon: PieChart,
      color: "#ec4899",
      badge: "INCOME",
      engineType: "Cash Flow",
      universes: ["SP500", "US_ALL"]
    },
    {
      id: "high_conviction",
      name: "Top 10 High-Conviction",
      description: language === 'es'
        ? "El 'Holy Grail' de Mango. Combina todos los modelos para extraer los 10 activos con mayor probabilidad de éxito."
        : "Mango's 'Holy Grail'. Combines all models to extract the 10 assets with the highest probability of success.",
      icon: Sparkles,
      color: "#FF8C00",
      badge: "ULTIMATE",
      engineType: "Meta-Analysis",
      universes: ["GLOBAL_CORE"]
    }
  ];

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  const cardVariants = {
    hidden: { y: 20, opacity: 0 },
    visible: {
      y: 0,
      opacity: 1,
      transition: {
        type: "spring",
        stiffness: 100
      }
    }
  };

  const tabs: { id: AdvancedTab; labelKey: string; icon: React.ElementType }[] = [
    { id: "hub", labelKey: "advanced_tab_multifactor", icon: Sparkles },
    { id: "gema", labelKey: "advanced_tab_gema", icon: Gem },
  ];

  if (activeTab === "gema") {
    return (
      <div className="flex flex-col h-full bg-[#FFFAF5] text-[#2D1B06] overflow-hidden selection:bg-mango-accent selection:text-[#2D1B06]">
        {/* Tab Bar */}
        <div className="flex items-center gap-1 px-8 pt-4 pb-0 bg-[#FFF3E0] border-b border-[#FF8C00]/10">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-5 py-3 text-[11px] font-black uppercase tracking-[0.15em] rounded-t-xl border border-b-0 transition-colors ${
                activeTab === tab.id
                  ? "bg-[#FFFAF5] border-[#FF8C00]/15 text-mango-accent"
                  : "bg-transparent border-transparent text-[#8B6914] hover:text-[#2D1B06]"
              }`}
            >
              <tab.icon size={14} />
              {t(tab.labelKey as any)}
            </button>
          ))}
        </div>
        {/* GEMA content */}
        <div className="flex-1 overflow-hidden">
          <GemaTerminal />
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-[#FFFAF5] text-[#2D1B06] overflow-hidden selection:bg-mango-accent selection:text-[#2D1B06]">
      
      {/* Tab Bar */}
      <div className="flex items-center gap-1 px-8 pt-4 pb-0 bg-[#FFF3E0] border-b border-[#FF8C00]/10">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-5 py-3 text-[11px] font-black uppercase tracking-[0.15em] rounded-t-xl border border-b-0 transition-colors ${
              activeTab === tab.id
                ? "bg-[#FFFAF5] border-[#FF8C00]/15 text-mango-accent"
                : "bg-transparent border-transparent text-[#8B6914] hover:text-[#2D1B06]"
            }`}
          >
            <tab.icon size={14} />
            {t(tab.labelKey as any)}
          </button>
        ))}
      </div>

      {/* --- Quantum Hero Header --- */}
      <div className="relative px-8 pt-10 pb-20 bg-[#FFF3E0] border-b border-[#FF8C00]/10 overflow-hidden">
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/5 blur-[150px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        
        <div className="relative z-10 space-y-8">
          <div className="flex flex-wrap items-center gap-4">
            <div className="inline-flex items-center gap-2.5 px-4 py-2 rounded-full bg-mango-accent/10 border border-mango-accent/20">
              <Sparkles size={16} className="text-mango-accent" />
              <span className="text-[11px] font-black uppercase tracking-[0.4em] text-mango-accent">
                Nexus Advanced Intelligence
              </span>
            </div>
            <div className="px-4 py-2 rounded-full bg-[#FF8C00]/5 border border-[#FF8C00]/15 flex items-center gap-2">
              <Database size={12} className="text-blue-400" />
              <span className="text-[11px] font-bold text-blue-400 uppercase tracking-widest">Tiingo IEX Engine L7</span>
            </div>
          </div>
          
          <div className="max-w-4xl">
            <h1 className="text-6xl lg:text-8xl font-black tracking-tighter text-[#2D1B06] leading-[0.9]">
              {t('advanced_title')}
            </h1>
            
            <p className="mt-8 text-xl text-[#8B6914] font-medium leading-relaxed max-w-2xl">
              {language === 'es' 
                ? "Acceda a motores de análisis de nivel institucional. Barrido de universos masivos con latencia ultra baja impulsado por Tiingo IEX y protocolos de Smart Sweep."
                : "Access institutional-grade analysis engines. Mass universe sweeping with ultra-low latency powered by Tiingo IEX and Smart Sweep protocols."}
            </p>
          </div>
        </div>
      </div>

      {/* --- Analysis Grid --- */}
      <div className="flex-1 px-8 -mt-12 mb-10 overflow-auto hide-scrollbar relative z-20">
        <motion.div 
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-8"
        >
          {engines.map((engine) => (
            <motion.div
              key={engine.id}
              variants={cardVariants}
              whileHover={{ y: -8, transition: { duration: 0.2 } }}
              onClick={() => {
                if (engine.id === "gema") {
                  setActiveTab("gema");
                } else {
                  const target = ENGINE_VIEW_MAP[engine.id] ?? "screener";
                  setView(target);
                }
              }}
              className="group relative bg-[#FFF3E0]/80 backdrop-blur-3xl border border-[#FF8C00]/15 rounded-[3rem] p-10 cursor-pointer overflow-hidden shadow-2xl hover:border-mango-accent/40 transition-colors"
            >
              {/* Background Glow */}
              <div 
                className="absolute -top-24 -right-24 w-48 h-48 blur-[80px] rounded-full opacity-0 group-hover:opacity-20 transition-opacity duration-500"
                style={{ backgroundColor: engine.color }}
              />

              <div className="relative z-10 h-full flex flex-col">
                <div className="flex justify-between items-start mb-8">
                  <div 
                    className="w-16 h-16 rounded-[1.5rem] flex items-center justify-center shadow-2xl transition-transform group-hover:scale-110 duration-500"
                    style={{ backgroundColor: `${engine.color}15`, border: `1px solid ${engine.color}30` }}
                  >
                    <engine.icon size={32} style={{ color: engine.color }} />
                  </div>
                  <div className="flex flex-col items-end gap-2">
                    <span className="px-3 py-1 rounded-lg bg-[#FF8C00]/5 border border-[#FF8C00]/15 text-[9px] font-black tracking-widest text-[#2D1B06]/50 uppercase">
                      {engine.badge}
                    </span>
                    <span className="text-[10px] font-black text-mango-accent tracking-tighter uppercase opacity-50 group-hover:opacity-100 transition-opacity">
                      {engine.engineType}
                    </span>
                  </div>
                </div>

                <div className="flex-1">
                  <h3 className="text-3xl font-black text-[#2D1B06] tracking-tighter mb-4 group-hover:text-mango-accent transition-colors">
                    {engine.name}
                  </h3>
                  <p className="text-[#8B6914] font-medium leading-relaxed mb-8">
                    {engine.description}
                  </p>
                </div>

                <div className="space-y-6">
                  <div>
                    <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-[0.3em] mb-4">Supported Universes</p>
                    <div className="flex flex-wrap gap-2">
                      {engine.universes.map(u => (
                        <span key={u} className="px-3 py-1.5 rounded-xl bg-[#FF8C00]/5 border border-[#FF8C00]/10 text-[9px] font-bold text-[#A07820] group-hover:border-white/20 group-hover:text-[#2D1B06] transition-all">
                          {u}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="pt-6 border-t border-[#FF8C00]/10 flex justify-between items-center">
                    <span className="text-[10px] font-black text-mango-accent uppercase tracking-[0.2em] opacity-0 group-hover:opacity-100 transition-all translate-x-[-10px] group-hover:translate-x-0">
                      Launch Protocol
                    </span>
                    <div className="w-12 h-12 rounded-2xl bg-[#FF8C00]/5 flex items-center justify-center text-[#6B5210] group-hover:bg-mango-accent group-hover:text-mango-primary transition-all shadow-xl">
                      <ArrowUpRight size={24} />
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </motion.div>
      </div>

      {/* --- Tactical Footer --- */}
      <div className="px-8 py-8 bg-[#FFF3E0] border-t border-[#FF8C00]/10 flex justify-between items-center relative z-30">
        <div className="flex gap-16">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-xl bg-[#FF8C00]/5 flex items-center justify-center">
              <Cpu size={18} className="text-mango-accent" />
            </div>
            <div>
              <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Processing Core</p>
              <p className="text-[10px] font-black text-[#2D1B06] uppercase tracking-widest">Tiingo L7 Grid</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-xl bg-[#FF8C00]/5 flex items-center justify-center">
              <Binary size={18} className="text-blue-400" />
            </div>
            <div>
              <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Smart Sweep Protocol</p>
              <p className="text-[10px] font-black text-[#2D1B06] uppercase tracking-widest">Active / Optimized</p>
            </div>
          </div>
        </div>

        <div className="hidden lg:flex items-center gap-8">
           <div className="text-right">
              <p className="text-[9px] font-black text-[#6B5210] uppercase tracking-widest">Global Reach</p>
              <p className="text-[10px] font-black text-[#2D1B06] uppercase tracking-widest">NYSE • NASDAQ • CRYPTO • FX</p>
           </div>
           <div className="w-px h-8 bg-[#FF8C00]/8" />
           <div className="flex items-center gap-3">
              <div className="flex -space-x-2">
                 {[1,2,3,4].map(i => (
                    <div key={i} className="w-6 h-6 rounded-full border-2 border-[#FFF3E0] bg-gray-800" />
                 ))}
              </div>
              <span className="text-[10px] font-black text-mango-accent uppercase tracking-widest">Live Nodes</span>
           </div>
        </div>
      </div>
    </div>
  );
}
