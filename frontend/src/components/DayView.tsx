"use client";

import React, { useMemo } from "react";
import type { EarningsEntry } from "@/types/earnings";
import { StockLogo } from "./StockLogo";
import { useLanguage } from "@/context/LanguageContext";
import { formatDayLabel } from "@/lib/calendarDateUtils";

interface DayViewProps {
  date: Date;
  earnings: EarningsEntry[];
  onSelectEarning: (entry: EarningsEntry) => void;
}

function toDateKey(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function DayView({ date, earnings, onSelectEarning }: DayViewProps) {
  const { t } = useLanguage();

  const { bmo, amc } = useMemo(() => {
    const dateKey = toDateKey(date);
    const dayEarnings = earnings.filter((e) => e.estimated_date === dateKey);
    const bmo: EarningsEntry[] = [];
    const amc: EarningsEntry[] = [];
    for (const e of dayEarnings) {
      if (e.hour === "BMO") bmo.push(e); else amc.push(e);
    }
    bmo.sort((a, b) => b.marketCap - a.marketCap);
    amc.sort((a, b) => b.marketCap - a.marketCap);
    return { bmo, amc };
  }, [date, earnings]);

  const label = formatDayLabel(date, t);

  return (
    <div className="max-w-3xl mx-auto flex flex-col gap-6 pb-8">
      <div className="flex items-center gap-3 pt-2">
        <div className="h-px flex-1 bg-slate-200" />
        <span className="text-sm font-bold text-slate-600 uppercase tracking-widest px-4">{label}</span>
        <div className="h-px flex-1 bg-slate-200" />
      </div>

      <DaySection
        entries={bmo}
        label="Before Market Open"
        badgeClass="bg-orange-50 text-orange-600 border border-orange-100"
        noReportsText={t("cal_no_reports" as never)}
        onSelect={onSelectEarning}
      />

      <DaySection
        entries={amc}
        label="After Market Close"
        badgeClass="bg-slate-800 text-white border border-slate-700"
        noReportsText={t("cal_no_reports" as never)}
        onSelect={onSelectEarning}
      />
    </div>
  );
}

interface DaySectionProps {
  entries: EarningsEntry[];
  label: string;
  noReportsText: string;
  badgeClass: string;
  onSelect: (entry: EarningsEntry) => void;
}

function DaySection({ entries, label, noReportsText, badgeClass, onSelect }: DaySectionProps) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-3">
        <span className={`text-[11px] font-bold uppercase tracking-wider px-3 py-1.5 rounded-full ${badgeClass}`}>{label}</span>
        {entries.length > 0 && <span className="text-xs text-slate-400">{entries.length} companies</span>}
      </div>

      {entries.length === 0 ? (
        <div className="flex items-center justify-center py-10 rounded-2xl border border-dashed border-slate-200 bg-white">
          <span className="text-sm text-slate-400 italic">{noReportsText}</span>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-100 shadow-[0_2px_15px_rgba(0,0,0,0.03)] overflow-hidden">
          <div className="grid grid-cols-1 divide-y divide-slate-50">
            {entries.map((entry) => (
              <button
                key={entry.symbol}
                type="button"
                onClick={() => onSelect(entry)}
                className="flex items-center gap-4 px-6 py-3.5 hover:bg-slate-50 transition-colors text-left group"
              >
                <div className="w-10 h-10 rounded-full overflow-hidden border border-slate-100 shrink-0">
                  <StockLogo symbol={entry.symbol} size="medium" className="!rounded-none !border-0 w-full h-full" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-bold text-slate-800 text-sm">{entry.symbol}</div>
                  <div className="text-xs text-slate-500 truncate">{entry.name}</div>
                </div>
                <div className="text-right shrink-0">
                  {entry.marketCap > 0 && (
                    <div className="text-sm font-semibold text-slate-700">${(entry.marketCap / 1e9).toFixed(1)}B</div>
                  )}
                  <div className="text-[10px] text-slate-400 uppercase tracking-wide">mkt cap</div>
                </div>
                <svg className="w-4 h-4 text-slate-300 group-hover:text-slate-500 transition-colors shrink-0" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                  <path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
