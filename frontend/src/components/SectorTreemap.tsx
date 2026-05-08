"use client";

import React, { useState, useEffect, useCallback, useMemo, useRef } from "react";
import axios from "axios";
import { motion, AnimatePresence } from "framer-motion";
import {
  BarChart3,
  TrendingUp,
  Activity,
  Filter,
  Layers,
  Cpu,
  HeartPulse,
  Landmark,
  ShoppingBag,
  MessageSquare,
  Settings,
  ShoppingBasket,
  Home,
  Power,
  Box,
  ChevronDown,
  RefreshCw,
  Award,
  Flame,
  ArrowUpRight,
  ArrowDownRight,
  Sparkles,
  Grid3X3,
  Zap,
  Maximize2
} from "lucide-react";
import {
  Treemap,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
} from "recharts";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { StockLogo } from "./StockLogo";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

// ─── Sector Configuration ────────────────────────────────────────────────────
const SECTOR_CONFIG: Record<string, { color: string; icon: React.ElementType; gradient: string }> = {
  "Technology": { color: "#6366f1", icon: Cpu, gradient: "from-indigo-500/20 to-indigo-600/5" },
  "Healthcare": { color: "#ec4899", icon: HeartPulse, gradient: "from-pink-500/20 to-pink-600/5" },
  "Financials": { color: "#f59e0b", icon: Landmark, gradient: "from-amber-500/20 to-amber-600/5" },
  "Consumer Discretionary": { color: "#8b5cf6", icon: ShoppingBag, gradient: "from-violet-500/20 to-violet-600/5" },
  "Communication Services": { color: "#06b6d4", icon: MessageSquare, gradient: "from-cyan-500/20 to-cyan-600/5" },
  "Industrials": { color: "#64748b", icon: Settings, gradient: "from-slate-500/20 to-slate-600/5" },
  "Consumer Staples": { color: "#10b981", icon: ShoppingBasket, gradient: "from-emerald-500/20 to-emerald-600/5" },
  "Energy": { color: "#ef4444", icon: Flame, gradient: "from-red-500/20 to-red-600/5" },
  "Materials": { color: "#78716c", icon: Box, gradient: "from-stone-500/20 to-stone-600/5" },
  "Real Estate": { color: "#14b8a6", icon: Home, gradient: "from-teal-500/20 to-teal-600/5" },
  "Utilities": { color: "#a855f7", icon: Power, gradient: "from-purple-500/20 to-purple-600/5" },
};

const METRIC_OPTIONS = [
  { id: "change", label: "Price Δ", icon: Activity, description: "Daily price change percentage" },
  { id: "quality", label: "Quality", icon: Award, description: "CAN SLIM fundamental composite score" },
  { id: "rs", label: "Rel. Strength", icon: TrendingUp, description: "Relative strength vs industry benchmark" },
  { id: "marketcap", label: "Cap Size", icon: BarChart3, description: "Equity valuation footprint" },
  { id: "volume", label: "Volume Flux", icon: Layers, description: "Trading liquidity velocity" },
];

const TIMEFRAME_OPTIONS = [
  { id: "1D", label: "1D" },
  { id: "1W", label: "1W" },
  { id: "1M", label: "1M" },
  { id: "3M", label: "3M" },
  { id: "6M", label: "6M" },
  { id: "1Y", label: "1Y" },
];

// ─── Color Scales ────────────────────────────────────────────────────────────
function getChangeColor(value: number, metric: string): string {
  if (metric === "quality") {
    if (value >= 80) return "var(--mango-success)";
    if (value >= 60) return "#34d399";
    if (value >= 40) return "#fbbf24";
    if (value >= 20) return "#f97316";
    return "var(--mango-error)";
  }

  if (metric === "rs" || metric === "change") {
    if (value >= 5) return "var(--mango-success)";
    if (value >= 2) return "#34d399";
    if (value >= 0.5) return "#6ee7b7";
    if (value >= -0.5) return "rgba(255,140,0,0.12)"; // Neutral gray
    if (value >= -2) return "#fca5a5";
    if (value >= -5) return "#f87171";
    return "var(--mango-error)";
  }

  if (metric === "marketcap" || metric === "volume") {
    return "#6366f1"; // Primary blue for size/volume metrics
  }

  return "rgba(255,140,0,0.12)";
}

function getChangeColorOpacity(value: number, metric: string): number {
  if (metric === "quality") {
    return Math.max(0.4, Math.min(1, value / 100));
  }
  const absVal = Math.abs(value);
  if (metric === "change" || metric === "rs") {
    if (absVal < 0.5) return 0.2;
    return Math.max(0.4, Math.min(1, absVal / 5));
  }
  return 0.7;
}

// ─── Format Helpers ──────────────────────────────────────────────────────────
function formatNumber(num: number): string {
  if (num >= 1e12) return `$${(num / 1e12).toFixed(2)}T`;
  if (num >= 1e9) return `$${(num / 1e9).toFixed(1)}B`;
  if (num >= 1e6) return `$${(num / 1e6).toFixed(1)}M`;
  return num.toLocaleString();
}

function formatVolume(vol: number): string {
  if (vol >= 1e9) return `${(vol / 1e9).toFixed(1)}B`;
  if (vol >= 1e6) return `${(vol / 1e6).toFixed(1)}M`;
  return vol.toLocaleString();
}

// ─── Mini Sparkline Component ────────────────────────────────────────────────
function MiniSparkline({ data, positive }: { data: number[]; positive: boolean }) {
  if (!data || data.length < 2) return null;

  const width = 60;
  const height = 20;
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;

  const points = data.map((val, i) => {
    const x = (i / (data.length - 1)) * width;
    const y = height - ((val - min) / range) * (height - 4) - 2;
    return `${x},${y}`;
  }).join(" ");

  const areaPoints = `0,${height} ${points} ${width},${height}`;

  return (
    <svg width={width} height={height} className="opacity-80">
      <defs>
        <linearGradient id={`spark-${positive ? "up" : "down"}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={positive ? "var(--mango-success)" : "var(--mango-error)"} stopOpacity="0.4" />
          <stop offset="100%" stopColor={positive ? "var(--mango-success)" : "var(--mango-error)"} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon points={areaPoints} fill={`url(#spark-${positive ? "up" : "down"})`} />
      <polyline
        points={points}
        fill="none"
        stroke={positive ? "var(--mango-success)" : "var(--mango-error)"}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

// ─── Custom Treemap Content ──────────────────────────────────────────────────
interface TreemapNode {
  name: string;
  ticker?: string;
  sector?: string;
  price?: number;
  change_percent?: number;
  quality_score?: number;
  market_cap?: number;
  volume?: number;
  color_value?: number;
  momentum?: { rs_1m: number; rs_3m: number; rs_6m: number; trend: string };
  canslim_pass?: boolean;
  sparkline?: number[];
  pe_ratio?: number;
  roe?: number;
  revenue_growth?: number;
  net_margin?: number;
  children?: TreemapNode[];
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  depth?: number;
}

function CustomTreemapContent(props: {
  root?: TreemapNode;
  depth?: number;
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  index?: number;
  name?: string;
  ticker?: string;
  price?: number;
  change_percent?: number;
  color_value?: number;
  canslim_pass?: boolean;
  sparkline?: number[];
  metric: string;
  onStockClick?: (ticker: string) => void;
}) {
  const { x = 0, y = 0, width = 0, height = 0, depth = 0, name, ticker, price, change_percent, color_value, canslim_pass, sparkline, metric, onStockClick } = props;

  // Sector container (depth 0)
  if (depth === 0) {
    const sectorConfig = SECTOR_CONFIG[name || ""] || { color: "#64748b", icon: Layers };
    const SectorIcon = sectorConfig.icon;
    const avgChange = (props.root?.children?.reduce((sum: number, c: TreemapNode) => sum + (c.change_percent || 0), 0) || 0) / (props.root?.children?.length || 1) || 0;
    const isPositive = avgChange >= 0;

    return (
      <g>
        <rect
          x={x}
          y={y}
          width={width}
          height={height}
          fill="#FFFAF5"
          stroke="rgba(255,255,255,0.05)"
          strokeWidth="1"
          rx="12"
        />
        
        {/* Glow effect for sector */}
        <rect
          x={x + 2}
          y={y + 2}
          width={width - 4}
          height={height - 4}
          fill={sectorConfig.color}
          opacity="0.03"
          rx="10"
        />

        {/* Sector Label */}
        {width > 100 && height > 40 && (
          <g>
            <rect x={x + 12} y={y + 12} width={28} height={28} rx="8" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.05)" />
            <foreignObject x={x + 18} y={y + 18} width={16} height={16}>
              <SectorIcon size={16} style={{ color: sectorConfig.color }} />
            </foreignObject>
            
            <text
              x={x + 50}
              y={y + 26}
              fill="#ffffff"
              fontSize={width > 180 ? "14" : "12"}
              fontWeight="900"
              fontFamily="Inter, sans-serif"
              letterSpacing="-0.02em"
            >
              {name}
            </text>
            
            <text
              x={x + 50}
              y={y + 40}
              fill={isPositive ? "var(--mango-success)" : "var(--mango-error)"}
              fontSize="10"
              fontWeight="800"
              fontFamily="JetBrains Mono, monospace"
            >
              {isPositive ? "▲" : "▼"} {avgChange >= 0 ? "+" : ""}{avgChange.toFixed(2)}%
            </text>
          </g>
        )}
      </g>
    );
  }

  // Stock Leaf (depth 1)
  const isPositive = (change_percent || 0) >= 0;
  const bgColor = getChangeColor(color_value || 0, metric);
  const bgOpacity = getChangeColorOpacity(color_value || 0, metric);

  const showTicker = width > 40 && height > 25;
  const showChange = width > 65 && height > 40;
  const showSparkline = width > 110 && height > 60;

  return (
    <motion.g
      onClick={() => onStockClick?.(ticker || "")}
      style={{ cursor: "pointer" }}
      whileHover={{ scale: 1.01 }}
    >
      <rect
        x={x + 1}
        y={y + 1}
        width={width - 2}
        height={height - 2}
        fill={bgColor}
        fillOpacity={bgOpacity}
        stroke="rgba(255,255,255,0.1)"
        strokeWidth="0.5"
        rx="6"
        className="transition-all duration-300 hover:stroke-white/40"
      />

      {/* Decorative inner glow for positive/negative */}
      <rect
        x={x + 4}
        y={y + 4}
        width={width - 8}
        height={height - 8}
        fill={isPositive ? "var(--mango-success)" : "var(--mango-error)"}
        opacity={bgOpacity * 0.15}
        rx="4"
        pointerEvents="none"
      />

      {showTicker && (
        <text
          x={x + 10}
          y={y + 22}
          fill="#ffffff"
          fontSize={width > 90 ? "14" : "11"}
          fontWeight="900"
          fontFamily="JetBrains Mono, monospace"
          letterSpacing="-0.04em"
        >
          {ticker}
        </text>
      )}

      {showChange && (
        <text
          x={x + 10}
          y={y + 38}
          fill="rgba(255,255,255,0.9)"
          fontSize="11"
          fontWeight="700"
          fontFamily="JetBrains Mono, monospace"
        >
          {isPositive ? "+" : ""}{(change_percent ?? 0).toFixed(2)}%
        </text>
      )}

      {showSparkline && sparkline && sparkline.length > 1 && (
        <foreignObject x={x + width - 70} y={y + height - 30} width={60} height={20}>
          <MiniSparkline data={sparkline} positive={isPositive} />
        </foreignObject>
      )}

      {canslim_pass && width > 30 && (
        <circle cx={x + width - 12} cy={y + 12} r={3} fill="var(--mango-success)" className="animate-pulse shadow-[0_0_8px_var(--mango-success)]" />
      )}
    </motion.g>
  );
}

// ─── Tooltip Component ───────────────────────────────────────────────────────
function TreemapTooltip({ active, payload }: { active?: boolean; payload?: Array<{ payload: TreemapNode }>; metric: string }) {
  if (!active || !payload || payload.length === 0) return null;
  const node = payload[0]?.payload;
  if (!node || !node.ticker) return null;

  const isPositive = (node.change_percent || 0) >= 0;
  const sectorConfig = SECTOR_CONFIG[node.sector || ""] || { color: "#64748b", icon: Layers };

  return (
    <div className="bg-mango-card border border-mango-border rounded-[2rem] p-6 shadow-2xl min-w-[320px] backdrop-blur-2xl">
      <div className="flex items-center gap-5 mb-5">
        <div className="w-14 h-14 rounded-2xl bg-white flex items-center justify-center p-2 shadow-xl ring-4 ring-white/5">
          <StockLogo symbol={node.ticker} size="large" />
        </div>
        <div>
          <div className="flex items-center gap-3">
            <span className="font-black text-mango-primary text-2xl tracking-tighter">{node.ticker}</span>
            {node.canslim_pass && (
              <span className="px-2 py-0.5 bg-mango-accent/10 border border-mango-accent/20 text-mango-accent text-[9px] font-black rounded-full uppercase tracking-widest shadow-[0_0_15px_rgba(255,140,0,0.1)]">
                QUANTUM PASS
              </span>
            )}
          </div>
          <p className="text-xs text-[#A07820] font-bold uppercase tracking-wide truncate max-w-[180px]">{node.name}</p>
        </div>
      </div>

      <div className="flex items-baseline gap-4 mb-6">
        <span className="text-4xl font-mono font-black text-mango-primary tracking-tighter">${node.price?.toFixed(2)}</span>
        <span className={`text-lg font-mono font-bold flex items-center gap-1 ${isPositive ? "text-mango-success" : "text-mango-error"}`}>
          {isPositive ? "▲" : "▼"} {Math.abs(node.change_percent || 0).toFixed(2)}%
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-6">
        <div className="bg-mango-card-elevated/50 rounded-2xl p-3 border border-mango-border">
          <p className="text-[9px] text-[#8B6914] font-black uppercase tracking-widest mb-1">Valuation</p>
          <p className="text-base font-mono font-black text-mango-primary">{formatNumber(node.market_cap || 0)}</p>
        </div>
        <div className="bg-mango-card-elevated/50 rounded-2xl p-3 border border-mango-border">
          <p className="text-[9px] text-[#8B6914] font-black uppercase tracking-widest mb-1">IEX Volume</p>
          <p className="text-base font-mono font-black text-mango-primary">{formatVolume(node.volume || 0)}</p>
        </div>
        <div className="bg-mango-card-elevated/50 rounded-2xl p-3 border border-mango-border">
          <p className="text-[9px] text-[#8B6914] font-black uppercase tracking-widest mb-1">Quality</p>
          <p className="text-base font-mono font-black" style={{ color: getChangeColor(node.quality_score || 0, "quality") }}>
            {node.quality_score?.toFixed(0)}/100
          </p>
        </div>
        <div className="bg-mango-card-elevated/50 rounded-2xl p-3 border border-mango-border">
          <p className="text-[9px] text-[#8B6914] font-black uppercase tracking-widest mb-1">P/E Ratio</p>
          <p className="text-base font-mono font-black text-mango-primary">{node.pe_ratio?.toFixed(1) || "—"}</p>
        </div>
      </div>

      {node.momentum && (
        <div className="bg-mango-card-elevated/50 rounded-2xl p-4 border border-mango-border mb-4">
          <div className="flex justify-between items-center mb-3">
             <p className="text-[9px] text-[#8B6914] font-black uppercase tracking-widest">Relative Strength Flux</p>
             <span className={`px-2 py-0.5 rounded-full text-[8px] font-black uppercase tracking-widest ${
                node.momentum.trend === "bullish" ? "bg-mango-success/10 text-mango-success" :
                node.momentum.trend === "bearish" ? "bg-mango-error/10 text-mango-error" :
                "bg-mango-card-elevated text-[#A07820]"
             }`}>
               {node.momentum.trend}
             </span>
          </div>
          <div className="grid grid-cols-3 gap-2">
             {["1M", "3M", "6M"].map((p, i) => (
                <div key={p} className="text-center">
                   <p className="text-[10px] font-bold text-[#8B6914] mb-1">{p}</p>
                   <p className={`text-xs font-mono font-black ${[node.momentum?.rs_1m, node.momentum?.rs_3m, node.momentum?.rs_6m][i]! >= 0 ? "text-mango-success" : "text-mango-error"}`}>
                      {[node.momentum?.rs_1m, node.momentum?.rs_3m, node.momentum?.rs_6m][i]! >= 0 ? "+" : ""}{[node.momentum?.rs_1m, node.momentum?.rs_3m, node.momentum?.rs_6m][i]?.toFixed(1)}%
                   </p>
                </div>
             ))}
          </div>
        </div>
      )}

      <div className="flex items-center gap-3 pt-4 border-t border-mango-border">
        <div className="w-2.5 h-2.5 rounded-full shadow-[0_0_10px_currentColor]" style={{ backgroundColor: sectorConfig.color, color: sectorConfig.color }} />
        <span className="text-[10px] text-[#A07820] font-black uppercase tracking-[0.2em]">{node.sector}</span>
      </div>
    </div>
  );
}

// ─── Main Component ──────────────────────────────────────────────────────────

export function SectorTreemap() {
  const { handleSearch } = useView();
  const { language, t } = useLanguage();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [metric, setMetric] = useState("change");
  const [timeframe, setTimeframe] = useState("1D");
  const [selectedSectors, setSelectedSectors] = useState<string[]>([]);
  const [minQuality, setMinQuality] = useState(0);
  const [availableSectors, setAvailableSectors] = useState<string[]>([]);
  const [stats, setStats] = useState({ totalMarketCap: 0, totalStocks: 0, avgChange: 0 });

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        metric,
        timeframe,
        min_quality: minQuality.toString(),
        sectors: selectedSectors.join(","),
      });
      const response = await axios.get(`${API_URL}/treemap/sector-treemap?${params}`);
      setData(response.data);
      setStats({
        totalMarketCap: response.data.total_market_cap || 0,
        totalStocks: response.data.total_stocks || 0,
        avgChange: (response.data.sectors?.reduce((sum: number, s: any) => sum + (s.avg_change || 0), 0) || 0) / (response.data.sectors?.length || 1),
      });
    } catch (err) {
      console.error("Treemap fetch failed:", err);
    } finally {
      setLoading(false);
    }
  }, [metric, timeframe, minQuality, selectedSectors]);

  useEffect(() => {
    axios.get(`${API_URL}/treemap/sectors`).then((res) => setAvailableSectors(Object.keys(res.data)));
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const treemapData = useMemo(() => {
    if (!data?.sectors) return [];
    return data.sectors.map((sector: any) => ({
      name: sector.name,
      children: sector.children?.map((stock: any) => ({
        ...stock,
        name: stock.ticker,
        size: stock.market_cap || 1,
      })),
    }));
  }, [data]);

  const marketBreadth = useMemo(() => {
    if (!data?.sectors) return { advancing: 0, declining: 0, unchanged: 0 };
    let advancing = 0, declining = 0, unchanged = 0;
    data.sectors.forEach((s: any) => {
      s.children?.forEach((stock: any) => {
        const chg = stock.change_percent || 0;
        if (chg > 0.5) advancing++;
        else if (chg < -0.5) declining++;
        else unchanged++;
      });
    });
    return { advancing, declining, unchanged };
  }, [data]);

  return (
    <div className="h-full flex flex-col bg-mango-bg text-mango-primary overflow-hidden">
      
      {/* --- Quantum Header --- */}
      <div className="relative px-8 pt-10 pb-8 border-b border-mango-border bg-mango-card">
        <div className="absolute top-0 right-0 w-96 h-96 bg-mango-accent/5 blur-[100px] pointer-events-none rounded-full" />
        
        <div className="relative z-10 flex flex-col xl:flex-row justify-between items-start xl:items-center gap-8">
          <div className="flex items-center gap-6">
            <div className="p-4 rounded-[1.5rem] bg-gradient-to-br from-mango-accent/20 to-transparent border border-mango-accent/30 shadow-[0_0_30px_rgba(255,140,0,0.1)]">
              <Grid3X3 size={28} className="text-mango-accent" />
            </div>
            <div>
              <h1 className="text-4xl font-black tracking-tighter text-[#2D1B06]">
                Market <span className="text-transparent bg-clip-text bg-gradient-to-r from-mango-accent to-emerald-400 animate-gradient-x">Vortex</span>.
              </h1>
              <p className="text-sm font-bold text-[#8B6914] uppercase tracking-widest mt-1">
                Institutional Sector Visualization Hub
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <div className="px-5 py-3 bg-mango-card-elevated/30 rounded-[1.5rem] border border-mango-border flex items-center gap-4">
              <div className="flex flex-col">
                <span className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest">Active Entities</span>
                <span className="text-lg font-mono font-black text-mango-primary">{stats.totalStocks}</span>
              </div>
              <div className="h-8 w-px bg-mango-card-elevated" />
              <div className="flex flex-col">
                <span className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest">Aggregate Cap</span>
                <span className="text-lg font-mono font-black text-mango-primary">{formatNumber(stats.totalMarketCap)}</span>
              </div>
            </div>
            
            <div className={`px-5 py-3 rounded-[1.5rem] border flex items-center gap-3 ${
              stats.avgChange >= 0 ? "bg-mango-success/10 border-mango-success/20" : "bg-mango-error/10 border-mango-error/20"
            }`}>
              <Zap size={16} className={stats.avgChange >= 0 ? "text-mango-success" : "text-mango-error"} />
              <div className="flex flex-col">
                <span className="text-[9px] font-black opacity-60 uppercase tracking-widest">Market Bias</span>
                <span className={`text-lg font-mono font-black ${stats.avgChange >= 0 ? "text-mango-success" : "text-mango-error"}`}>
                  {stats.avgChange >= 0 ? "+" : ""}{stats.avgChange.toFixed(2)}%
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Breadth Visualizer */}
        <div className="mt-8 flex items-center gap-6">
          <div className="flex items-center gap-3">
             <Activity size={14} className="text-[#8B6914]" />
             <span className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.3em]">Breadth Flux</span>
          </div>
          <div className="flex-1 h-3 bg-mango-card-elevated/50 rounded-full overflow-hidden flex shadow-inner border border-mango-border">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${(marketBreadth.advancing / (marketBreadth.advancing + marketBreadth.declining + marketBreadth.unchanged || 1)) * 100}%` }}
              className="h-full bg-mango-success/80 shadow-[0_0_15px_rgba(255,140,0,0.3)]"
            />
            <div
              className="h-full bg-mango-card-elevated"
              style={{ width: `${(marketBreadth.unchanged / (marketBreadth.advancing + marketBreadth.declining + marketBreadth.unchanged || 1)) * 100}%` }}
            />
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${(marketBreadth.declining / (marketBreadth.advancing + marketBreadth.declining + marketBreadth.unchanged || 1)) * 100}%` }}
              className="h-full bg-mango-error/80 shadow-[0_0_15px_rgba(255,75,75,0.3)]"
            />
          </div>
          <div className="flex items-center gap-6 font-mono text-xs font-black">
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-mango-success" />
              <span className="text-mango-success">{marketBreadth.advancing}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-gray-600" />
              <span className="text-[#8B6914]">{marketBreadth.unchanged}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-mango-error" />
              <span className="text-mango-error">{marketBreadth.declining}</span>
            </div>
          </div>
        </div>
      </div>

      {/* --- Control Bar --- */}
      <div className="px-8 py-4 bg-mango-bg border-b border-mango-border flex flex-wrap items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5 p-1.5 bg-mango-card-elevated/30 rounded-2xl border border-mango-border">
            {METRIC_OPTIONS.map((opt) => (
              <button
                key={opt.id}
                onClick={() => setMetric(opt.id)}
                className={`flex items-center gap-2 px-4 py-2 rounded-xl text-[11px] font-black uppercase tracking-widest transition-all duration-300 ${
                  metric === opt.id ? "bg-mango-card-elevated text-[#2D1B06] shadow-lg" : "text-[#8B6914] hover:text-mango-text-muted"
                }`}
              >
                <opt.icon size={12} />
                <span className="hidden md:inline">{opt.label}</span>
              </button>
            ))}
          </div>

          <div className="flex items-center gap-1.5 p-1.5 bg-mango-card-elevated/30 rounded-2xl border border-mango-border">
            {TIMEFRAME_OPTIONS.map((tf) => (
              <button
                key={tf.id}
                onClick={() => setTimeframe(tf.id)}
                className={`px-4 py-2 rounded-xl text-[11px] font-black uppercase tracking-widest transition-all duration-300 ${
                  timeframe === tf.id ? "bg-mango-card-elevated text-[#2D1B06]" : "text-[#8B6914] hover:text-mango-text-muted"
                }`}
              >
                {tf.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-4">
           <div className="flex items-center gap-3 px-4 py-2 bg-mango-card-elevated/30 rounded-2xl border border-mango-border">
              <Award size={14} className="text-mango-accent" />
              <span className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest">MIN QLTY</span>
              <input 
                type="range" min="0" max="90" step="10" value={minQuality} 
                onChange={(e) => setMinQuality(parseInt(e.target.value))}
                className="w-24 accent-mango-accent" 
              />
              <span className="text-xs font-mono font-black text-mango-accent w-6 text-center">{minQuality}</span>
           </div>
           
           <button 
            onClick={fetchData} 
            className="p-3 bg-mango-card-elevated/30 border border-mango-border rounded-2xl text-[#8B6914] hover:text-mango-primary hover:bg-mango-card-elevated transition-all shadow-xl"
           >
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
           </button>
        </div>
      </div>

      {/* --- Treemap Engine --- */}
      <div className="flex-1 p-6 min-h-0 relative">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(99,102,241,0.03)_0%,transparent_100%)] pointer-events-none" />
        
        {loading ? (
          <div className="h-full flex flex-col items-center justify-center space-y-8">
            <div className="relative w-24 h-24">
              <div className="absolute inset-0 rounded-full border-b-2 border-mango-accent animate-spin" />
              <div className="absolute inset-4 rounded-full border-t-2 border-blue-500 animate-spin-slow" />
              <div className="absolute inset-0 flex items-center justify-center">
                <Grid3X3 size={32} className="text-mango-accent/50 animate-pulse" />
              </div>
            </div>
            <div className="text-center">
              <p className="text-xl font-black text-mango-primary uppercase tracking-tighter">Initializing Vortex Engine</p>
              <p className="text-xs font-bold text-[#8B6914] mt-2 uppercase tracking-[0.4em]">Aggregating Sector Liquidity</p>
            </div>
          </div>
        ) : treemapData.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <Treemap
              data={treemapData as any}
              dataKey="size"
              aspectRatio={16 / 9}
              stroke="transparent"
              content={(props: any) => (
                <CustomTreemapContent {...props} metric={metric} onStockClick={(t) => handleSearch(t)} />
              )}
            >
              <RechartsTooltip content={<TreemapTooltip metric={metric} />} cursor={false} />
            </Treemap>
          </ResponsiveContainer>
        ) : (
          <div className="h-full flex flex-col items-center justify-center space-y-6 opacity-30 grayscale">
            <Maximize2 size={64} className="text-[#8B6914]" />
            <div className="text-center">
               <p className="text-xl font-black text-mango-primary uppercase tracking-tighter">Zero Flux Detected</p>
               <p className="text-xs font-bold text-[#8B6914] mt-2 uppercase tracking-[0.4em]">Adjust filters for data re-sync</p>
            </div>
          </div>
        )}
      </div>

      {/* --- Terminal Footer --- */}
      <div className="px-8 py-4 bg-mango-card border-t border-mango-border">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <div className="w-1.5 h-1.5 rounded-full bg-mango-accent shadow-[0_0_8px_rgba(255,140,0,0.8)]" />
              <span className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest">Stream Active</span>
            </div>
            <span className="text-[10px] font-black text-[#6B5210] uppercase tracking-widest">
              {data?.timestamp ? `Node L7: ${new Date(data.timestamp).toLocaleTimeString()}` : "Initializing Node..."}
            </span>
            <span className="text-[10px] font-black text-[#6B5210] uppercase tracking-widest">Source: {data?.source || "Institutional Feed"}</span>
          </div>
          
          <div className="flex items-center gap-2 opacity-50">
            <Sparkles size={12} className="text-mango-accent" />
            <span className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest">Quantum Analytics Enabled</span>
          </div>
        </div>
      </div>
    </div>
  );
}
