"use client";

import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import { 
  CheckCircle2, 
  AlertCircle, 
  Zap, 
  ShieldCheck, 
  Target, 
  Info,
  Award,
  Activity,
  BrainCircuit,
  ArrowLeft,
  Star,
  Bell,
  FileText,
  Calendar,
  ArrowUpRight,
  ArrowDownRight,
  Loader2
} from "lucide-react";
import { AssetOverview } from "./AssetOverview";
import { AssetEarnings } from "./AssetEarnings";
import { AssetValuation } from "./AssetValuation";
import { AssetFinancials } from "./AssetFinancials";
import { AssetOwnership } from "./AssetOwnership";
import { AssetDividends } from "./AssetDividends";
import { AssetFilings } from "./AssetFilings";
import { AssetScoring } from "./AssetScoring";
import { StockLogo } from "./StockLogo";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export interface AnalysisData {
  canslim?: {
    total?: number;
    scores?: Record<string, number>;
    executive_summary?: string;
  };
  alpha_score?: number;
  grade?: string;
  verdict?: {
    recommendation?: string;
  };
  justification?: string;
  regime_emoji?: string;
  regime?: string;
  conviction?: string;
  institutional_flow?: {
    institutional_holdings?: {
      pct_float_held?: number;
      net_buying?: boolean;
    };
  };
  prediction_30d?: {
    predicted_pct_change?: number;
    confidence?: number;
  };
  dcf?: {
    upside_pct?: number;
    intrinsic_value?: number;
  };
  social_sentiment?: {
    reddit?: {
      sentiment_label?: string;
    };
    stocktwits?: {
      sentiment_pct?: number;
    };
  };
}

export interface HeaderData {
  name: string;
  price: number;
  change: number;
  changePercent: number;
  afterHoursPrice: number;
  exchange: string;
  currency: string;
  image: string;
  fiftyTwoWeekRange: { low: number; high: number; current: number };
  marketCap: number;
  dividendYield: number;
  peRatio: number;
  beta: number;
  nextEarningsDate?: string;
}

export interface AssetAnalysisProps {
  data: AnalysisData;
  ticker: string;
  onBack?: () => void;
}

export const AssetAnalysis = ({ data: initialAiData, ticker, onBack }: AssetAnalysisProps) => {
  const { analysisTab, setAnalysisTab, setView, setResult } = useView();
  const { language, t } = useLanguage();
  const { showToast } = useToast();
  
  const [headerData, setHeaderData] = useState<HeaderData | null>(null);
  const [loading, setLoading] = useState(true);
  const [watchlisted, setWatchlisted] = useState(false);
  const [aiData, setAiData] = useState<AnalysisData>(initialAiData);

  // Sync AI data if initialAiData changes
  useEffect(() => {
    if (initialAiData && Object.keys(initialAiData).length > 0) {
      setAiData(initialAiData);
    }
  }, [initialAiData]);

  const fetchBaseData = useCallback(async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_URL}/analysis/overview/${ticker}`);
      setHeaderData(response.data.header);
      
      // If we don't have AI data yet, fetch it too
      if (!initialAiData || Object.keys(initialAiData).length === 0) {
        const aiResponse = await axios.get(`${API_URL}/analysis/full/${ticker}`);
        setAiData(aiResponse.data);
        setResult(aiResponse.data);
      }
    } catch (err) {
      console.error("Error fetching base data:", err);
    } finally {
      setLoading(false);
    }
  }, [ticker, initialAiData, setResult]);

  useEffect(() => {
    fetchBaseData();
  }, [fetchBaseData]);

  // Watchlist logic
  useEffect(() => {
    try {
      const raw = localStorage.getItem("mango_watchlist");
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          setWatchlisted(parsed.some((p: any) => String(p.ticker) === ticker));
        }
      }
    } catch { /* ignore */ }
  }, [ticker]);

  const toggleWatchlist = () => {
    try {
      const raw = localStorage.getItem("mango_watchlist");
      const existing = raw ? JSON.parse(raw) : [];
      const isInList = existing.some((p: any) => String(p.ticker) === ticker);

      if (isInList) {
        const next = existing.filter((p: any) => String(p.ticker) !== ticker);
        localStorage.setItem("mango_watchlist", JSON.stringify(next));
        setWatchlisted(false);
      } else {
        const newItem = {
          id: `wl-${Date.now()}-${ticker}`,
          ticker,
          addedAt: new Date().toISOString().split("T")[0],
          notes: "",
          alertPrice: null,
          order: existing.length,
        };
        localStorage.setItem("mango_watchlist", JSON.stringify([...existing, newItem]));
        setWatchlisted(true);
        showToast("success", t('toast_added_watchlist'));
      }
    } catch { /* ignore */ }
  };

  if (loading && !headerData) {
    return (
      <div className="flex flex-col items-center justify-center py-40 gap-4">
        <Loader2 className="animate-spin text-mango-accent" size={48} />
        <p className="text-mango-secondary font-bold uppercase tracking-widest text-xs">Sincronizando Terminal...</p>
      </div>
    );
  }

  const isPositive = (headerData?.change ?? 0) >= 0;
  const high = headerData?.fiftyTwoWeekRange?.high || 0;
  const low = headerData?.fiftyTwoWeekRange?.low || 0;
  const current = headerData?.fiftyTwoWeekRange?.current || 0;
  const rangePct = (high - low) > 0 ? ((current - low) / (high - low)) * 100 : 0;

  const tabs = [
    { id: "overview",   label: t('overview') },
    { id: "financials", label: t('financials') },
    { id: "estimates",  label: t('estimates') },
    { id: "valuation",  label: t('valuation') },
    { id: "scoring",    label: language === 'es' ? "Rating Mango" : "Mango Rating" },
    { id: "ownership",  label: t('ownership') },
    { id: "dividends",  label: t('dividends') },
    { id: "filings",    label: t('filings') },
    { id: "ai_report",  label: t('ai_report') },
  ];

  return (
    <div className="space-y-0 pb-20">
      {/* ═══════════════════════════════════════════════════════════════
          HEADER PREMIUM (Gainify style)
      ═══════════════════════════════════════════════════════════════ */}
      <div className="bg-mango-card border-b border-mango-border shadow-sm p-6 mb-6">
        <div className="max-w-[1400px] mx-auto">
          <div className="flex flex-col xl:flex-row justify-between items-start xl:items-center gap-6">
            {/* Left: Logo + Name */}
            <div className="flex items-center gap-5">
              <StockLogo symbol={ticker} size="xl" src={headerData?.image} />
              <div>
                <div className="flex items-center gap-3">
                   {onBack && (
                     <button onClick={onBack} className="p-1.5 hover:bg-mango-bg rounded-lg text-mango-secondary transition-colors">
                       <ArrowLeft size={18} />
                     </button>
                   )}
                   <h1 className="text-3xl font-black tracking-tight text-mango-primary">{headerData?.name || ticker}</h1>
                </div>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-sm font-bold text-mango-secondary bg-mango-bg px-2 py-0.5 rounded-lg">{ticker}</span>
                  <span className="text-xs text-mango-secondary">{headerData?.exchange}</span>
                </div>
              </div>
            </div>

            {/* Center: Price */}
            <div className="flex items-center gap-8">
              <div className="text-right">
                <div className="flex items-center justify-end gap-2 mb-1">
                  <span className="text-3xl font-black">${(headerData?.price ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>
                  <span className={`flex items-center gap-1 text-sm font-bold px-2 py-1 rounded-lg ${isPositive ? "bg-green-50 text-green-600" : "bg-red-50 text-red-600"}`}>
                    {isPositive ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
                    {(headerData?.changePercent ?? 0).toFixed(2)}%
                  </span>
                </div>
                <p className="text-[10px] font-bold text-mango-secondary uppercase tracking-wider">Last Price</p>
              </div>

              <div className="text-right hidden sm:block">
                <p className="text-lg font-bold text-mango-primary">${(headerData?.afterHoursPrice ?? headerData?.price ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2 })}</p>
                <p className="text-[10px] font-bold text-mango-secondary uppercase tracking-wider">After-hours Price</p>
              </div>
            </div>

            {/* Right: Range + Earnings + Actions */}
            <div className="flex items-center gap-6">
              <div className="w-48 hidden lg:block">
                <div className="flex justify-between text-[10px] font-bold text-mango-secondary mb-1">
                  <span>52 Week Range</span>
                  <span>${high.toFixed(2)}</span>
                </div>
                <div className="relative w-full h-2 bg-mango-bg rounded-full">
                  <div className="absolute h-full bg-mango-accent rounded-full" style={{ width: `${Math.max(0, Math.min(100, rangePct))}%` }} />
                  <div className="absolute w-2 h-2 bg-white border-2 border-mango-primary rounded-full top-0" style={{ left: `${Math.max(0, Math.min(100, rangePct))}%`, transform: "translateX(-50%)" }} />
                </div>
                <div className="flex justify-between text-[10px] font-bold text-mango-secondary mt-1">
                  <span>${low.toFixed(2)}</span>
                </div>
              </div>

              <div className="text-right hidden sm:block">
                <p className="text-[10px] font-bold text-mango-secondary uppercase tracking-wider">Next Earnings Date</p>
                <p className="text-sm font-black flex items-center justify-end gap-1 mt-1">
                  <Calendar size={14} className="text-mango-accent" />
                  {headerData?.nextEarningsDate
                    ? new Date(headerData.nextEarningsDate).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
                    : "N/D"}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={toggleWatchlist}
                  className={`p-2 rounded-xl border transition-all duration-200 ${watchlisted ? "bg-mango-accent text-mango-primary border-mango-accent" : "bg-mango-card text-mango-secondary border-mango-border hover:border-mango-accent"}`}
                  title="Watchlist"
                >
                  <Star size={18} />
                </button>
                <button onClick={() => showToast("info", t('toast_feature_dev'))} className="p-2 rounded-xl border border-mango-border bg-mango-card text-mango-secondary hover:border-mango-accent transition-all duration-200" title="Alerts">
                  <Bell size={18} />
                </button>
                <button onClick={() => showToast("info", t('toast_feature_dev'))} className="p-2 rounded-xl border border-mango-border bg-mango-card text-mango-secondary hover:border-mango-accent transition-all duration-200" title="Notes">
                  <FileText size={18} />
                </button>
              </div>
            </div>
          </div>

          {/* Main Tabs Horizontal */}
          <div className="flex gap-1 mt-6 pt-4 border-t border-mango-border overflow-x-auto hide-scrollbar">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setAnalysisTab(tab.id as any)}
                className={`px-4 py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all ${
                  analysisTab === tab.id
                    ? "bg-mango-accent text-mango-text-inverse shadow-sm"
                    : "text-mango-secondary hover:text-mango-primary hover:bg-mango-bg/50"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="animate-in fade-in slide-in-from-bottom-4 duration-700">
        {analysisTab === "overview"   && <AssetOverview ticker={ticker} />}
        {analysisTab === "financials" && <AssetFinancials ticker={ticker} />}
        {analysisTab === "estimates"  && <AssetEarnings ticker={ticker} />}
        {analysisTab === "valuation"  && <AssetValuation ticker={ticker} data={aiData} />}
        {analysisTab === "scoring"    && <AssetScoring ticker={ticker} />}
        {analysisTab === "ownership"  && <AssetOwnership ticker={ticker} data={aiData} />}
        {analysisTab === "dividends"  && <AssetDividends ticker={ticker} />}
        {analysisTab === "filings"    && <AssetFilings ticker={ticker} />}
        
        {analysisTab === "ai_report" && (
          <div className="space-y-8 p-8 max-w-[1400px] mx-auto">
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-mango-card p-6 md:p-8 rounded-3xl border border-mango-border shadow-card">
              <div className="flex items-center gap-6">
                <div className="w-20 h-20 bg-mango-accent/5 text-mango-accent rounded-3xl flex items-center justify-center border border-mango-accent/10">
                  <BrainCircuit size={40} />
                </div>
                <div>
                  <div className="flex items-center gap-3">
                    <h2 className="text-3xl font-black tracking-tight">{t('ai_report')}</h2>
                    <span className="bg-mango-accent text-mango-primary px-2.5 py-1 rounded-xl text-[10px] font-black uppercase tracking-wider">{language === 'es' ? "Análisis IA Premium" : "Premium AI Analysis"}</span>
                  </div>
                  <p className="text-mango-secondary text-sm font-medium mt-1 ml-1">{language === 'es' ? `Auditoría CAN SLIM & Sentiment Social para ${ticker}` : `CAN SLIM & Social Sentiment Audit for ${ticker}`}</p>
                </div>
              </div>
              <div className="flex gap-4">
                <div className="text-right px-6 border-r border-mango-border">
                  <p className="text-[10px] text-mango-secondary font-black uppercase tracking-widest">Alpha Momentum</p>
                  <p className="text-3xl font-black text-mango-accent">{aiData?.alpha_score || 0}%</p>
                </div>
                <div className="text-right px-2">
                  <p className="text-[10px] text-mango-secondary font-black uppercase tracking-widest">{language === 'es' ? "Recomendación" : "Recommendation"}</p>
                  <p className={`text-3xl font-black ${aiData?.verdict?.recommendation === 'BUY' ? 'text-mango-success' : 'text-mango-error'}`}>{aiData?.verdict?.recommendation || "HOLD"}</p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
              <div className="xl:col-span-2 bg-mango-card rounded-3xl border border-mango-border shadow-card overflow-hidden">
                <div className="p-8 border-b border-mango-border bg-mango-bg/30">
                  <h3 className="font-black flex items-center gap-3 text-mango-primary text-xl">
                    <Award size={24} className="text-mango-accent" />
                    CAN SLIM Checklist Premium
                  </h3>
                </div>
                <div className="p-8 grid grid-cols-1 md:grid-cols-2 gap-x-12 gap-y-6">
                  <ChecklistItem label="Current Quarterly Earnings" score={aiData?.canslim?.scores?.C || 0} description="Seeking &gt;25% EPS Growth YoY" />
                  <ChecklistItem label="Annual Earnings Growth" score={aiData?.canslim?.scores?.A || 0} description="3-year CAGR and ROE &gt;17%" />
                  <ChecklistItem label="New Products / Highs" score={aiData?.canslim?.scores?.N || 0} description="Innovation or ATH breakouts" />
                  <ChecklistItem label="Supply and Demand" score={aiData?.canslim?.scores?.S || 0} description="Relative Volume & Float size" />
                  <ChecklistItem label="Leader or Laggard" score={aiData?.canslim?.scores?.L || 0} description="Relative Strength Index &gt; 80" />
                  <ChecklistItem label="Institutional Sponsorship" score={aiData?.canslim?.scores?.I || 0} description="Whale flow and fund ownership" />
                  <ChecklistItem label="Market Direction" score={aiData?.canslim?.scores?.M || 0} description="Macro environment health" />
                </div>
                <div className="px-8 py-6 bg-mango-bg/50 border-t border-mango-border">
                  <p className="text-sm text-mango-secondary italic flex gap-3 items-start leading-relaxed">
                    <Info size={18} className="shrink-0 mt-0.5 text-mango-accent" />
                    &quot;{aiData?.canslim?.executive_summary || aiData?.justification || "No additional audit notes provided."}&quot;
                  </p>
                </div>
              </div>

              <div className="bg-mango-card p-6 md:p-8 rounded-3xl border border-mango-border shadow-card flex flex-col items-center justify-between">
                <div className="text-center w-full">
                  <h3 className="font-black text-xs mb-8 uppercase tracking-[0.2em] text-mango-secondary">Estado del Activo</h3>
                  <div className="relative w-48 h-48 mx-auto mb-8">
                    <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                      <circle cx="18" cy="18" r="16" fill="none" className="stroke-mango-bg" strokeWidth="2.5"></circle>
                      <circle cx="18" cy="18" r="16" fill="none" className="stroke-mango-accent" strokeWidth="2.5" 
                        strokeDasharray={`${aiData?.alpha_score || 0}, 100`} strokeLinecap="round" style={{ transition: 'stroke-dasharray 1s ease' }}></circle>
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center rotate-90">
                      <span className="text-4xl font-black">{aiData?.alpha_score || 0}%</span>
                      <span className="text-[10px] font-black text-mango-secondary uppercase tracking-widest mt-1">Alpha Score</span>
                    </div>
                  </div>
                </div>
                <div className="w-full space-y-4">
                   <div className="flex justify-between items-center text-xs font-black uppercase tracking-wider">
                     <span className="text-mango-secondary">Volatilidad</span>
                     <span className="text-mango-primary flex items-center gap-1.5 bg-mango-bg px-2 py-1 rounded-lg">
                       {aiData?.regime_emoji} {aiData?.regime || "NORMAL"}
                     </span>
                   </div>
                   <div className="h-px bg-mango-border"></div>
                   <div className="flex justify-between items-center text-xs font-black uppercase tracking-wider">
                     <span className="text-mango-secondary">Convicción</span>
                     <span className="text-mango-accent">{aiData?.conviction || "MEDIUM"}</span>
                   </div>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
              <AnalysisBox title="Institucionales" icon={<ShieldCheck className="text-blue-500" size={18} />}>
                 <div className="space-y-4 mt-2">
                   <div className="flex justify-between text-xs font-bold">
                     <span className="text-mango-secondary">Float Held</span>
                     <span className="text-mango-primary">{aiData?.institutional_flow?.institutional_holdings?.pct_float_held || 0}%</span>
                   </div>
                   <div className="flex justify-between text-xs font-bold">
                     <span className="text-mango-secondary">Net Buying</span>
                     <span className={aiData?.institutional_flow?.institutional_holdings?.net_buying ? 'text-mango-success' : 'text-mango-error'}>
                       {aiData?.institutional_flow?.institutional_holdings?.net_buying ? 'DETECTED' : 'NONE'}
                     </span>
                   </div>
                 </div>
              </AnalysisBox>

              <AnalysisBox title="Predicción 30D" icon={<Zap className="text-purple-500" size={18} />}>
                 <div className="text-center py-2">
                   <p className={`text-3xl font-black ${(aiData?.prediction_30d?.predicted_pct_change ?? 0) > 0 ? 'text-mango-success' : 'text-mango-error'}`}>
                     {(aiData?.prediction_30d?.predicted_pct_change ?? 0) > 0 ? '+' : ''}{aiData?.prediction_30d?.predicted_pct_change || 0}%
                   </p>
                   <p className="text-[10px] text-mango-secondary font-black uppercase tracking-widest mt-1">Confianza: {aiData?.prediction_30d?.confidence || 0}%</p>
                 </div>
              </AnalysisBox>

              <AnalysisBox title="DCF Upside" icon={<Target className="text-mango-success" size={18} />}>
                 <div className="text-center py-2">
                   <p className="text-3xl font-black text-mango-primary">
                     +{( (aiData?.dcf?.upside_pct || 0) * 100).toFixed(1)}%
                   </p>
                   <p className="text-[10px] text-mango-secondary font-black uppercase tracking-widest mt-1">Target: ${aiData?.dcf?.intrinsic_value?.toFixed(2) || "0.00"}</p>
                 </div>
              </AnalysisBox>

              <AnalysisBox title="Sentiment Social" icon={<Activity className="text-pink-500" size={18} />}>
                 <div className="flex justify-around py-2">
                   <div className="text-center border-r border-mango-border pr-6">
                     <p className="text-sm font-black text-mango-primary uppercase">{aiData?.social_sentiment?.reddit?.sentiment_label || "N/A"}</p>
                     <p className="text-[9px] text-mango-secondary font-bold uppercase tracking-tighter">Reddit</p>
                   </div>
                   <div className="text-center">
                     <p className="text-sm font-black text-mango-primary">{aiData?.social_sentiment?.stocktwits?.sentiment_pct || 0}%</p>
                     <p className="text-[9px] text-mango-secondary font-bold uppercase tracking-tighter">Stocktwits</p>
                   </div>
                 </div>
              </AnalysisBox>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const ChecklistItem = ({ label, score, description }: { label: string, score: number, description: string }) => {
  const isMet = score >= 7;
  return (
    <div className="flex items-start gap-4 group">
      <div className={`mt-0.5 shrink-0 ${isMet ? 'text-mango-success' : 'text-mango-warning'}`}>
        {isMet ? <CheckCircle2 size={22} /> : <AlertCircle size={22} />}
      </div>
      <div className="flex-1 border-b border-mango-bg pb-5 group-last:border-none">
        <div className="flex justify-between items-center mb-1">
          <p className="text-base font-black text-mango-primary tracking-tight">{label}</p>
          <span className={`text-sm font-black ${isMet ? 'text-mango-success' : 'text-mango-warning'}`}>{score}/10</span>
        </div>
        <p className="text-xs text-mango-secondary font-medium leading-relaxed">{description}</p>
      </div>
    </div>
  );
};

const AnalysisBox = ({ title, icon, children }: { title: string, icon: React.ReactNode, children: React.ReactNode }) => (
  <div className="bg-white p-6 rounded-3xl border border-mango-border shadow-sm hover:shadow-md transition-shadow">
    <div className="flex items-center gap-3 mb-5 border-b border-mango-bg pb-3">
      {icon}
      <h4 className="text-[10px] font-black uppercase tracking-[0.2em] text-mango-secondary">{title}</h4>
    </div>
    {children}
  </div>
);
