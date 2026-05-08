"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import {
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";
import {
  Globe,
  Users,
  Building2,
  User,
  Calendar,
  Loader2,
  ExternalLink,
  Info,
} from "lucide-react";
import { StockLogo } from "./StockLogo";
import { useLanguage } from "@/context/LanguageContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface HeaderData {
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

interface ProfileData {
  summary: string;
  sector: string;
  industry: string;
  ceo: string;
  employees: number;
  website: string;
  city: string;
  country: string;
  ipoDate: number;
  logo: string;
}

interface FinancialSnapshot {
  marketData: {
    marketCap: number;
    enterpriseValue: number;
    sharesOutstanding: number;
    beta: number;
    industry: string;
  };
  wallStreetView: {
    analystRating: string;
    targetMeanPrice: number;
    numberOfAnalystOpinions: number;
    trailingPE: number;
    forwardPE: number;
  };
  historicalGrowth: {
    revenue3Y: number;
    eps3Y: number;
    ocf3Y: number;
    fcf3Y: number;
  };
  forecastedGrowth: {
    revenue3Y: number;
    eps3Y: number;
    ocf3Y: number;
    fcf3Y: number;
  };
  marginsReturns: {
    grossMargin: number;
    netProfitMargin: number;
    roe: number;
    roce: number;
  };
  dividends: {
    dps: number;
    payoutRatio: number;
    divYield: number;
    dps3YCAGR: number;
  };
}

interface PricePoint {
  date: string;
  close: number;
  volume: number;
}

interface Peer {
  symbol: string;
  name: string;
  price: number;
  changePercent: number;
  rating: string;
}

interface OverviewData {
  ticker: string;
  header: HeaderData;
  profile: ProfileData;
  financial_snapshot: FinancialSnapshot;
  price_dynamic: { history: PricePoint[] };
  peers: Peer[];
}

const SUB_TABS = ["Financial Snapshot", "Price Dynamic", "Peers", "About"];

function fmtB(value: number): string {
  if (!value) return "---";
  if (Math.abs(value) >= 1e12) return `$${(value / 1e12).toFixed(2)}T`;
  if (Math.abs(value) >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
  if (Math.abs(value) >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
  return `$${value.toFixed(2)}`;
}

function fmtPct(value: number): string {
  if (value === undefined || value === null) return "---";
  return `${value >= 0 ? "+" : ""}${value.toFixed(2)}%`;
}

function fmtLarge(value: number): string {
  if (!value) return "---";
  if (Math.abs(value) >= 1e12) return `${(value / 1e12).toFixed(2)}T`;
  if (Math.abs(value) >= 1e9) return `${(value / 1e9).toFixed(2)}B`;
  if (Math.abs(value) >= 1e6) return `${(value / 1e6).toFixed(2)}M`;
  return `${value.toFixed(2)}`;
}

export const AssetOverview = ({ ticker, initialSubTab = "Financial Snapshot" }: { ticker: string, initialSubTab?: string }) => {
  const { t } = useLanguage();
  const [data, setData] = useState<OverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeSubTab, setActiveSubTab] = useState(initialSubTab);
  const [chartPeriod, setChartPeriod] = useState("1Y");

  useEffect(() => {
    setActiveSubTab(initialSubTab);
  }, [initialSubTab]);

  useEffect(() => {
    const fetchOverview = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API_URL}/analysis/overview/${ticker}`);
        setData(response.data);
      } catch (err) {
        console.error("Error fetching overview:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchOverview();
  }, [ticker]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 gap-4">
        <Loader2 className="animate-spin text-mango-accent" size={32} />
        <p className="text-mango-secondary font-bold uppercase tracking-widest text-[10px]">Cargando vista...</p>
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="space-y-0 max-w-[1400px] mx-auto px-8 animate-in fade-in duration-700">
      {/* Sub Tabs */}
      <div className="flex gap-6 px-2 mb-6 border-b border-mango-border">
        {SUB_TABS.map((sub) => (
          <button
            key={sub}
            onClick={() => setActiveSubTab(sub)}
            className={`pb-3 text-sm font-bold transition-all relative ${
              activeSubTab === sub ? "text-mango-primary" : "text-mango-secondary hover:text-mango-primary"
            }`}
          >
            {sub}
            {activeSubTab === sub && (
              <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-mango-accent rounded-full" />
            )}
          </button>
        ))}
      </div>

      {activeSubTab === "Financial Snapshot" && (
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Financial Snapshot Card */}
          <div className="xl:col-span-1 bg-mango-card rounded-2xl border border-mango-border shadow-sm p-6">
            <h3 className="text-lg font-black mb-6">Financial Snapshot</h3>

            <SectionTitle title="Market Data" />
            <MetricRow label="Market Cap" value={fmtB(data.financial_snapshot?.marketData?.marketCap)} />
            <MetricRow label="EV" value={fmtB(data.financial_snapshot?.marketData?.enterpriseValue)} />
            <MetricRow label="Shares Outstanding" value={fmtLarge(data.financial_snapshot?.marketData?.sharesOutstanding)} />
            <MetricRow label="Beta" value={(data.financial_snapshot?.marketData?.beta ?? 0).toFixed(2)} />
            <MetricRow label="Industry" value={data.financial_snapshot?.marketData?.industry || "---"} />

            <SectionTitle title="Wall Street View" className="mt-6" />
            <MetricRow label="Analyst Rating" value={data.financial_snapshot?.wallStreetView?.analystRating || "---"} highlight />
            <MetricRow label="Analyst Target Price" value={data.financial_snapshot?.wallStreetView?.targetMeanPrice ? `$${data.financial_snapshot.wallStreetView.targetMeanPrice.toFixed(2)}` : "---"} />
            <MetricRow label="Number of Analysts" value={data.financial_snapshot?.wallStreetView?.numberOfAnalystOpinions || "---"} />
            <MetricRow label="P/E" value={data.financial_snapshot?.wallStreetView?.trailingPE ? data.financial_snapshot.wallStreetView.trailingPE.toFixed(2) : "---"} />

            <SectionTitle title="Historical 3Y Growth Rate" className="mt-6" />
            <MetricRow label="Revenue" value={fmtPct(data.financial_snapshot?.historicalGrowth?.revenue3Y)} />
            <MetricRow label="EPS" value={fmtPct(data.financial_snapshot?.historicalGrowth?.eps3Y)} />
            <MetricRow label="Operating Cash Flow" value={fmtPct(data.financial_snapshot?.historicalGrowth?.ocf3Y)} />
            <MetricRow label="Free Cash Flow" value={fmtPct(data.financial_snapshot?.historicalGrowth?.fcf3Y)} />

            <SectionTitle title="Margins & Returns" className="mt-6" />
            <MetricRow label="Gross Margin" value={`${((data.financial_snapshot.marginsReturns.grossMargin ?? 0) * 100).toFixed(2)}%`} />
            <MetricRow label="Net Profit Margin" value={`${((data.financial_snapshot.marginsReturns.netProfitMargin ?? 0) * 100).toFixed(2)}%`} />
            <MetricRow label="ROE" value={`${((data.financial_snapshot.marginsReturns.roe ?? 0) * 100).toFixed(2)}%`} />
            <MetricRow label="ROCE" value={`${(data.financial_snapshot.marginsReturns.roce ?? 0).toFixed(2)}%`} />

            <SectionTitle title="Dividends" className="mt-6" />
            <MetricRow label="DPS" value={data.financial_snapshot.dividends.dps ? `$${data.financial_snapshot.dividends.dps.toFixed(2)}` : "---"} />
            <MetricRow label="Payout Ratio" value={`${data.financial_snapshot.dividends.payoutRatio?.toFixed(2) ?? "---"}%`} />
            <MetricRow label="Div. Yield" value={`${data.financial_snapshot.dividends.divYield?.toFixed(2) ?? "---"}%`} />
            <MetricRow label="DPS Last 3Y CAGR" value={data.financial_snapshot?.dividends?.dps3YCAGR ? fmtPct(data.financial_snapshot.dividends.dps3YCAGR) : "---"} />
          </div>

          {/* Price Dynamic Chart */}
          <div className="xl:col-span-2 bg-mango-card rounded-2xl border border-mango-border shadow-sm p-6">
            <div className="flex justify-between items-center mb-6">
              <h3 className="text-lg font-black">Price Dynamic</h3>
              <div className="flex gap-1 bg-mango-bg p-1 rounded-xl">
                {["1M", "3M", "6M", "1Y", "3Y", "5Y"].map((range) => (
                  <button
                    key={range}
                    onClick={() => setChartPeriod(range)}
                    className={`px-3 py-1.5 rounded-lg text-[10px] font-black transition-all ${
                      chartPeriod === range
                        ? "bg-mango-card shadow-sm text-mango-primary"
                        : "text-mango-secondary hover:text-mango-primary"
                    }`}
                  >
                    {range}
                  </button>
                ))}
              </div>
            </div>
            <div className="chart-h-lg w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.price_dynamic.history}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--mango-border)" />
                  <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: "var(--mango-secondary)" }} minTickGap={60} />
                  <YAxis orientation="right" axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: "var(--mango-secondary)" }} domain={["auto", "auto"]} tickFormatter={(v: number) => `$${v.toFixed(0)}`} />
                  <Tooltip contentStyle={{ borderRadius: "12px", border: "none", boxShadow: "0 10px 15px -3px rgb(0 0 0 / 0.1)", background: "var(--mango-card)" }} formatter={(value) => [`$${Number(value).toFixed(2)}`, "Price"]} />
                  <Line type="monotone" dataKey="close" stroke="var(--mango-accent)" strokeWidth={2} dot={false} activeDot={{ r: 5, fill: "var(--mango-accent)", stroke: "#fff", strokeWidth: 2 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {activeSubTab === "Price Dynamic" && (
        <div className="bg-mango-card rounded-2xl border border-mango-border shadow-sm p-6">
          <div className="chart-h-xl w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.price_dynamic.history}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--mango-border)" />
                <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: "var(--mango-secondary)" }} minTickGap={60} />
                <YAxis orientation="right" axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: "var(--mango-secondary)" }} domain={["auto", "auto"]} tickFormatter={(v: number) => `$${v.toFixed(0)}`} />
                <Tooltip contentStyle={{ borderRadius: "12px", border: "none", boxShadow: "0 10px 15px -3px rgb(0 0 0 / 0.1)", background: "var(--mango-card)" }} formatter={(value) => [`$${Number(value).toFixed(2)}`, "Price"]} />
                <Line type="monotone" dataKey="close" stroke="var(--mango-accent)" strokeWidth={2} dot={false} activeDot={{ r: 5, fill: "var(--mango-accent)", stroke: "#fff", strokeWidth: 2 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {activeSubTab === "Peers" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {data.peers.map((peer, idx) => (
            <div key={idx} className="bg-mango-card p-5 rounded-2xl border border-mango-border shadow-sm hover:border-mango-accent transition-all cursor-pointer group">
              <div className="flex justify-between items-start mb-4">
                <div className="flex items-center gap-3">
                  <StockLogo symbol={peer.symbol} size="small" />
                  <div>
                    <p className="font-black text-sm">{peer.symbol}</p>
                    <p className="text-[10px] text-mango-secondary truncate w-28">{peer.name}</p>
                  </div>
                </div>
                <div className={`text-[10px] font-black px-2 py-1 rounded-lg ${peer.rating === "Buy" ? "bg-green-50 text-green-600" : peer.rating === "Sell" ? "bg-red-50 text-red-600" : "bg-yellow-50 text-yellow-600"}`}>
                  {peer.rating}
                </div>
              </div>
              <div className="flex justify-between items-end">
                <p className="font-black text-lg">${(peer.price ?? 0).toFixed(2)}</p>
                <p className={`text-xs font-bold ${(peer.changePercent ?? 0) >= 0 ? "text-green-600" : "text-red-600"}`}>
                  {(peer.changePercent ?? 0) >= 0 ? "+" : ""}{(peer.changePercent ?? 0).toFixed(2)}%
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeSubTab === "About" && (
        <div className="bg-mango-card rounded-2xl border border-mango-border shadow-sm overflow-hidden">
          <div className="p-8 lg:p-10 flex flex-col lg:flex-row gap-10">
            <div className="lg:w-1/4 flex flex-col items-center border-b lg:border-b-0 lg:border-r border-mango-border pb-8 lg:pb-0 lg:pr-10">
              <StockLogo symbol={ticker} size="xl" src={data.header.image} />
              <h3 className="mt-4 text-xl font-black">{data.header.name}</h3>
              <div className="mt-6 flex flex-col gap-3 w-full">
                <AboutItem icon={<User size={14} />} label="CEO" value={data.profile.ceo} />
                <AboutItem icon={<Users size={14} />} label="Employees" value={data.profile.employees ? data.profile.employees.toLocaleString() : "---"} />
                <AboutItem icon={<Building2 size={14} />} label="Headquarters" value={`${data.profile.city || "---"}, ${data.profile.country || "---"}`} />
              </div>
            </div>
            <div className="lg:w-3/4">
              <h4 className="text-sm font-black uppercase tracking-widest text-mango-accent mb-3">About {data.header.name}</h4>
              <p className="text-mango-secondary leading-relaxed text-base">{data.profile.summary || "No description available."}</p>
              {data.profile.website && (
                <div className="mt-6 pt-6 border-t border-mango-border">
                  <a href={data.profile.website} target="_blank" rel="noopener noreferrer" className="flex items-center gap-2 text-sm font-bold text-mango-primary hover:text-mango-accent transition-colors">
                    <Globe size={16} /> Official Website <ExternalLink size={14} />
                  </a>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

const SectionTitle = ({ title, className = "" }: { title: string; className?: string }) => (
  <h4 className={`text-[10px] font-black uppercase tracking-widest text-mango-accent mb-2 ${className}`}>{title}</h4>
);

const MetricRow = ({ label, value, highlight = false }: { label: string; value: string | number; highlight?: boolean }) => {
  const strValue = String(value ?? "---");

  const getValueColor = (): string => {
    if (highlight) {
      if (/\b(Strong\s+Buy|Buy|Outperform)\b/i.test(strValue)) return "text-green-600";
      if (/\b(Strong\s+Sell|Sell|Underperform)\b/i.test(strValue)) return "text-red-600";
      return "text-mango-primary";
    }

    const pctMatch = strValue.match(/^([+-]?)(\d+(?:\.\d+)?)%$/);
    if (pctMatch) {
      const isNegative = pctMatch[1] === "-";
      return isNegative ? "text-mango-error" : "text-mango-success";
    }

    return "text-mango-primary";
  };

  return (
    <div className="flex justify-between items-center py-1.5 group hover:bg-mango-bg/30 px-2 rounded-lg transition-colors">
      <span className="text-xs font-medium text-mango-secondary flex items-center gap-1">
        {label} <Info size={11} className="opacity-0 group-hover:opacity-100 transition-opacity text-mango-secondary" />
      </span>
      <span className={`text-xs font-bold ${getValueColor()}`}>{strValue}</span>
    </div>
  );
};

const AboutItem = ({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) => (
  <div className="flex items-center gap-3 w-full">
    <div className="w-7 h-7 rounded-lg bg-mango-bg flex items-center justify-center text-mango-secondary">{icon}</div>
    <div className="flex-1">
      <p className="text-[9px] font-black uppercase text-mango-secondary">{label}</p>
      <p className="text-xs font-bold text-mango-primary">{value}</p>
    </div>
  </div>
);
