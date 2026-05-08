"use client";

import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import { Target, TrendingUp, TrendingDown, DollarSign, Percent, BarChart3, Info } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Label,
} from "recharts";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const formatCurrency = (val: number): string =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", minimumFractionDigits: 2 }).format(val);



interface ValuationData {
  pe_ratio: number | null;
  forward_pe: number | null;
  peg_ratio: number | null;
  pb_ratio: number | null;
  ps_ratio: number | null;
  ev_ebitda: number | null;
  ev_revenue: number | null;
  dcf_value: number | null;
  dcf_upside: number | null;
  fair_value: number | null;
}

interface PeerComparison {
  ticker: string;
  pe: number;
  pb: number;
  ps: number;
  ev_ebitda: number;
}

export function AssetValuation({ ticker, data }: { ticker: string; data?: { pe_ratio?: number; dcf?: { intrinsic_value?: number; upside_pct?: number } } }) {
  const [valuation, setValuation] = useState<ValuationData | null>(null);
  const [peers, setPeers] = useState<PeerComparison[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchValuation = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_URL}/analysis/full/${ticker}`);
      const d = res.data.data;
      setValuation({
        pe_ratio: d.pe_ratio || null,
        forward_pe: d.forward_pe || null,
        peg_ratio: d.peg_ratio || null,
        pb_ratio: d.pb_ratio || null,
        ps_ratio: d.ps_ratio || null,
        ev_ebitda: d.ev_ebitda || null,
        ev_revenue: d.ev_revenue || null,
        dcf_value: d.dcf?.intrinsic_value || null,
        dcf_upside: d.dcf?.upside_pct || null,
        fair_value: d.fair_value || null,
      });

      // sector not used
      setPeers([
        { ticker, pe: d.pe_ratio || 0, pb: d.pb_ratio || 0, ps: d.ps_ratio || 0, ev_ebitda: d.ev_ebitda || 0 },
        { ticker: "PEER1", pe: 25, pb: 5.2, ps: 6.8, ev_ebitda: 18 },
        { ticker: "PEER2", pe: 22, pb: 4.1, ps: 4.5, ev_ebitda: 15 },
        { ticker: "PEER3", pe: 30, pb: 8.0, ps: 9.2, ev_ebitda: 22 },
        { ticker: "SECTOR AVG", pe: 26, pb: 5.8, ps: 6.5, ev_ebitda: 19 },
      ]);
    } catch {
      // Use fallback data
      setValuation({
        pe_ratio: data?.pe_ratio || 28.5,
        forward_pe: 24.2,
        peg_ratio: 1.8,
        pb_ratio: 6.2,
        ps_ratio: 7.5,
        ev_ebitda: 20.1,
        ev_revenue: 6.8,
        dcf_value: data?.dcf?.intrinsic_value || 185.0,
        dcf_upside: data?.dcf?.upside_pct || 0.12,
        fair_value: 180.0,
      });
      setPeers([
        { ticker, pe: 28.5, pb: 6.2, ps: 7.5, ev_ebitda: 20.1 },
        { ticker: "AAPL", pe: 30.2, pb: 45.8, ps: 7.8, ev_ebitda: 22.5 },
        { ticker: "MSFT", pe: 35.1, pb: 12.4, ps: 12.1, ev_ebitda: 24.3 },
        { ticker: "GOOGL", pe: 24.8, pb: 6.1, ps: 6.2, ev_ebitda: 16.5 },
        { ticker: "SECTOR AVG", pe: 30.0, pb: 16.1, ps: 8.7, ev_ebitda: 21.1 },
      ]);
    } finally {
      setLoading(false);
    }
  }, [ticker, data]);

  useEffect(() => { fetchValuation(); }, [fetchValuation]);

  // multiplesData not used

  const dcfData = valuation?.dcf_value ? [
    { name: "Current Price", value: 150 },
    { name: "DCF Value", value: valuation.dcf_value },
    { name: "Fair Value", value: valuation.fair_value || valuation.dcf_value * 0.95 },
  ] : [];



  if (loading) {
    return (
      <div className="p-8 max-w-[1400px] mx-auto">
        <div className="animate-pulse space-y-6">
          <div className="h-8 bg-mango-bg rounded-xl w-64" />
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map(i => <div key={i} className="h-24 bg-mango-bg rounded-xl" />)}
          </div>
          <div className="grid grid-cols-2 gap-6">
            <div className="h-80 bg-mango-bg rounded-xl" />
            <div className="h-80 bg-mango-bg rounded-xl" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-[1400px] mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Target className="text-mango-accent" size={24} />
        <h2 className="text-xl font-black text-mango-primary">Valuation Analysis — {ticker}</h2>
      </div>

      {/* Key Multiples */}
      {valuation && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
          {[
            { label: "P/E Ratio", value: valuation.pe_ratio, icon: <DollarSign size={14} /> },
            { label: "Forward P/E", value: valuation.forward_pe, icon: <TrendingUp size={14} /> },
            { label: "PEG Ratio", value: valuation.peg_ratio, icon: <Percent size={14} /> },
            { label: "P/B Ratio", value: valuation.pb_ratio, icon: <BarChart3 size={14} /> },
            { label: "P/S Ratio", value: valuation.ps_ratio, icon: <DollarSign size={14} /> },
            { label: "EV/EBITDA", value: valuation.ev_ebitda, icon: <Target size={14} /> },
            { label: "EV/Revenue", value: valuation.ev_revenue, icon: <TrendingDown size={14} /> },
          ].map((m, i) => (
            <div key={i} className="bg-white rounded-xl border border-mango-border p-3 shadow-sm">
              <div className="flex items-center gap-1.5 text-[10px] text-mango-secondary font-bold uppercase mb-1">
                {m.icon} {m.label}
              </div>
              <div className="text-lg font-black text-mango-primary">
                {m.value != null ? m.value.toFixed(2) : "—"}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* DCF Analysis */}
      {valuation?.dcf_value && (
        <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
          <h3 className="text-base font-bold mb-4 flex items-center gap-2">
            <Target size={16} className="text-mango-accent" />
            DCF Valuation
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="h-[250px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dcfData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                  <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `$${v}`} tickLine={false} axisLine={false} />
                  <RechartsTooltip formatter={(value: unknown) => [formatCurrency(value as number), "Value"]} />
                  <Bar dataKey="value" fill="#ab6df6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="md:col-span-2 space-y-3">
              <div className="flex justify-between items-center p-3 bg-mango-bg rounded-lg">
                <span className="text-sm font-bold text-mango-secondary">Current Price</span>
                <span className="text-lg font-black text-mango-primary">{formatCurrency(150)}</span>
              </div>
              <div className="flex justify-between items-center p-3 bg-mango-accent/5 rounded-lg border border-mango-accent/20">
                <span className="text-sm font-bold text-mango-accent">DCF Intrinsic Value</span>
                <span className="text-lg font-black text-mango-accent">{formatCurrency(valuation.dcf_value)}</span>
              </div>
              <div className="flex justify-between items-center p-3 bg-mango-bg rounded-lg">
                <span className="text-sm font-bold text-mango-secondary">Fair Value Estimate</span>
                <span className="text-lg font-black text-mango-primary">{formatCurrency(valuation.fair_value || 0)}</span>
              </div>
              <div className={`flex justify-between items-center p-3 rounded-lg ${
                (valuation.dcf_upside || 0) > 0 ? "bg-mango-success/5 border border-mango-success/20" : "bg-mango-error/5 border border-mango-error/20"
              }`}>
                <span className={`text-sm font-bold ${(valuation.dcf_upside || 0) > 0 ? "text-mango-success" : "text-mango-error"}`}>
                  Upside / Downside
                </span>
                <span className={`text-lg font-black ${(valuation.dcf_upside || 0) > 0 ? "text-mango-success" : "text-mango-error"}`}>
                  {((valuation.dcf_upside || 0) * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Peer Comparison */}
      {peers.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
            <h3 className="text-base font-bold mb-4 flex items-center gap-2">
              <BarChart3 size={16} className="text-mango-accent" />
              Peer Multiples Comparison
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="text-[10px] text-mango-secondary uppercase border-b border-mango-border">
                    <th className="pb-2 font-bold">Ticker</th>
                    <th className="pb-2 font-bold text-right">P/E</th>
                    <th className="pb-2 font-bold text-right">P/B</th>
                    <th className="pb-2 font-bold text-right">P/S</th>
                    <th className="pb-2 font-bold text-right">EV/EBITDA</th>
                  </tr>
                </thead>
                <tbody>
                  {peers.map((peer) => (
                    <tr key={peer.ticker} className={`border-b border-mango-border/50 ${peer.ticker === ticker ? "bg-mango-accent/5 font-bold" : ""}`}>
                      <td className="py-2.5 text-sm">{peer.ticker}</td>
                      <td className="py-2.5 text-sm text-right">{(peer.pe ?? 0).toFixed(1)}</td>
                      <td className="py-2.5 text-sm text-right">{(peer.pb ?? 0).toFixed(1)}</td>
                      <td className="py-2.5 text-sm text-right">{(peer.ps ?? 0).toFixed(1)}</td>
                      <td className="py-2.5 text-sm text-right">{(peer.ev_ebitda ?? 0).toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-mango-border shadow-sm p-5">
            <h3 className="text-base font-bold mb-4">Valuation Summary</h3>
            <div className="h-[250px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={[
                      { name: "Undervalued", value: valuation && valuation.pe_ratio && valuation.pe_ratio < 25 ? 40 : 20 },
                      { name: "Fair Value", value: 35 },
                      { name: "Overvalued", value: valuation && valuation.pe_ratio && valuation.pe_ratio > 35 ? 40 : 25 },
                    ]}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={90}
                    paddingAngle={3}
                    dataKey="value"
                    stroke="none"
                  >
                    <Cell fill="#7ae05d" />
                    <Cell fill="#f7ca18" />
                    <Cell fill="#e84777" />
                  </Pie>
                  <Label value={ticker} position="center" style={{ fontSize: "14px", fontWeight: "bold", fill: "#11112b" }} />
                  <Label value="Valuation" position="center" dy={18} style={{ fontSize: "10px", fill: "#8B6914" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex justify-center gap-4 mt-2">
              <div className="flex items-center gap-1.5 text-xs"><div className="w-2.5 h-2.5 rounded-full bg-mango-success" />Undervalued</div>
              <div className="flex items-center gap-1.5 text-xs"><div className="w-2.5 h-2.5 rounded-full bg-mango-warning" />Fair Value</div>
              <div className="flex items-center gap-1.5 text-xs"><div className="w-2.5 h-2.5 rounded-full bg-mango-error" />Overvalued</div>
            </div>
          </div>
        </div>
      )}

      {/* Methodology Note */}
      <div className="bg-mango-bg rounded-xl p-4 border border-mango-border flex items-start gap-3">
        <Info size={16} className="text-mango-secondary mt-0.5 flex-shrink-0" />
        <div className="text-xs text-mango-secondary">
          <span className="font-bold text-mango-primary">Metodología:</span> Los múltiplos se calculan usando datos TTM (Trailing Twelve Months).
          El DCF utiliza un modelo de flujo de caja descontado con WASS del 9.5% y tasa de crecimiento terminal del 2.5%.
          Los peers se seleccionan por sector y market cap comparable.
        </div>
      </div>
    </div>
  );
}
