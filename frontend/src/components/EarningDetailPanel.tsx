"use client";

import React, { useEffect, useState } from "react";
import { StockLogo } from "./StockLogo";
import { useLanguage } from "@/context/LanguageContext";
import { apiClient } from "@/lib/apiClient";
import type { EarningsEntry, EarningsDetail } from "@/types/earnings";

interface EarningDetailPanelProps {
  entry: EarningsEntry | null;
  onClose: () => void;
}

/** Format large numbers into human-readable form: 1.5T, 250B, 15M */
function formatCompact(value: number): string {
  if (value >= 1e12) return `$${(value / 1e12).toFixed(2)}T`;
  if (value >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
  if (value >= 1e6) return `$${(value / 1e6).toFixed(1)}M`;
  if (value >= 1e3) return `$${(value / 1e3).toFixed(1)}K`;
  return `$${value.toFixed(2)}`;
}

/** Format percentage values */
function formatPct(value: number): string {
  return `${(value * 100).toFixed(2)}%`;
}

export function EarningDetailPanel({ entry, onClose }: EarningDetailPanelProps) {
  const { t } = useLanguage();
  const [detail, setDetail] = useState<EarningsDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!entry) {
      setDetail(null);
      setError(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    apiClient
      .get<EarningsDetail>(`/calendar/earnings/${entry.symbol}`)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch(() => {
        if (!cancelled) setError(t("cal_detail_error" as never));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [entry, t]);

  const isOpen = entry !== null;

  return (
    <>
      {/* Backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-slate-900/40 z-40 backdrop-blur-sm transition-opacity"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Slide-in panel */}
      <div
        className={`fixed top-0 right-0 h-full w-full max-w-md bg-[#F4F7FB] border-l border-gray-200 shadow-2xl z-50 transform transition-transform duration-300 ease-in-out ${
          isOpen ? "translate-x-0" : "translate-x-full"
        } overflow-y-auto`}
        role="dialog"
        aria-modal="true"
        aria-label={t("cal_detail_title" as never)}
      >
        {entry && (
          <div className="flex flex-col h-full">
            {/* Header */}
            <div className="flex items-center gap-4 p-6 bg-[#0f111a] sticky top-0 z-10 shadow-md">
              <div className="w-12 h-12 rounded-full overflow-hidden bg-white shrink-0">
                <StockLogo symbol={entry.symbol} size="medium" className="!rounded-none !border-0 w-full h-full" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-lg font-bold text-white truncate">
                  {entry.symbol}
                </div>
                <div className="text-xs text-slate-300 truncate font-medium">
                  {entry.name}
                </div>
                <div className="text-[10px] text-slate-400 uppercase tracking-wider mt-1">
                  {entry.sector} &bull; {entry.industry}
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-white/10 transition-colors"
                aria-label={t("close" as never)}
              >
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                  <path d="M5 5l10 10M15 5L5 15" />
                </svg>
              </button>
            </div>

            {/* Content Container */}
            <div className="flex-1 p-6 space-y-6">
              
              {/* Estimated Date Card */}
              <div className="bg-white rounded-xl p-4 border border-gray-200 shadow-sm flex flex-col gap-2">
                 <div className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                   {t("cal_detail_estimated_date" as never)}
                 </div>
                 <div className="flex items-center justify-between">
                    <span className="text-base font-bold text-slate-900">
                      {entry.estimated_date}
                    </span>
                    <span
                      className={`text-xs font-bold uppercase tracking-wider px-3 py-1 rounded-full ${
                        entry.hour === "BMO"
                          ? "bg-amber-100 text-amber-700"
                          : entry.hour === "AMC"
                          ? "bg-blue-100 text-blue-700"
                          : "bg-gray-100 text-gray-600"
                      }`}
                    >
                      {entry.hour === "BMO" ? "Before Market Open" : entry.hour === "AMC" ? "After Market Close" : entry.hour}
                    </span>
                 </div>
              </div>

              {loading && (
                <div className="flex items-center justify-center py-12">
                  <div className="animate-spin rounded-full h-8 w-8 border-2 border-blue-500 border-t-transparent" />
                </div>
              )}

              {error && (
                <div className="text-center py-8 text-sm font-semibold text-red-500 bg-red-50 rounded-xl border border-red-100">
                  {error}
                </div>
              )}

              {!loading && !error && detail && (
                <>
                  {/* Company Metrics */}
                  <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
                    <div className="px-5 py-3 border-b border-gray-100 bg-slate-50">
                       <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wide">
                         {t("cal_detail_company_metrics" as never)}
                       </h3>
                    </div>
                    <div className="grid grid-cols-2 p-1 gap-1 bg-gray-100">
                      <MetricCard
                        label={t("cal_detail_market_cap" as never)}
                        value={formatCompact(detail.company_metrics.marketCap)}
                      />
                      <MetricCard
                        label={t("cal_detail_pe_ratio" as never)}
                        value={(detail.company_metrics.peRatio ?? 0).toFixed(2)}
                      />
                      <MetricCard
                        label={t("cal_detail_roe" as never)}
                        value={formatPct(detail.company_metrics.roe)}
                      />
                      <MetricCard
                        label={t("cal_detail_revenue_growth" as never)}
                        value={formatPct(detail.company_metrics.revenueGrowth)}
                      />
                    </div>
                  </div>

                  {/* Track Record / History Table */}
                  <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
                    <div className="px-5 py-3 border-b border-gray-100 bg-slate-50">
                       <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wide">
                         {t("cal_detail_quarterly_history" as never) || "Track Record"}
                       </h3>
                    </div>
                    {detail.quarterly_history.length === 0 ? (
                      <div className="text-center py-6 text-sm text-slate-500 italic">
                        {t("cal_detail_no_data" as never)}
                      </div>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full text-xs text-left">
                          <thead>
                            <tr className="text-slate-500 border-b border-gray-100">
                              <th className="px-4 py-3 font-semibold uppercase tracking-wider">Quarter</th>
                              <th className="px-4 py-3 font-semibold uppercase tracking-wider">Date</th>
                              <th className="text-right px-4 py-3 font-semibold uppercase tracking-wider">EPS</th>
                              <th className="text-right px-4 py-3 font-semibold uppercase tracking-wider">Rev</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-gray-100">
                            {detail.quarterly_history.map((q) => (
                              <tr key={`${q.year}-Q${q.quarter}`} className="hover:bg-slate-50">
                                <td className="px-4 py-3 font-semibold text-slate-800">
                                  Q{q.quarter} {q.year}
                                </td>
                                <td className="px-4 py-3 text-slate-500">
                                  {q.date}
                                </td>
                                <td className="px-4 py-3 text-right font-medium text-slate-700">
                                  {(q.eps ?? 0).toFixed(2)}
                                </td>
                                <td className="px-4 py-3 text-right text-slate-500">
                                  {formatCompact(q.revenue)}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </>
              )}

              {!loading && !error && !detail && (
                 <div className="text-center py-8 text-sm text-slate-500 italic">
                  {t("cal_detail_no_data" as never)}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-white p-4 flex flex-col items-center justify-center text-center">
      <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1">
        {label}
      </div>
      <div className="text-lg font-extrabold text-slate-900">
        {value}
      </div>
    </div>
  );
}
