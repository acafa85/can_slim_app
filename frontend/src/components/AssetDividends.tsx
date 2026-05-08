"use client";

import React from "react";
import { Coins, TrendingUp, Calendar, DollarSign, Percent, ArrowUpRight, ArrowDownRight, Info } from "lucide-react";
import {
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  ComposedChart,
} from "recharts";

const formatCurrency = (val: number): string =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", minimumFractionDigits: 2 }).format(val);

const dividendHistory = [
  { year: "2024", amount: 1.00, dy: 0.44, payout: 15.8 },
  { year: "2023", amount: 0.96, dy: 0.52, payout: 14.7 },
  { year: "2022", amount: 0.92, dy: 0.64, payout: 14.3 },
  { year: "2021", amount: 0.87, dy: 0.64, payout: 15.2 },
  { year: "2020", amount: 0.82, dy: 1.01, payout: 22.3 },
  { year: "2019", amount: 0.77, dy: 0.73, payout: 16.8 },
  { year: "2018", amount: 0.73, dy: 1.16, payout: 20.5 },
];

const quarterlyDividends = [
  { period: "Q3 2024", amount: 0.25, exDate: "2024-08-12" },
  { period: "Q2 2024", amount: 0.25, exDate: "2024-05-10" },
  { period: "Q1 2024", amount: 0.25, exDate: "2024-02-09" },
  { period: "Q4 2023", amount: 0.24, exDate: "2023-11-10" },
  { period: "Q3 2023", amount: 0.24, exDate: "2023-08-11" },
  { period: "Q2 2023", amount: 0.24, exDate: "2023-05-12" },
];

const chartData = dividendHistory.slice().reverse();

export function AssetDividends({ ticker }: { ticker: string }) {
  const currentDividend = dividendHistory[0];
  const growth3Y = ((dividendHistory[0].amount / dividendHistory[3].amount - 1) * 100).toFixed(1);
  const growth5Y = ((dividendHistory[0].amount / dividendHistory[5].amount - 1) * 100).toFixed(1);

  return (
    <div className="p-6 max-w-[1400px] mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <Coins className="text-mango-accent" size={24} />
        <h2 className="text-xl font-black text-mango-primary">Dividends &mdash; {ticker}</h2>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
        {[
          { label: "Annual Dividend", value: formatCurrency(currentDividend.amount), change: "+4.2%", positive: true, icon: <DollarSign size={14} /> },
          { label: "Dividend Yield", value: `${currentDividend.dy}%`, change: "-0.08pp", positive: false, icon: <Percent size={14} /> },
          { label: "Payout Ratio", value: `${currentDividend.payout}%`, change: "+1.1pp", positive: false, icon: <Coins size={14} /> },
          { label: "3Y CAGR", value: `${growth3Y}%`, positive: true, icon: <TrendingUp size={14} /> },
          { label: "5Y CAGR", value: `${growth5Y}%`, positive: true, icon: <TrendingUp size={14} /> },
          { label: "Next Ex-Date", value: "Feb 2025", positive: true, icon: <Calendar size={14} /> },
        ].map((s, i) => (
          <div key={i} className="bg-white rounded-xl border border-mango-border p-3 shadow-sm">
            <div className="flex items-center gap-1.5 text-[10px] text-mango-secondary font-bold uppercase mb-1">
              {s.icon} {s.label}
            </div>
            <div className="text-lg font-black text-mango-primary">{s.value}</div>
            {s.change && (
              <div className={`text-[10px] font-bold flex items-center gap-0.5 ${s.positive ? "text-mango-success" : "text-mango-error"}`}>
                {s.positive ? <ArrowUpRight size={10} /> : <ArrowDownRight size={10} />}
                {s.change}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
          <h3 className="text-base font-bold mb-4">Dividend History</h3>
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="year" tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                <YAxis yAxisId="left" tick={{ fontSize: 10 }} tickFormatter={(v) => `$${v}`} tickLine={false} axisLine={false} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} tickLine={false} axisLine={false} />
                <RechartsTooltip />
                <Bar yAxisId="left" dataKey="amount" fill="#ab6df6" radius={[4, 4, 0, 0]} name="Dividend" />
                <Line yAxisId="right" type="monotone" dataKey="dy" stroke="#7ae05d" strokeWidth={2} dot={{ r: 3 }} name="Yield" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
          <h3 className="text-base font-bold mb-4">Payout Ratio Trend</h3>
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="year" tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} tickLine={false} axisLine={false} />
                <RechartsTooltip formatter={(value: unknown) => [String(value) + "%", "Payout Ratio"]} />
                <Line type="monotone" dataKey="payout" stroke="#f7ca18" strokeWidth={2} dot={{ r: 4, fill: "#f7ca18" }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-mango-border shadow-sm overflow-hidden">
        <div className="p-5 border-b border-mango-border">
          <h3 className="text-base font-bold">Quarterly Dividend Payments</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="text-[10px] text-mango-secondary uppercase border-b border-mango-border bg-mango-bg/50">
                <th className="px-5 py-3 font-bold">Period</th>
                <th className="px-5 py-3 font-bold text-right">Amount</th>
                <th className="px-5 py-3 font-bold text-right">Ex-Date</th>
                <th className="px-5 py-3 font-bold text-right">YoY Change</th>
              </tr>
            </thead>
            <tbody>
              {quarterlyDividends.map((q, i) => {
                const prevQ = quarterlyDividends[i + 3];
                const yoy = prevQ ? (((q.amount - prevQ.amount) / prevQ.amount) * 100).toFixed(1) : null;
                const isPositive = yoy !== null && parseFloat(yoy) >= 0;
                return (
                  <tr key={i} className="border-b border-mango-border/50 hover:bg-mango-bg/50">
                    <td className="px-5 py-3 text-sm font-bold text-mango-primary">{q.period}</td>
                    <td className="px-5 py-3 text-sm text-right font-bold">{formatCurrency(q.amount)}</td>
                    <td className="px-5 py-3 text-xs text-right text-mango-secondary">{q.exDate}</td>
                    <td className={`px-5 py-3 text-sm text-right font-bold ${yoy === null ? "text-mango-secondary" : isPositive ? "text-mango-success" : "text-mango-error"}`}>
                      {yoy === null ? "\u2014" : isPositive ? `+${yoy}%` : `${yoy}%`}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bg-mango-bg rounded-xl p-4 border border-mango-border flex items-start gap-3">
        <Info size={16} className="text-mango-secondary mt-0.5 flex-shrink-0" />
        <div className="text-xs text-mango-secondary">
          <span className="font-bold text-mango-primary">Nota:</span> Los dividendos se pagan trimestralmente. El yield se calcula sobre el precio al cierre del ex-dividend date.
        </div>
      </div>
    </div>
  );
}
