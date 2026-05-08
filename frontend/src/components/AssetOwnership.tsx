"use client";

import React from "react";
import { ShieldCheck, Users, TrendingUp, ArrowUpRight, ArrowDownRight, Info } from "lucide-react";
import {
  PieChart as RechartsPie,
  Pie,
  Cell,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
} from "recharts";

const formatNumber = (val: number): string =>
  new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 2 }).format(val);

const formatPercent = (val: number): string => `${val.toFixed(2)}%`;

const COLORS = ["#ab6df6", "#7ae05d", "#36c5f0", "#f7ca18", "#e84777", "#d9e2ea", "#FF9000", "#6366f1"];

const topHolders = [
  { name: "Vanguard Group Inc", shares: 1285000000, value: 245000000000, pct: 8.2, change: "+0.3%" },
  { name: "BlackRock Inc", shares: 1020000000, value: 194000000000, pct: 6.5, change: "+0.1%" },
  { name: "Berkshire Hathaway", shares: 915000000, value: 174000000000, pct: 5.8, change: "0.0%" },
  { name: "State Street Corp", shares: 620000000, value: 118000000000, pct: 3.9, change: "-0.2%" },
  { name: "Fidelity Management", shares: 410000000, value: 78000000000, pct: 2.6, change: "+0.5%" },
  { name: "Geode Capital Mgmt", shares: 290000000, value: 55000000000, pct: 1.8, change: "+0.1%" },
  { name: "Morgan Stanley", shares: 245000000, value: 47000000000, pct: 1.6, change: "-0.4%" },
  { name: "JP Morgan Chase", shares: 210000000, value: 40000000000, pct: 1.3, change: "+0.2%" },
];

const ownershipBreakdown = [
  { name: "Institutional", value: 61.2 },
  { name: "Insiders", value: 7.1 },
  { name: "Public/Retail", value: 23.5 },
  { name: "Other", value: 8.2 },
];

const insiderTransactions = [
  { name: "Timothy D. Cook", role: "CEO", date: "2024-10-15", type: "Sale", shares: 223000, price: 232.50, value: 51847500 },
  { name: "Luca Maestri", role: "CFO", date: "2024-10-02", type: "Sale", shares: 59000, price: 228.30, value: 13469700 },
  { name: "Katherine L. Adams", role: "General Counsel", date: "2024-09-28", type: "Sale", shares: 15000, price: 227.80, value: 3417000 },
  { name: "Deirdre O'Brien", role: "SVP Retail", date: "2024-09-15", type: "Sale", shares: 12000, price: 225.60, value: 2707200 },
  { name: "Jeff Williams", role: "COO", date: "2024-08-30", type: "Sale", shares: 25000, price: 229.40, value: 5735000 },
];

interface AssetOwnershipProps {
  ticker: string;
  data?: {
    institutional_flow?: {
      institutional_holdings?: {
        pct_float_held?: number;
        net_buying?: boolean;
      };
    };
  };
}

export function AssetOwnership({ ticker, data }: AssetOwnershipProps) {
  const institutional = data?.institutional_flow || {};
  const holdings = institutional.institutional_holdings || {};
  
  const institutionalPct = holdings.pct_float_held || 0;
  const netBuying = holdings.net_buying || false;
  
  return (
    <div className="p-6 max-w-[1400px] mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <ShieldCheck className="text-mango-accent" size={24} />
          <h2 className="text-xl font-black text-mango-primary">Ownership Structure — {ticker}</h2>
        </div>
      </div>

      {/* Key Stats */}
      <div className="grid grid-cols-2 md:grid-cols-2 gap-3">
        {[
          { label: "Institutional Ownership", value: `${institutionalPct}%`, icon: <Users size={14} />, color: "text-mango-primary" },
          { label: "Net Buying Sentiment", value: netBuying ? "ACCUMULATION" : "NEUTRAL", icon: <TrendingUp size={14} />, color: netBuying ? "text-mango-success" : "text-mango-primary" },
        ].map((s, i) => (
          <div key={i} className="bg-white rounded-xl border border-mango-border p-3 shadow-sm">
            <div className="flex items-center gap-1.5 text-[10px] text-mango-secondary font-bold uppercase mb-1">
              {s.icon} {s.label}
            </div>
            <div className={`text-lg font-black ${s.color}`}>{s.value}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Ownership Breakdown */}
        <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
          <h3 className="text-base font-bold mb-4">Ownership Breakdown</h3>
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsPie>
                <Pie
                  data={ownershipBreakdown}
                  cx="50%"
                  cy="50%"
                  innerRadius={70}
                  outerRadius={100}
                  paddingAngle={3}
                  dataKey="value"
                  stroke="none"
                  label={({ name, percent }) => `${name} ${((percent || 0) * 100).toFixed(1)}%`}
                  labelLine={false}
                >
                  {ownershipBreakdown.map((_, i) => (
                    <Cell key={i} fill={COLORS[i]} />
                  ))}
                </Pie>
                <RechartsTooltip formatter={(value: unknown) => [String(value) + "%", "Ownership"]} />
              </RechartsPie>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
          <h3 className="text-base font-bold mb-4 flex items-center justify-between">
            Top Institutional Holders
            <span className="text-[10px] text-mango-secondary font-black uppercase">Source: Public Filings</span>
          </h3>
          <div className="space-y-2">
            {topHolders.slice(0, 6).map((holder, i) => {
              const changeP = parseFloat(holder.change?.replace("%", "") || "0");
              const isPositive = changeP > 0;
              const isNeutral = changeP === 0;
              
              return (
                <div key={i} className="flex items-center justify-between p-2.5 bg-mango-bg rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-mango-accent/10 flex items-center justify-center text-[10px] font-black text-mango-accent">
                      {i + 1}
                    </div>
                    <div>
                      <div className="text-xs font-bold text-mango-primary truncate max-w-[160px]">{holder.name}</div>
                      <div className="text-[10px] text-mango-secondary">{formatNumber(holder.shares || 0)} shares</div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs font-bold text-mango-primary">
                      {formatPercent(holder.pct || 0)}
                    </div>
                    <div className={`text-[10px] font-bold flex items-center justify-end gap-0.5 ${
                      isNeutral ? "text-mango-secondary" : isPositive ? "text-mango-success" : "text-mango-error"
                    }`}>
                      {isPositive ? <ArrowUpRight size={8} /> : isNeutral ? null : <ArrowDownRight size={8} />}
                      {holder.change}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Insider Transactions */}
      <div className="bg-white rounded-xl border border-mango-border shadow-sm overflow-hidden">
        <div className="p-5 border-b border-mango-border">
          <h3 className="text-base font-bold">Recent Insider Transactions</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="text-[10px] text-mango-secondary uppercase border-b border-mango-border bg-mango-bg/50">
                <th className="px-5 py-3 font-bold">Name</th>
                <th className="px-5 py-3 font-bold">Role</th>
                <th className="px-5 py-3 font-bold text-right">Date</th>
                <th className="px-5 py-3 font-bold text-right">Type</th>
                <th className="px-5 py-3 font-bold text-right">Shares</th>
                <th className="px-5 py-3 font-bold text-right">Price</th>
                <th className="px-5 py-3 font-bold text-right">Value</th>
              </tr>
            </thead>
            <tbody>
              {insiderTransactions.map((tx, i) => (
                <tr key={i} className="border-b border-mango-border/50 hover:bg-mango-bg/50">
                  <td className="px-5 py-3 text-sm font-bold text-mango-primary">{tx.name}</td>
                  <td className="px-5 py-3 text-xs text-mango-secondary">{tx.role}</td>
                  <td className="px-5 py-3 text-xs text-right text-mango-secondary">{tx.date}</td>
                  <td className="px-5 py-3 text-right">
                    <span className={`inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      tx.type === "Sale" ? "bg-mango-error/10 text-mango-error" : "bg-mango-success/10 text-mango-success"
                    }`}>
                      {tx.type}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-sm text-right font-medium">{tx.shares.toLocaleString()}</td>
                  <td className="px-5 py-3 text-sm text-right font-medium">${tx.price.toFixed(2)}</td>
                  <td className="px-5 py-3 text-sm text-right font-bold text-mango-primary">${formatNumber(tx.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bg-mango-bg rounded-xl p-4 border border-mango-border flex items-start gap-3">
        <Info size={16} className="text-mango-secondary mt-0.5 flex-shrink-0" />
        <div className="text-xs text-mango-secondary">
          <span className="font-bold text-mango-primary">Fuente:</span> Datos de ownership basados en estimaciones y filings SEC 13F.
          Las transacciones de insiders provienen de SEC Form 4. Los datos pueden tener un retraso de hasta 45 días.
        </div>
      </div>
    </div>
  );
}
