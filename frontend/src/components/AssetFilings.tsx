"use client";

import React, { useState } from "react";
import { FileText, ExternalLink, Download, Search, Info, Filter } from "lucide-react";
import { useToast } from "@/context/ToastContext";
import { useLanguage } from "@/context/LanguageContext";

interface Filing {
  type: string;
  title: string;
  date: string;
  url: string;
  size: string;
}

const mockFilings: Filing[] = [
  { type: "10-K", title: "Annual Report 2024", date: "2024-10-30", url: "#", size: "2.4 MB" },
  { type: "10-Q", title: "Quarterly Report Q3 2024", date: "2024-08-01", url: "#", size: "1.8 MB" },
  { type: "10-Q", title: "Quarterly Report Q2 2024", date: "2024-05-02", url: "#", size: "1.6 MB" },
  { type: "10-Q", title: "Quarterly Report Q1 2024", date: "2024-02-01", url: "#", size: "1.5 MB" },
  { type: "8-K", title: "Material Event - Board Changes", date: "2024-09-15", url: "#", size: "0.3 MB" },
  { type: "8-K", title: "Material Event - Acquisition", date: "2024-07-20", url: "#", size: "0.5 MB" },
  { type: "DEF 14A", title: "Proxy Statement 2024", date: "2024-01-15", url: "#", size: "3.1 MB" },
  { type: "10-K", title: "Annual Report 2023", date: "2023-10-28", url: "#", size: "2.2 MB" },
  { type: "10-Q", title: "Quarterly Report Q3 2023", date: "2023-08-03", url: "#", size: "1.7 MB" },
  { type: "8-K", title: "Material Event - Earnings Release", date: "2023-11-02", url: "#", size: "0.4 MB" },
];

const typeColors: Record<string, string> = {
  "10-K": "bg-blue-100 text-blue-700",
  "10-Q": "bg-green-100 text-green-700",
  "8-K": "bg-yellow-100 text-yellow-700",
  "DEF 14A": "bg-purple-100 text-purple-700",
  "4": "bg-pink-100 text-pink-700",
  "S-1": "bg-orange-100 text-orange-700",
};

export function AssetFilings({ ticker }: { ticker: string }) {
  const { showToast } = useToast();
  const { t } = useLanguage();
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");

  const filingTypes = ["all", ...new Set(mockFilings.map((f) => f.type))];

  const filtered = mockFilings.filter((f) => {
    if (typeFilter !== "all" && f.type !== typeFilter) return false;
    if (search && !f.title.toLowerCase().includes(search.toLowerCase()) && !f.type.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="p-6 max-w-[1400px] mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <FileText className="text-mango-accent" size={24} />
        <h2 className="text-xl font-black text-mango-primary">SEC Filings &mdash; {ticker}</h2>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: "10-K (Annual)", count: mockFilings.filter((f) => f.type === "10-K").length },
          { label: "10-Q (Quarterly)", count: mockFilings.filter((f) => f.type === "10-Q").length },
          { label: "8-K (Material)", count: mockFilings.filter((f) => f.type === "8-K").length },
          { label: "Total Filings", count: mockFilings.length },
        ].map((s, i) => (
          <div key={i} className="bg-white rounded-xl border border-mango-border p-3 shadow-sm">
            <div className="text-[10px] text-mango-secondary font-bold uppercase mb-1">{s.label}</div>
            <div className="text-lg font-black text-mango-primary">{s.count}</div>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-mango-border shadow-sm p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-mango-secondary/50" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search filings..."
            className="w-full bg-mango-bg border border-mango-border rounded-lg py-2 pl-9 pr-4 text-sm focus:ring-2 focus:ring-mango-accent outline-none placeholder:text-mango-secondary/50"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter size={14} className="text-mango-secondary" />
          <div className="flex gap-1 bg-mango-bg rounded-lg p-0.5">
            {filingTypes.map((t) => (
              <button
                key={t}
                onClick={() => setTypeFilter(t)}
                className={`px-3 py-1.5 rounded-md text-xs font-bold transition-all ${
                  typeFilter === t ? "bg-white shadow-sm text-mango-primary" : "text-mango-secondary hover:text-mango-primary"
                }`}
              >
                {t === "all" ? "All" : t}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Filings Table */}
      <div className="bg-white rounded-xl border border-mango-border shadow-sm overflow-hidden">
        <div className="p-5 border-b border-mango-border flex justify-between items-center">
          <h3 className="text-base font-bold">Recent SEC Filings</h3>
          <span className="text-xs text-mango-secondary font-medium">{filtered.length} filings</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="text-[10px] text-mango-secondary uppercase border-b border-mango-border bg-mango-bg/50">
                <th className="px-5 py-3 font-bold">Type</th>
                <th className="px-5 py-3 font-bold">Title</th>
                <th className="px-5 py-3 font-bold text-right">Date</th>
                <th className="px-5 py-3 font-bold text-right">Size</th>
                <th className="px-5 py-3 font-bold text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((filing, i) => (
                <tr key={i} className="border-b border-mango-border/50 hover:bg-mango-bg/50">
                  <td className="px-5 py-3">
                    <span className={`inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold ${typeColors[filing.type] || "bg-mango-bg text-mango-secondary"}`}>
                      {filing.type}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-sm font-bold text-mango-primary">{filing.title}</td>
                  <td className="px-5 py-3 text-xs text-right text-mango-secondary">{filing.date}</td>
                  <td className="px-5 py-3 text-xs text-right text-mango-secondary">{filing.size}</td>
                  <td className="px-5 py-3 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button onClick={() => filing.url !== "#" ? window.open(filing.url, "_blank") : showToast("info", t('toast_feature_dev'))} className="p-1.5 text-mango-secondary hover:text-mango-accent transition-all" title="View">
                        <ExternalLink size={14} />
                      </button>
                      <button onClick={() => showToast("info", t('toast_feature_dev'))} className="p-1.5 text-mango-secondary hover:text-mango-accent transition-all" title="Download">
                        <Download size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {filtered.length === 0 && (
          <div className="p-10 text-center text-mango-secondary font-semibold">No filings match your search.</div>
        )}
      </div>

      <div className="bg-mango-bg rounded-xl p-4 border border-mango-border flex items-start gap-3">
        <Info size={16} className="text-mango-secondary mt-0.5 flex-shrink-0" />
        <div className="text-xs text-mango-secondary">
          <span className="font-bold text-mango-primary">Fuente:</span> SEC EDGAR. Los filings se publican autom&aacute;ticamente cuando la empresa los presenta ante la comisi&oacute;n de valores.
        </div>
      </div>
    </div>
  );
}
