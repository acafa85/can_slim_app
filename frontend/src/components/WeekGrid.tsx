"use client";

import React, { useMemo } from "react";
import type { EarningsEntry } from "@/types/earnings";
import { EarningCard } from "./EarningCard";
import { useLanguage } from "@/context/LanguageContext";
import { formatDayLabel } from "@/lib/calendarDateUtils";

interface WeekGridProps {
  days: Date[];
  earnings: EarningsEntry[];
  onSelectEarning: (entry: EarningsEntry) => void;
}

function toDateKey(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function WeekGrid({ days, earnings, onSelectEarning }: WeekGridProps) {
  const { t } = useLanguage();

  const columns = useMemo(() => {
    const byDate = new Map<string, EarningsEntry[]>();
    for (const e of earnings) {
      if (!byDate.has(e.estimated_date)) byDate.set(e.estimated_date, []);
      byDate.get(e.estimated_date)!.push(e);
    }
    return days.map((date) => {
      const dateKey = toDateKey(date);
      const dayEarnings = byDate.get(dateKey) ?? [];
      const bmo = dayEarnings.filter(e => e.hour === "BMO").sort((a,b) => b.marketCap - a.marketCap);
      const amc = dayEarnings.filter(e => e.hour !== "BMO").sort((a,b) => b.marketCap - a.marketCap);
      return { date, label: formatDayLabel(date, t), bmo, amc };
    });
  }, [days, earnings, t]);

  const todayStr = toDateKey(new Date());

  return (
    <div className="grid grid-cols-5 gap-3 h-full">
      {columns.map((col) => {
        const isToday = toDateKey(col.date) === todayStr;
        return (
          <div
            key={col.label}
            className={[
              "flex flex-col rounded-2xl overflow-hidden border transition-all",
              isToday
                ? "border-blue-200 shadow-[0_4px_20px_rgba(59,130,246,0.10)]"
                : "border-slate-100 shadow-[0_2px_8px_rgba(0,0,0,0.02)] hover:border-slate-200",
            ].join(" ")}
          >
            {/* Column header */}
            <div className={`flex items-center justify-center py-2.5 border-b ${isToday ? "bg-blue-600 border-blue-500" : "bg-white border-slate-50"}`}>
              <span className={`text-[12px] font-bold tracking-wide ${isToday ? "text-white" : "text-slate-600"}`}>
                {col.label}
              </span>
            </div>

            {/* Content */}
            <div className="flex flex-col gap-2 p-2 flex-1 bg-slate-50/30">
              <Section entries={col.bmo} label="BMO" noReportsText={t("cal_no_reports" as never)} onSelect={onSelectEarning} />
              <Section entries={col.amc} label="AMC" noReportsText={t("cal_no_reports" as never)} onSelect={onSelectEarning} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

interface SectionProps {
  entries: EarningsEntry[];
  label: string;
  noReportsText: string;
  onSelect: (entry: EarningsEntry) => void;
}

function Section({ entries, label, noReportsText, onSelect }: SectionProps) {
  const isBmo = label === "BMO";
  return (
    <div className={`flex flex-col rounded-xl overflow-hidden border ${isBmo ? "border-orange-100" : "border-slate-200/70"} bg-white shadow-[0_1px_3px_rgba(0,0,0,0.01)]`}>
      {/* Section header */}
      <div className={`flex items-center justify-between px-2.5 py-1.5 ${isBmo ? "bg-orange-50 border-b border-orange-100" : "bg-slate-700 border-b border-slate-600"}`}>
        <span className={`text-[10px] font-bold uppercase tracking-widest ${isBmo ? "text-orange-600" : "text-slate-100"}`}>
          {isBmo ? "Before Open" : "After Close"}
        </span>
        {entries.length > 0 && (
          <span className={`text-[9px] font-semibold ${isBmo ? "text-orange-400" : "text-slate-400"}`}>
            {entries.length}
          </span>
        )}
      </div>

      {/* Cards grid */}
      <div className="p-1.5 min-h-[80px]">
        {entries.length === 0 ? (
          <div className="flex items-center justify-center h-16">
            <span className="text-[10px] text-slate-300 italic">{noReportsText}</span>
          </div>
        ) : (
          <div className="grid grid-cols-3 gap-1.5">
            {entries.map((entry) => (
              <EarningCard key={entry.symbol} entry={entry} onClick={onSelect} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
