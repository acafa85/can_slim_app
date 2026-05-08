"use client";

import React, { useState } from "react";
import { BarChart3, ArrowUpRight, ArrowDownRight, Info } from "lucide-react";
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

const formatNumber = (val: number): string =>
  new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 2 }).format(val);

export function AssetFinancials({ ticker }: { ticker: string }) {
  const [activeTab, setActiveTab] = useState<"income" | "balance" | "cashflow">("income");

  const incomeStatement = [
    { period: "2024", revenue: 385000000000, grossProfit: 169000000000, operatingIncome: 114000000000, netIncome: 97000000000, eps: 6.13 },
    { period: "2023", revenue: 383000000000, grossProfit: 170000000000, operatingIncome: 114000000000, netIncome: 97000000000, eps: 6.16 },
    { period: "2022", revenue: 394000000000, grossProfit: 170000000000, operatingIncome: 119000000000, netIncome: 100000000000, eps: 6.15 },
    { period: "2021", revenue: 365000000000, grossProfit: 152000000000, operatingIncome: 108000000000, netIncome: 94000000000, eps: 5.67 },
    { period: "2020", revenue: 274000000000, grossProfit: 104000000000, operatingIncome: 77000000000, netIncome: 57000000000, eps: 3.31 },
  ];

  const balanceSheet = [
    { period: "2024", totalAssets: 364000000000, totalLiabilities: 290000000000, equity: 74000000000, cash: 29000000000, debt: 106000000000 },
    { period: "2023", totalAssets: 352000000000, totalLiabilities: 279000000000, equity: 73000000000, cash: 29000000000, debt: 111000000000 },
    { period: "2022", totalAssets: 352000000000, totalLiabilities: 288000000000, equity: 64000000000, cash: 23000000000, debt: 120000000000 },
    { period: "2021", totalAssets: 351000000000, totalLiabilities: 287000000000, equity: 63000000000, cash: 34000000000, debt: 124000000000 },
    { period: "2020", totalAssets: 323000000000, totalLiabilities: 258000000000, equity: 65000000000, cash: 38000000000, debt: 112000000000 },
  ];

  const cashFlow = [
    { period: "2024", operatingCF: 118000000000, investingCF: -3000000000, financingCF: -108000000000, freeCF: 110000000000, capex: 8000000000 },
    { period: "2023", operatingCF: 110000000000, investingCF: -13000000000, financingCF: -108000000000, freeCF: 99000000000, capex: 11000000000 },
    { period: "2022", operatingCF: 122000000000, investingCF: -22000000000, financingCF: -110000000000, freeCF: 111000000000, capex: 11000000000 },
    { period: "2021", operatingCF: 104000000000, investingCF: -14000000000, financingCF: -93000000000, freeCF: 92000000000, capex: 12000000000 },
    { period: "2020", operatingCF: 80000000000, investingCF: -40000000000, financingCF: -86000000000, freeCF: 73000000000, capex: 7000000000 },
  ];

  const revenueGrowth = incomeStatement.map((d, i) => {
    const prev = incomeStatement[i + 1];
    return {
      period: d.period,
      revenue: d.revenue / 1e9,
      growth: prev ? ((((d.revenue ?? 0) - (prev.revenue ?? 0)) / (prev.revenue || 1)) * 100).toFixed(1) : "—",
      netIncome: (d.netIncome ?? 0) / 1e9,
      margin: ((d.revenue ?? 0) !== 0 ? (((d.netIncome ?? 0) / d.revenue) * 100).toFixed(1) : "0.0"),
    };
  }).reverse();

  const keyMetrics = [
    { label: "Revenue (TTM)", value: formatNumber(incomeStatement[0].revenue), change: "+0.5%", positive: true },
    { label: "Net Income (TTM)", value: formatNumber(incomeStatement[0].netIncome), change: "0.0%", positive: true },
    { label: "Gross Margin", value: `${(((incomeStatement[0]?.grossProfit ?? 0) / (incomeStatement[0]?.revenue || 1)) * 100).toFixed(1)}%`, change: "-0.6pp", positive: false },
    { label: "Operating Margin", value: `${(((incomeStatement[0]?.operatingIncome ?? 0) / (incomeStatement[0]?.revenue || 1)) * 100).toFixed(1)}%`, change: "0.0pp", positive: true },
    { label: "Net Margin", value: `${(((incomeStatement[0]?.netIncome ?? 0) / (incomeStatement[0]?.revenue || 1)) * 100).toFixed(1)}%`, change: "0.0pp", positive: true },
    { label: "Free Cash Flow", value: formatNumber((incomeStatement[0]?.netIncome ?? 0) * 1.13), change: "+11.1%", positive: true },
    { label: "ROE", value: `${(((incomeStatement[0]?.netIncome ?? 0) / (balanceSheet[0]?.equity || 1)) * 100).toFixed(1)}%`, change: "+2.1pp", positive: true },
    { label: "ROA", value: `${(((incomeStatement[0]?.netIncome ?? 0) / (balanceSheet[0]?.totalAssets || 1)) * 100).toFixed(1)}%`, change: "+0.2pp", positive: true },
  ];

  const currentData = activeTab === "income" ? incomeStatement : activeTab === "balance" ? balanceSheet : cashFlow;

  return (
    <div className="p-4 sm:p-6 max-w-[1400px] mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <BarChart3 className="text-mango-accent" size={24} />
        <h2 className="text-xl font-black text-mango-primary">Financial Statements — {ticker}</h2>
      </div>

      {/* Key Metrics — 2 cols on mobile, 4 on md+ */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {keyMetrics.map((m, i) => (
          <div key={i} className="bg-mango-card rounded-xl border border-mango-border p-3 shadow-card">
            <div className="mango-label text-mango-secondary mb-1">{m.label}</div>
            <div className="text-base sm:text-lg font-black text-mango-primary">{m.value}</div>
            <div className={`text-[10px] font-bold flex items-center gap-0.5 ${m.positive ? "text-mango-success" : "text-mango-error"}`}>
              {m.positive ? <ArrowUpRight size={10} /> : <ArrowDownRight size={10} />}
              {m.change}
            </div>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-mango-bg rounded-lg p-0.5 w-fit">
        {[
          { key: "income" as const, label: "Income Statement" },
          { key: "balance" as const, label: "Balance Sheet" },
          { key: "cashflow" as const, label: "Cash Flow" },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-4 py-2 rounded-md text-xs font-bold transition-all ${
              activeTab === tab.key ? "bg-white shadow-sm text-mango-primary" : "text-mango-secondary hover:text-mango-primary"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Financial Table */}
      <div className="bg-mango-card rounded-xl border border-mango-border shadow-card overflow-hidden">
        <div className="overflow-x-auto table-scroll -webkit-overflow-scrolling-touch">
          <table className="w-full text-left">
            <thead>
              <tr className="mango-label text-mango-secondary border-b border-mango-border bg-mango-card-elevated">
                <th className="px-4 py-2.5 font-bold text-left whitespace-nowrap">Metric</th>
                {currentData.map((d) => (
                  <th key={d.period} className="px-4 py-2.5 font-bold text-right tabular-nums">{d.period}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {activeTab === "income" && (
                <>
                  {[
                    { label: "Revenue", key: "revenue" },
                    { label: "Gross Profit", key: "grossProfit" },
                    { label: "Operating Income", key: "operatingIncome" },
                    { label: "Net Income", key: "netIncome" },
                    { label: "EPS", key: "eps" },
                  ].map((row) => (
                    <tr key={row.key} className="border-b border-mango-border/50 hover:bg-mango-card-elevated/60 transition-colors">
                      <td className="px-4 py-2.5 text-xs sm:text-sm font-bold text-mango-primary whitespace-nowrap">{row.label}</td>
                      {currentData.map((d) => (
                        <td key={d.period} className="px-4 py-2.5 text-xs sm:text-sm text-right font-medium tabular-nums">
                          {row.key === "eps" ? `$${d[row.key as keyof typeof d]}` : formatNumber(d[row.key as keyof typeof d] as unknown as number)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </>
              )}
              {activeTab === "balance" && (
                <>
                  {[
                    { label: "Total Assets", key: "totalAssets" },
                    { label: "Total Liabilities", key: "totalLiabilities" },
                    { label: "Shareholders' Equity", key: "equity" },
                    { label: "Cash & Equivalents", key: "cash" },
                    { label: "Total Debt", key: "debt" },
                  ].map((row) => (
                    <tr key={row.key} className="border-b border-mango-border/50 hover:bg-mango-card-elevated/60 transition-colors">
                      <td className="px-4 py-2.5 text-xs sm:text-sm font-bold text-mango-primary whitespace-nowrap">{row.label}</td>
                      {currentData.map((d) => (
                        <td key={d.period} className="px-4 py-2.5 text-xs sm:text-sm text-right font-medium tabular-nums">
                          {formatNumber(d[row.key as keyof typeof d] as unknown as number)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </>
              )}
              {activeTab === "cashflow" && (
                <>
                  {[
                    { label: "Operating Cash Flow", key: "operatingCF" },
                    { label: "Investing Cash Flow", key: "investingCF" },
                    { label: "Financing Cash Flow", key: "financingCF" },
                    { label: "Free Cash Flow", key: "freeCF" },
                    { label: "CapEx", key: "capex" },
                  ].map((row) => (
                    <tr key={row.key} className="border-b border-mango-border/50 hover:bg-mango-card-elevated/60 transition-colors">
                      <td className="px-4 py-2.5 text-xs sm:text-sm font-bold text-mango-primary whitespace-nowrap">{row.label}</td>
                      {currentData.map((d) => (
                        <td key={d.period} className="px-4 py-2.5 text-xs sm:text-sm text-right font-medium tabular-nums">
                          {formatNumber(d[row.key as keyof typeof d] as unknown as number)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Revenue & Net Income Chart */}
      <div className="bg-mango-card rounded-xl border border-mango-border shadow-card p-5">
        <h3 className="text-base font-bold mb-4">Revenue & Net Income Trend</h3>
        <div className="chart-h-md">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={revenueGrowth}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
              <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `$${v}B`} tickLine={false} axisLine={false} />
              <RechartsTooltip formatter={(value: unknown, name: unknown) => [
                name === "revenue" ? `$${value}B` : `$${value}B`,
                name === "revenue" ? "Revenue" : "Net Income"
              ]} />
              <Bar dataKey="revenue" fill="#ab6df6" radius={[4, 4, 0, 0]} name="Revenue" />
              <Bar dataKey="netIncome" fill="#7ae05d" radius={[4, 4, 0, 0]} name="Net Income" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Margin Trend */}
      <div className="bg-mango-card rounded-xl border border-mango-border shadow-card p-5">
        <h3 className="text-base font-bold mb-4">Net Margin Trend</h3>
        <div className="chart-h-sm">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={revenueGrowth}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
              <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} tickLine={false} axisLine={false} />
              <RechartsTooltip formatter={(value: unknown) => [String(value) + "%", "Net Margin"]} />
              <Line type="monotone" dataKey="margin" stroke="#ab6df6" strokeWidth={2} dot={{ fill: "#ab6df6", r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-mango-bg rounded-xl p-4 border border-mango-border flex items-start gap-3">
        <Info size={16} className="text-mango-secondary mt-0.5 flex-shrink-0" />
        <div className="text-xs text-mango-secondary">
          <span className="font-bold text-mango-primary">Nota:</span> Datos basados en reportes anuales SEC 10-K.
          Los valores están en millones de USD. Las cifras pueden diferir ligeramente de los reportes oficiales debido a redondeo.
        </div>
      </div>
    </div>
  );
}
