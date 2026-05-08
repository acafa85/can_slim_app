"use client";

import React, { useCallback } from "react";
import type { EarningsEntry } from "@/types/earnings";
import { useLanguage } from "@/context/LanguageContext";

interface CalendarActionsProps {
  earnings: EarningsEntry[];
  loading: boolean;
  onRefresh: () => void;
  onToggleFilters: () => void;
}

/**
 * CalendarActions — horizontal button group with Refresh, Download CSV, and Filters toggle.
 * Validates: Requirements 9.1, 9.2, 9.3, 9.4
 */
export function CalendarActions({
  earnings,
  loading,
  onRefresh,
  onToggleFilters,
}: CalendarActionsProps) {
  const { t } = useLanguage();

  const handleDownloadCSV = useCallback(() => {
    const header = "símbolo,nombre,fecha,hora,sector,marketCap,EPS";
    const rows = earnings.map((e) => {
      const escapedName = e.name.includes(",") ? `"${e.name}"` : e.name;
      return `${e.symbol},${escapedName},${e.estimated_date},${e.hour},${e.sector},${e.marketCap},${e.eps}`;
    });
    const csv = [header, ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "earnings.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }, [earnings]);

  return (
    <div className="flex items-center gap-2">
      {/* Refresh */}
      <button
        type="button"
        onClick={onRefresh}
        disabled={loading}
        className="flex items-center gap-2 px-3 py-2 rounded-xl border border-white/5 bg-[#1a1c24] shadow-sm text-xs font-medium text-white/60 hover:text-white hover:border-white/20 transition-all disabled:opacity-50"
        aria-label={t("cal_refresh" as never)}
      >
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className={loading ? "animate-spin" : ""}
        >
          <path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" />
          <path d="M21 3v5h-5" />
        </svg>
        <span className="hidden sm:inline">{t("cal_refresh" as never)}</span>
      </button>

      {/* Download CSV */}
      <button
        type="button"
        onClick={handleDownloadCSV}
        className="flex items-center gap-2 px-3 py-2 rounded-xl border border-white/5 bg-[#1a1c24] shadow-sm text-xs font-medium text-white/60 hover:text-white hover:border-white/20 transition-all"
        aria-label={t("cal_download" as never)}
      >
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
          <polyline points="7 10 12 15 17 10" />
          <line x1="12" y1="15" x2="12" y2="3" />
        </svg>
        <span className="hidden sm:inline">{t("cal_download" as never)}</span>
      </button>

      {/* Filters toggle */}
      <button
        type="button"
        onClick={onToggleFilters}
        className="flex items-center gap-2 px-3 py-2 rounded-xl border border-white/5 bg-[#1a1c24] shadow-sm text-xs font-medium text-white/60 hover:text-white hover:border-white/20 transition-all"
        aria-label={t("cal_filters" as never)}
      >
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
        </svg>
        <span className="hidden sm:inline">{t("cal_filters" as never)}</span>
      </button>
    </div>
  );
}
