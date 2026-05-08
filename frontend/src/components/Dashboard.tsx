"use client";

import React, { useState, useEffect, useCallback, useMemo, useRef, type CSSProperties } from "react";
import axios from "axios";
import { useToast } from "@/context/ToastContext";
import { Tooltip } from "./Tooltip";
import { Skeleton } from "./Skeleton";
import { Sparkline } from "./Sparkline";
import { LoadingWrapper } from "./LoadingWrapper";
import { Holding, PortfolioMetrics, MarketIndex } from "@/types/market";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useCurrency } from "@/context/CurrencyContext";
import { StockLogo } from "./StockLogo";
import { useTheme } from "@/context/ThemeContext";
import { motion, AnimatePresence } from "framer-motion";
import {
  Download, Plus, Trash2, X, RefreshCw, BarChart3, Wallet, PieChart,
  ArrowUpRight, ArrowDownRight, AlertCircle, CheckCircle, Clock,
  FileDown, Search, Globe, Layers, Activity, MapPin, Target,
  ChevronDown, ChevronRight, Cpu, Landmark, HeartPulse, ShoppingBag,
  Zap, Box, Settings, MessageSquare, ShoppingBasket, Power, Home,
  Map, Compass, Newspaper, Eye, ExternalLink, Loader2, TrendingUp,
  TrendingDown, Sparkles, Binary, ShieldCheck, Maximize2, Radio,
  Shield, Microscope, Rocket, Dna, Flame
} from "lucide-react";
import {
  PieChart as RechartsPie, Pie, Cell, Tooltip as RechartsTooltip,
  Treemap, ResponsiveContainer, Label, BarChart, Bar, XAxis, YAxis,
  CartesianGrid, LabelList, type PieLabelRenderProps
} from "recharts";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

// ─── STALE-WHILE-REVALIDATE ───────────────────────────────────────────
const SWR_PREFIX = "mango_swr_";
const SWR_MAX_AGE: Record<string, number> = {
  market_overview: 20 * 60 * 1000,
  prices: 5 * 60 * 1000,
};

function swrGet<T>(key: string): T | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(SWR_PREFIX + key);
    if (!raw) return null;
    const { data, ts } = JSON.parse(raw);
    const maxAge = SWR_MAX_AGE[key] ?? 10 * 60 * 1000;
    if (Date.now() - ts > maxAge) return null;
    return data as T;
  } catch { return null; }
}

function swrSet(key: string, data: unknown): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(SWR_PREFIX + key, JSON.stringify({ data, ts: Date.now() }));
  } catch { }
}

const COLORS = ["#FF8C00", "#FFB347", "#FFD700", "#E67E22", "#F39C12", "#D35400", "#FF6B35", "#FFA07A", "#FF7043", "#FFAB40", "#FF9100", "#FFB74D"];

const GEO_COLORS: Record<string, string> = {
  "North America": "#FF8C00",
  "Latin America": "#FFB347",
  "Europe": "#E67E22",
  "Asia": "#FFD700",
  "Other": "#D35400",
};

const DEFAULT_PORTFOLIO: Holding[] = [
  { id: "1", ticker: "TSLA", shares: 338, purchasePrice: 174.40, purchaseDate: "2024-01-15", currentPrice: 174.40, changePercent: 0 },
  { id: "2", ticker: "EOSE", shares: 8000, purchasePrice: 1.20, purchaseDate: "2024-02-20", currentPrice: 1.20, changePercent: 0 },
  { id: "3", ticker: "GOOGL", shares: 60, purchasePrice: 133.0, purchaseDate: "2024-03-10", currentPrice: 133.0, changePercent: 0 },
  { id: "4", ticker: "PYPL", shares: 50, purchasePrice: 65.0, purchaseDate: "2024-01-25", currentPrice: 65.0, changePercent: 0 },
  { id: "5", ticker: "SCCO", shares: 35, purchasePrice: 86.0, purchaseDate: "2024-04-05", currentPrice: 86.0, changePercent: 0 },
];

const TOOLTIP_DESCRIPTIONS = {
  valorTotal: "Total market value of all positions, calculated as shares × current price.",
  dailyChange: "Change in portfolio value relative to previous close.",
  plNoRealizado: "Unrealized gain or loss. Difference between market value and cost basis.",
  cashPosition: "Cash available for immediate asset acquisition.",
  dividendosEstimados: "Annual dividend estimation based on historical yield.",
  composicion: "Percentage distribution of assets relative to total portfolio.",
  mapaDeCalor: "Visual representation of percentage change per position.",
};

const formatPercent = (val: number): string => {
  const safe = typeof val === 'number' && isFinite(val) ? val : 0;
  const formatted = `${Math.abs(safe).toFixed(2)}%`;
  return safe >= 0 ? `+${formatted}` : `-${formatted}`;
};

const isMarketOpen = (): boolean => {
  const now = new Date();
  const utc = now.getTime() + now.getTimezoneOffset() * 60000;
  const est = new Date(utc - 5 * 3600000);
  const day = est.getUTCDay();
  if (day === 0 || day === 6) return false;
  const hours = est.getUTCHours();
  const minutes = est.getUTCMinutes();
  const timeInMinutes = hours * 60 + minutes;
  return timeInMinutes >= 570 && timeInMinutes < 960;
};

interface SearchResult { ticker: string; name: string; }
type CompositionTab = "holdings" | "attribution" | "industry" | "geography";
type HeatmapTimeframe = "1D" | "ALL";

const INDUSTRY_MAP: Record<string, string> = {
  TSLA: "Consumer Discretionary", EOSE: "Industrials", GOOGL: "Communication Services",
  PYPL: "Financials", SCCO: "Materials", AAPL: "Technology", MSFT: "Technology",
  AMZN: "Consumer Discretionary", META: "Communication Services", NVDA: "Technology",
  JPM: "Financials", V: "Financials", MA: "Financials", UNH: "Healthcare",
};

const GEO_MAP: Record<string, string> = {
  TSLA: "North America", EOSE: "North America", GOOGL: "North America",
  PYPL: "North America", SCCO: "Latin America", AAPL: "North America",
};

const getIndustry = (ticker: string) => INDUSTRY_MAP[ticker] || "Other";
const getGeography = (ticker: string) => GEO_MAP[ticker] || "North America";

const AttributionTick = ({ x, y, payload }: { x: string | number; y: string | number; payload: { value: string } }) => {
  const ticker = payload.value;
  const size = 22;
  return (
    <g transform={`translate(${x},${y})`}>
      <circle r={size/2 + 1} cx={0} cy={size/2} fill="rgba(255,140,0,0.1)" />
      <image href={`/logos/${ticker}.png`} x={-size/2} y={0} width={size} height={size} />
      <text x={0} y={size/2 + size/2 + 8} textAnchor="middle" fontSize={9} fontWeight="900" fill="#8B6914">{ticker}</text>
    </g>
  );
};

export const BentoGrid: React.FC = () => {
  const { handleSearch, region, setView } = useView();
  const { language, t } = useLanguage();
  const { formatPrice } = useCurrency();
  const { isDark, theme } = useTheme();
  const { showToast } = useToast();

  const [portfolio, setPortfolio] = useState<Holding[]>([]);
  const [marketIndices, setMarketIndices] = useState<MarketIndex[]>([]);
  const [cashPosition, setCashPosition] = useState<number>(0);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isLoaded, setIsLoaded] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [marketDataFailed, setMarketDataFailed] = useState(false);
  const [formTicker, setFormTicker] = useState("");
  const [formShares, setFormShares] = useState("");
  const [formPurchasePrice, setFormPurchasePrice] = useState("");
  const [isAdding, setIsAdding] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);
  const [tickerSearchResults, setTickerSearchResults] = useState<SearchResult[]>([]);
  const [showSearchDropdown, setShowSearchDropdown] = useState(false);
  const [isEditingCash, setIsEditingCash] = useState(false);
  const [cashInput, setCashInput] = useState("");
  const [indicesLoading, setIndicesLoading] = useState(true);
  const [prices, setPrices] = useState<Record<string, { price: number; changePercent: number }>>({});
  const [isLive, setIsLive] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [priceError, setPriceError] = useState<string | null>(null);
  const [compositionTab, setCompositionTab] = useState<CompositionTab>("holdings");
  const [heatmapTimeframe, setHeatmapTimeframe] = useState<HeatmapTimeframe>("1D");
  const [selectedRegion, setSelectedRegion] = useState<string | null>(null);
  const [selectedHolding, setSelectedHolding] = useState<string | null>(null);
  const [sortField, setSortField] = useState<string>("value");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [watchlistItems, setWatchlistItems] = useState<any[]>([]);
  const [recentNews, setRecentNews] = useState<any[]>([]);
  const [loadingWatchlist, setLoadingWatchlist] = useState(true);
  const [loadingNews, setLoadingNews] = useState(true);

  const isQuantum = isDark;
  const isSystem = theme === "system";

  const THEME_COLORS = isSystem 
    ? ["#22C55E", "#3B82F6", "#8B5CF6", "#EC4899", "#F59E0B", "#06B6D4"]
    : COLORS;

  const accentColor = isSystem ? "#22C55E" : "#FF8C00";
  const subtleBg = isQuantum || isSystem ? "bg-white/[0.02] border-white/5 backdrop-blur-2xl" : "bg-white border-mango-border shadow-sm";
  const subtleText = isSystem ? "text-[#8B95A8]" : (isQuantum ? "text-[#8B6914]" : "text-mango-secondary");
  const cardBg = isQuantum || isSystem ? "bg-[#16181D]/80 backdrop-blur-3xl border border-white/5 shadow-2xl" : "bg-white border-[#FF8C00]/10 shadow-[0_20px_50px_rgba(255,140,0,0.05)]";
  const containerBg = isQuantum || isSystem ? "bg-[#090A0F] text-[#E2E8F0]" : "bg-[#F8F9FA] text-[#1A1D20]";

  const mapIndices = (indices: any[]) => {
    const config: any = { SPY: "S&P 500", DIA: "Dow Jones", QQQ: "Nasdaq", IWM: "Russell 2000" };
    return indices.map(idx => ({
      name: config[idx.symbol] || idx.symbol,
      value: (idx.price || 0).toFixed(2),
      change: String(idx.change_percent || "0%"),
      isPositive: !String(idx.change_percent).startsWith("-"),
      initial: idx.symbol[0]
    }));
  };

  const fetchDashboardData = useCallback(async (isInitial = false) => {
    if (!isLoaded) return;
    if (isInitial) setIndicesLoading(true);
    try {
      const response = await axios.get(`${API_URL}/dashboard/init?region=${region}&portfolio_tickers=${portfolio.map(h => h.ticker).join(",")}`);
      const bundle = response.data;
      if (bundle.overview?.indices) setMarketIndices(mapIndices(bundle.overview.indices));
      if (bundle.portfolio_quotes) {
        const mapped: any = {};
        for (const [ticker, data] of Object.entries(bundle.portfolio_quotes as any)) {
          mapped[ticker] = { price: data.price ?? 0, changePercent: data.change_percent ?? 0 };
        }
        setPrices(mapped);
        setIsLive(true);
        setLastUpdate(new Date());
      }
    } catch { setMarketDataFailed(true); }
    finally { setIndicesLoading(false); setIsRefreshing(false); }
  }, [region, portfolio, isLoaded]);

  const handleRefresh = useCallback(() => {
    setIsRefreshing(true);
    fetchDashboardData();
  }, [fetchDashboardData]);

  useEffect(() => {
    const saved = localStorage.getItem("mango_portfolio");
    if (saved) setPortfolio(JSON.parse(saved));
    else setPortfolio(DEFAULT_PORTFOLIO);
    const savedCash = localStorage.getItem("mango_portfolio_cash");
    if (savedCash) setCashPosition(parseFloat(savedCash));
    setIsLoaded(true);
  }, []);

  useEffect(() => {
    if (isLoaded) fetchDashboardData(true);
  }, [isLoaded, fetchDashboardData]);

  const savePortfolio = (newPort: Holding[]) => {
    setPortfolio(newPort);
    localStorage.setItem("mango_portfolio", JSON.stringify(newPort));
  };

  const handleRemove = (id: string) => {
    const p = portfolio.filter(h => h.id !== id);
    savePortfolio(p);
    showToast("info", t('toast_ticker_removed'));
  };

  const metrics: PortfolioMetrics = useMemo(() => {
    const totalValue = portfolio.reduce((acc, h) => acc + h.shares * (prices[h.ticker]?.price || h.currentPrice), 0);
    const totalInvested = portfolio.reduce((acc, h) => acc + h.shares * h.purchasePrice, 0);
    return {
      totalValue, totalInvested, totalPL: totalValue - totalInvested,
      totalPLPercent: totalInvested > 0 ? ((totalValue - totalInvested) / totalInvested) * 100 : 0,
      cashPosition, cashPercent: (totalValue + cashPosition) > 0 ? (cashPosition / (totalValue + cashPosition)) * 100 : 0,
      estimatedDividends: totalValue * 0.015, dividendYield: 1.5,
      bestPosition: null, worstPosition: null, avgAlphaScore: 0
    };
  }, [portfolio, prices, cashPosition]);

  const dailyChange = useMemo(() => {
    return portfolio.reduce((acc, h) => {
      const p = prices[h.ticker]?.price || h.currentPrice;
      const c = prices[h.ticker]?.changePercent || 0;
      return acc + (h.shares * p * (c / 100));
    }, 0);
  }, [portfolio, prices]);

  const dailyChangePercent = (metrics.totalValue - dailyChange) > 0 ? (dailyChange / (metrics.totalValue - dailyChange)) * 100 : 0;

  const portfolioComposition = useMemo(() => 
    portfolio.map((h, i) => ({
      name: h.ticker, 
      value: parseFloat(((h.shares * (prices[h.ticker]?.price || h.currentPrice)) / (metrics.totalValue || 1) * 100).toFixed(2)),
      color: THEME_COLORS[i % THEME_COLORS.length]
    })).sort((a,b) => b.value - a.value),
  [portfolio, prices, metrics.totalValue, THEME_COLORS]);

  const sortedPortfolio = useMemo(() => {
    return [...portfolio].sort((a,b) => {
      const vA = a.shares * (prices[a.ticker]?.price || a.currentPrice);
      const vB = b.shares * (prices[b.ticker]?.price || b.currentPrice);
      return sortDir === "desc" ? vB - vA : vA - vB;
    });
  }, [portfolio, prices, sortDir]);

  if (!isLoaded) return <div className="p-10"><Loader2 className="animate-spin mx-auto" /></div>;

  return (
    <div className={`min-h-screen ${containerBg} p-6 lg:p-10 space-y-10 selection:bg-mango-accent selection:text-[#2D1B06] transition-colors duration-700`}>
      
      {/* ─── GAINIFY PREMIUM HERO ─────────────────────────────────────────────────── */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
        className={`relative rounded-[3rem] ${isQuantum || isSystem ? "bg-gradient-to-br from-[#1A1D24] via-[#0D0F14] to-[#090A0F] border-white/5" : "bg-gradient-to-br from-white via-gray-50 to-[#FFF8F0] border-[#FF8C00]/10"} p-10 lg:p-20 overflow-hidden border shadow-[0_40px_120px_rgba(0,0,0,0.1)]`}
      >
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-mango-accent/20 blur-[160px] rounded-full -translate-y-1/2 translate-x-1/3 pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-[600px] h-[600px] bg-blue-500/10 blur-[120px] rounded-full translate-y-1/3 -translate-x-1/4 pointer-events-none" />
        
        <div className="relative z-10 flex flex-col lg:flex-row justify-between items-start lg:items-center gap-10">
          <div className="space-y-6">
            <div className="flex items-center gap-4">
              <div className={`px-5 py-2 rounded-full ${isQuantum || isSystem ? "bg-white/5 border-white/10" : "bg-mango-accent/10 border-mango-accent/20"} border flex items-center gap-3 backdrop-blur-md`}>
                <Sparkles size={16} className="text-mango-accent animate-pulse" />
                <span className="text-[10px] font-black uppercase tracking-[0.3em] text-mango-accent">{t('dashboard_hero_title')}</span>
              </div>
              {isLive && (
                <div className="px-5 py-2 rounded-full bg-green-500/5 border border-green-500/10 flex items-center gap-3 backdrop-blur-md">
                  <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
                  <span className="text-[10px] font-black text-green-600 uppercase tracking-widest">{t('dashboard_nexus_sync')}</span>
                </div>
              )}
            </div>
            <h1 className="text-6xl lg:text-8xl font-black tracking-tighter leading-[0.85] uppercase">
              {t('dashboard_master_intelligence').split(' ').map((w,i) => (
                <span key={i} className={i === 1 ? "text-mango-accent block" : "block"}>{w}</span>
              ))}
            </h1>
            <p className={`text-xl max-w-2xl font-medium leading-relaxed opacity-80 ${isQuantum || isSystem ? "text-gray-400" : "text-gray-600"}`}>{t('dashboard_hero_subtitle')}</p>
          </div>

          <div className="flex flex-col gap-4 w-full lg:w-auto">
            <button onClick={() => setIsModalOpen(true)} className="group bg-mango-accent text-[#090A0F] hover:bg-[#FF9D2A] px-10 py-6 rounded-[2.5rem] text-sm font-black uppercase tracking-[0.3em] shadow-[0_0_40px_rgba(255,140,0,0.3)] hover:shadow-[0_0_60px_rgba(255,140,0,0.5)] hover:scale-105 active:scale-95 transition-all flex items-center justify-center gap-4 border border-white/20">
              <Layers size={20} className="group-hover:rotate-12 transition-transform" />
              {t('dashboard_manage_assets')}
            </button>
            <div className={`flex items-center gap-4 px-8 py-4 ${isQuantum || isSystem ? "bg-white/5 border-white/10" : "bg-white/40 border-[#FF8C00]/10"} backdrop-blur-xl border rounded-[2rem]`}>
               <Clock size={16} className="text-mango-accent" />
               <span className="text-[11px] font-black uppercase tracking-widest opacity-60">Sync: {lastUpdate?.toLocaleTimeString() || "Pending"}</span>
            </div>
          </div>
        </div>
      </motion.div>

      {/* ─── MARKET RIBBON ───────────────────────────────────────────────── */}
      <div className="flex gap-6 overflow-x-auto pb-4 hide-scrollbar">
        {marketIndices.map((idx, i) => (
          <motion.div 
            initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i*0.1 }}
            key={i} className={`flex-shrink-0 ${cardBg} rounded-[2rem] p-6 flex items-center gap-5 min-w-[240px] hover:-translate-y-1 transition-all duration-300 group`}
          >
            <div className={`w-12 h-12 rounded-[1.2rem] flex items-center justify-center text-white text-xs font-black shadow-lg ${idx.isPositive ? "bg-gradient-to-br from-green-500 to-emerald-700 shadow-green-500/20" : "bg-gradient-to-br from-red-500 to-rose-700 shadow-red-500/20"}`}>
              {idx.initial}
            </div>
            <div>
              <div className="text-[10px] font-black uppercase tracking-widest opacity-50 mb-1">{idx.name}</div>
              <div className="flex items-center gap-3">
                <span className={`text-lg font-black tracking-tighter group-hover:text-mango-accent transition-colors`}>${idx.value}</span>
                <span className={`text-xs font-black ${idx.isPositive ? "text-green-500" : "text-red-500"}`}>
                  {idx.isPositive ? "▲" : "▼"} {idx.change}
                </span>
              </div>
            </div>
          </motion.div>
        ))}
        <div className={`flex-shrink-0 ${cardBg} rounded-[2rem] p-6 flex items-center gap-5 min-w-[200px]`}>
           <div className={`w-3 h-3 rounded-full ${isMarketOpen() ? "bg-green-500 animate-pulse shadow-[0_0_15px_rgba(34,197,94,0.5)]" : "bg-red-500 shadow-[0_0_15px_rgba(239,68,68,0.5)]"}`} />
           <div>
              <div className="text-[10px] font-black uppercase tracking-widest opacity-50 mb-1">Market Status</div>
              <div className="text-xs font-black uppercase tracking-widest">{isMarketOpen() ? "Open Vortex" : "Closed Portal"}</div>
           </div>
        </div>
      </div>

      {/* ─── METRICS GRID ────────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
        {[
          { label: t('dashboard_portfolio_value'), val: formatPrice(metrics.totalValue), sub: `${portfolio.length} Assets`, icon: Wallet, color: "#3b82f6" },
          { label: t('dashboard_daily_pnl'), val: formatPrice(dailyChange), sub: formatPercent(dailyChangePercent), icon: Activity, color: dailyChange >= 0 ? "#10b981" : "#ef4444", pos: dailyChange >= 0 },
          { label: t('dashboard_total_return'), val: formatPrice(metrics.totalPL), sub: formatPercent(metrics.totalPLPercent), icon: Target, color: metrics.totalPL >= 0 ? "#10b981" : "#ef4444", pos: metrics.totalPL >= 0 },
          { label: "Buying Power", val: formatPrice(cashPosition), sub: `${metrics.cashPercent.toFixed(1)}% of Total`, icon: Landmark, color: "#f59e0b", click: () => setIsEditingCash(true) }
        ].map((m, i) => (
          <motion.div 
            whileHover={{ y: -5 }}
            key={i} onClick={m.click}
            className={`group ${cardBg} p-8 rounded-[2.5rem] transition-all duration-300 cursor-pointer relative overflow-hidden`}
          >
            <div className="absolute inset-0 bg-gradient-to-br from-white/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
            <div className="absolute top-0 right-0 w-32 h-32 bg-gradient-to-br from-mango-accent/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity blur-2xl" />
            <div className="flex items-center justify-between mb-6 relative z-10">
              <div className={`p-3.5 rounded-2xl ${isQuantum || isSystem ? "bg-white/5 text-mango-accent" : "bg-[#FF8C00]/5 text-[#FF8C00]"} border border-white/5 group-hover:scale-110 transition-transform`}>
                <m.icon size={24} />
              </div>
              <Maximize2 size={14} className="opacity-0 group-hover:opacity-40 transition-opacity" />
            </div>
            <div className="text-[11px] font-black uppercase tracking-[0.2em] opacity-60 mb-2 relative z-10">{m.label}</div>
            <div className="text-3xl font-black tracking-tighter mb-2 group-hover:text-mango-accent transition-colors relative z-10">{m.val}</div>
            <div className={`text-xs font-black tracking-widest relative z-10 ${m.pos === true ? "text-green-500" : m.pos === false ? "text-red-500" : "opacity-60"}`}>
              {m.sub}
            </div>
          </motion.div>
        ))}
      </div>

      {/* ─── CHARTS & HEATMAP ────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-10">
        <div className={`${cardBg} p-10 rounded-[3rem]`}>
          <div className="flex justify-between items-center mb-10">
             <div>
                <h3 className="text-2xl font-black tracking-tight uppercase">{t('dashboard_asset_allocation')}</h3>
                <p className="text-[10px] font-black uppercase tracking-widest opacity-40">Neural Weighting engine</p>
             </div>
             <div className="flex gap-2 bg-black/10 p-1.5 rounded-2xl">
                {["holdings", "industry", "geography"].map(t => (
                  <button key={t} onClick={() => setCompositionTab(t as any)} 
                    className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${compositionTab === t ? "bg-white text-black shadow-lg" : "text-gray-400 hover:text-white"}`}>
                    {t}
                  </button>
                ))}
             </div>
          </div>
          <div className="h-[400px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsPie>
                <Pie data={portfolioComposition} cx="50%" cy="50%" innerRadius={100} outerRadius={140} paddingAngle={4} dataKey="value" stroke="none">
                   {portfolioComposition.map((entry, idx) => <Cell key={idx} fill={entry.color} />)}
                </Pie>
                <RechartsTooltip content={<PieTooltipContent />} />
                <Label value="Total Value" position="center" dy={-15} style={{ fontSize: "11px", fontWeight: "900", textTransform: "uppercase", letterSpacing: "0.1em", fill: isQuantum || isSystem ? "#8B95A8" : "#8B6914" }} />
                <Label value={formatPrice(metrics.totalValue, 0)} position="center" dy={15} style={{ fontSize: "28px", fontWeight: "950", fill: isQuantum || isSystem ? "#FFFFFF" : "#2D1B06" }} />
              </RechartsPie>
            </ResponsiveContainer>
          </div>
        </div>

        <div className={`${cardBg} p-10 rounded-[3rem]`}>
           <div className="flex justify-between items-center mb-10">
              <div>
                 <h3 className="text-2xl font-black tracking-tight uppercase">{t('dashboard_market_sentiment')}</h3>
                 <p className="text-[10px] font-black uppercase tracking-widest opacity-40">{t('dashboard_portfolio_heatmap')}</p>
              </div>
              <div className="bg-black/10 p-1.5 rounded-2xl flex">
                 <button onClick={() => setHeatmapTimeframe("1D")} className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${heatmapTimeframe === "1D" ? "bg-white text-black shadow-lg" : "text-gray-400 hover:text-white"}`}>1D</button>
                 <button onClick={() => setHeatmapTimeframe("ALL")} className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${heatmapTimeframe === "ALL" ? "bg-white text-black shadow-lg" : "text-gray-400 hover:text-white"}`}>ALL</button>
              </div>
           </div>
           <div className={`h-[400px] w-full ${isQuantum || isSystem ? "bg-white/5" : "bg-white"} rounded-[2rem] overflow-hidden border border-white/5`}>
              {/* Simplified Heatmap for better performance in heavy overhaul */}
              <div className="grid grid-cols-4 gap-2 p-4 h-full">
                {portfolio.map((h, i) => {
                  const chg = prices[h.ticker]?.changePercent || 0;
                  const isUp = chg >= 0;
                  return (
                    <motion.div 
                      key={h.ticker} whileHover={{ scale: 1.05 }} onClick={() => handleSearch(h.ticker)}
                      className={`rounded-2xl flex flex-col items-center justify-center p-4 cursor-pointer transition-all ${isUp ? "bg-green-500/20 border border-green-500/30 text-green-500" : "bg-red-500/20 border border-red-500/30 text-red-500"}`}
                    >
                      <StockLogo symbol={h.ticker} size="small" className="mb-2" />
                      <span className="font-black text-xs">{h.ticker}</span>
                      <span className={`text-[10px] font-black`}>{isUp ? "+" : ""}{chg.toFixed(2)}%</span>
                    </motion.div>
                  );
                })}
              </div>
           </div>
        </div>
      </div>

      {/* ─── HOLDINGS TABLE ──────────────────────────────────────────────── */}
      <div className={`${cardBg} rounded-[3.5rem] overflow-hidden`}>
         <div className={`p-10 border-b border-white/5 ${isQuantum || isSystem ? "bg-white/[0.01]" : "bg-[#FF8C00]/3"} flex justify-between items-center`}>
            <div className="flex items-center gap-6">
               <div className={`w-14 h-14 ${isQuantum || isSystem ? "bg-white/10" : "bg-[#2D1B06]"} rounded-[1.8rem] flex items-center justify-center text-white shadow-xl backdrop-blur-md`}>
                  <Binary size={28} className={isQuantum || isSystem ? "text-mango-accent" : ""} />
               </div>
               <div>
                  <h3 className="text-2xl font-black tracking-tighter text-white">Quantum Holdings</h3>
                  <p className="text-[10px] font-black text-gray-500 uppercase tracking-widest mt-1">Live Asset Matrix</p>
               </div>
            </div>
         </div>
         <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
               <thead>
                  <tr className={`text-[11px] font-black uppercase tracking-widest border-b border-white/5 ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>
                     <th className="px-10 py-6">Intelligence Node</th>
                     <th className="px-6 py-6 text-right">Volume</th>
                     <th className="px-6 py-6 text-right">Acquisition</th>
                     <th className="px-6 py-6 text-right">Current Index</th>
                     <th className="px-6 py-6 text-right">Neural Weight</th>
                     <th className="px-6 py-6 text-right">Total Gain/Loss</th>
                     <th className="px-10 py-6"></th>
                  </tr>
               </thead>
               <tbody className={`divide-y ${isQuantum || isSystem ? "divide-white/5" : "divide-[#FF8C00]/5"}`}>
                  {sortedPortfolio.map((h) => {
                    const price = prices[h.ticker]?.price || h.currentPrice;
                    const chg = prices[h.ticker]?.changePercent || 0;
                    const val = h.shares * price;
                    const pl = (price - h.purchasePrice) * h.shares;
                    const plPct = (pl / (h.purchasePrice * h.shares)) * 100;
                    const isUp = pl >= 0;
                    return (
                      <tr key={h.id} onClick={() => handleSearch(h.ticker)} className={`group ${isQuantum || isSystem ? "hover:bg-white/[0.02]" : "hover:bg-[#FF8C00]/3"} transition-all cursor-pointer`}>
                        <td className="px-10 py-8">
                           <div className="flex items-center gap-5">
                              <StockLogo symbol={h.ticker} size="medium" />
                              <div>
                                 <div className="font-black text-lg tracking-tighter group-hover:text-mango-accent transition-colors">{h.ticker}</div>
                                 <div className={`text-[10px] font-bold uppercase tracking-widest opacity-60 ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>{getIndustry(h.ticker)}</div>
                              </div>
                           </div>
                        </td>
                        <td className="px-6 py-8 text-right font-black text-sm tracking-tight">{h.shares.toLocaleString()}</td>
                        <td className={`px-6 py-8 text-right font-bold text-xs ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>${h.purchasePrice.toFixed(2)}</td>
                        <td className="px-6 py-8 text-right">
                           <div className="font-black text-sm">${price.toFixed(2)}</div>
                           <div className={`text-[10px] font-black ${chg >= 0 ? "text-green-500" : "text-red-500"}`}>
                             {chg >= 0 ? "▲" : "▼"} {chg.toFixed(2)}%
                           </div>
                        </td>
                        <td className="px-6 py-8 text-right">
                           <div className="text-xs font-black mb-2">{((val / (metrics.totalValue || 1)) * 100).toFixed(1)}%</div>
                           <div className={`w-20 h-1.5 ${isQuantum || isSystem ? "bg-white/10" : "bg-[#FF8C00]/5"} rounded-full ml-auto overflow-hidden`}>
                              <div className="h-full bg-mango-accent" style={{ width: `${(val / (metrics.totalValue || 1)) * 100}%` }} />
                           </div>
                        </td>
                        <td className="px-6 py-8 text-right">
                           <div className={`font-black text-sm ${isUp ? "text-green-500" : "text-red-500"}`}>{isUp ? "+" : ""}${pl.toFixed(2)}</div>
                           <div className={`text-[10px] font-black ${isUp ? "text-green-600/70" : "text-red-600/70"}`}>{plPct.toFixed(2)}%</div>
                        </td>
                        <td className="px-10 py-8 text-right">
                           <button onClick={(e) => { e.stopPropagation(); handleRemove(h.id); }} className={`p-3 rounded-xl ${isQuantum || isSystem ? "hover:bg-red-500/10 text-gray-500 hover:text-red-500" : "hover:bg-red-50 text-[#8B6914] hover:text-red-500"} transition-all`}>
                              <Trash2 size={18} />
                           </button>
                        </td>
                      </tr>
                    );
                  })}
               </tbody>
            </table>
         </div>
      </div>

      {/* ─── MODALS ──────────────────────────────────────────────────────── */}
      <AnimatePresence>
        {isModalOpen && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-6">
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className={`absolute inset-0 ${isQuantum || isSystem ? "bg-black/80" : "bg-[#2D1B06]/90"} backdrop-blur-2xl`} onClick={() => setIsModalOpen(false)} />
            <motion.div 
              initial={{ scale: 0.9, opacity: 0, y: 20 }} animate={{ scale: 1, opacity: 1, y: 0 }} exit={{ scale: 0.9, opacity: 0, y: 20 }}
              className={`relative w-full max-w-2xl ${isQuantum || isSystem ? "bg-[#16181D] border-white/10" : "bg-white border-[#FF8C00]/20"} rounded-[3.5rem] border-4 overflow-hidden shadow-[0_0_150px_rgba(255,140,0,0.15)]`}
            >
              <div className={`p-12 border-b ${isQuantum || isSystem ? "border-white/5" : "border-[#FF8C00]/10"}`}>
                 <h2 className="text-4xl font-black tracking-tighter uppercase mb-2">Asset Sync</h2>
                 <p className={`text-[11px] font-black uppercase tracking-[0.4em] opacity-60 ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>Manage your neural portfolio nodes</p>
              </div>
              <form onSubmit={async (e) => {
                e.preventDefault();
                setIsAdding(true);
                const ticker = formTicker.toUpperCase();
                const shares = parseFloat(formShares);
                try {
                  const res = await axios.get(`${API_URL}/market/quotes?tickers=${ticker}`);
                  const q = res.data[ticker];
                  if (q && !q.error) {
                    const h: Holding = { id: Math.random().toString(36).substr(2,9), ticker, shares, purchasePrice: q.price, currentPrice: q.price, purchaseDate: new Date().toISOString(), changePercent: q.change_percent };
                    savePortfolio([...portfolio, h]);
                    setFormTicker(""); setFormShares(""); setIsModalOpen(false);
                    showToast("success", "Asset Committed to Nexus");
                  } else { showToast("error", "Asset not found"); }
                } catch { showToast("error", "Engine sync failed"); }
                finally { setIsAdding(false); }
              }} className="p-12 space-y-8">
                 <div className="grid grid-cols-2 gap-8">
                    <div className="space-y-3">
                       <label className={`text-[10px] font-black uppercase tracking-widest ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>Ticker Symbol</label>
                       <input value={formTicker} onChange={e => setFormTicker(e.target.value)} required placeholder="NVDA" className={`w-full ${isQuantum || isSystem ? "bg-white/5 text-white placeholder-white/20" : "bg-[#FF8C00]/5 text-[#2D1B06]"} border-2 border-transparent focus:border-mango-accent rounded-2xl px-6 py-4 font-black uppercase outline-none transition-all`} />
                    </div>
                    <div className="space-y-3">
                       <label className={`text-[10px] font-black uppercase tracking-widest ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>Volume (Shares)</label>
                       <input type="number" value={formShares} onChange={e => setFormShares(e.target.value)} required placeholder="100" className={`w-full ${isQuantum || isSystem ? "bg-white/5 text-white placeholder-white/20" : "bg-[#FF8C00]/5 text-[#2D1B06]"} border-2 border-transparent focus:border-mango-accent rounded-2xl px-6 py-4 font-black outline-none transition-all`} />
                    </div>
                 </div>
                 <button disabled={isAdding} className="w-full bg-mango-accent text-[#090A0F] py-6 rounded-[2rem] font-black uppercase tracking-[0.3em] shadow-[0_0_30px_rgba(255,140,0,0.3)] hover:shadow-[0_0_50px_rgba(255,140,0,0.5)] hover:scale-[1.02] active:scale-95 transition-all flex items-center justify-center gap-4">
                    {isAdding ? <Loader2 size={24} className="animate-spin" /> : <Plus size={24} />}
                    {isAdding ? "SYNCING..." : "COMMIT TO PORTFOLIO"}
                 </button>
              </form>
            </motion.div>
          </div>
        )}

        {isEditingCash && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-6">
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className={`absolute inset-0 ${isQuantum || isSystem ? "bg-black/80" : "bg-[#2D1B06]/90"} backdrop-blur-2xl`} onClick={() => setIsEditingCash(false)} />
            <motion.div 
              initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} exit={{ scale: 0.9, opacity: 0 }}
              className={`relative w-full max-w-sm ${isQuantum || isSystem ? "bg-[#16181D] border border-white/10" : "bg-white"} rounded-[3rem] p-12 shadow-2xl`}
            >
               <h3 className="text-2xl font-black tracking-tighter uppercase mb-8">Update Cash Node</h3>
               <div className="relative mb-8">
                  <span className={`absolute left-6 top-1/2 -translate-y-1/2 text-2xl font-black ${isQuantum || isSystem ? "text-[#8B95A8]" : "text-[#8B6914]"}`}>$</span>
                  <input type="number" value={cashInput} onChange={e => setCashInput(e.target.value)} autoFocus className={`w-full ${isQuantum || isSystem ? "bg-white/5 text-white" : "bg-[#FF8C00]/5"} border-2 border-transparent focus:border-mango-accent rounded-2xl py-6 pl-14 pr-6 text-4xl font-black outline-none transition-all`} />
               </div>
               <div className="flex gap-4">
                  <button onClick={() => setIsEditingCash(false)} className={`flex-1 py-4 font-black uppercase text-[10px] tracking-widest ${isQuantum || isSystem ? "text-[#8B95A8] hover:text-white" : "text-[#8B6914]"}`}>Cancel</button>
                  <button onClick={() => {
                    const c = parseFloat(cashInput);
                    if (!isNaN(c)) { setCashPosition(c); localStorage.setItem("mango_portfolio_cash", c.toString()); setIsEditingCash(false); showToast("success", "Liquidity Updated"); }
                  }} className="flex-1 py-4 bg-mango-accent text-[#090A0F] rounded-2xl font-black uppercase text-[10px] tracking-widest shadow-xl">Apply Funds</button>
               </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
};

const PieTooltipContent = ({ active, payload }: any) => {
  if (active && payload && payload.length) {
    const d = payload[0].payload;
    return (
      <div className="bg-[#2D1B06] text-white p-5 rounded-2xl shadow-2xl border border-white/10 min-w-[160px]">
        <div className="flex items-center gap-3 mb-3">
          <StockLogo symbol={d.name} size="small" />
          <span className="font-black text-lg">{d.name}</span>
        </div>
        <div className="flex justify-between items-center pt-3 border-t border-white/10">
          <span className="text-[9px] font-black uppercase tracking-widest opacity-60">Weight</span>
          <span className="text-mango-accent font-black text-sm">{d.value}%</span>
        </div>
      </div>
    );
  }
  return null;
};
