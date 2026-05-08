"use client";

import React, { useMemo } from "react";
import type { EarningsEntry } from "@/types/earnings";
import { useLanguage } from "@/context/LanguageContext";

interface MonthViewProps {
  baseDate: Date;
  earnings: EarningsEntry[];
  onSelectDay: (date: Date) => void;
}

const DAY_HEADERS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
const MONTH_NAMES = ["January","February","March","April","May","June","July","August","September","October","November","December"];

function toDateKey(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function isSameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

interface CalCell {
  date: Date;
  isCurrentMonth: boolean;
  isToday: boolean;
  isWeekend: boolean;
  bmo: EarningsEntry[];
  amc: EarningsEntry[];
}

export function MonthView({ baseDate, earnings, onSelectDay }: MonthViewProps) {
  const cells = useMemo<CalCell[]>(() => {
    const today = new Date();
    const year = baseDate.getFullYear();
    const month = baseDate.getMonth();

    const earningsByDate = new Map<string, EarningsEntry[]>();
    for (const e of earnings) {
      if (!earningsByDate.has(e.estimated_date)) earningsByDate.set(e.estimated_date, []);
      earningsByDate.get(e.estimated_date)!.push(e);
    }

    const firstOfMonth = new Date(year, month, 1);
    const startDow = firstOfMonth.getDay() === 0 ? 6 : firstOfMonth.getDay() - 1;
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const totalCells = Math.ceil((startDow + daysInMonth) / 7) * 7;

    return Array.from({ length: totalCells }, (_, i) => {
      const date = new Date(year, month, 1 + (i - startDow));
      const dow = date.getDay();
      const isWeekend = dow === 0 || dow === 6;
      const dateKey = toDateKey(date);
      const dayEarnings = earningsByDate.get(dateKey) ?? [];
      const bmo = dayEarnings.filter(e => e.hour === "BMO").sort((a,b) => b.marketCap - a.marketCap);
      const amc = dayEarnings.filter(e => e.hour !== "BMO").sort((a,b) => b.marketCap - a.marketCap);
      return { date, isCurrentMonth: date.getMonth() === month, isToday: isSameDay(date, today), isWeekend, bmo, amc };
    });
  }, [baseDate, earnings]);

  const monthLabel = `${MONTH_NAMES[baseDate.getMonth()]} ${baseDate.getFullYear()}`;

  return (
    <div className="w-full flex flex-col gap-4">
      <div className="text-lg font-bold text-slate-700">{monthLabel}</div>

      <div className="grid grid-cols-7 gap-px bg-slate-100 border border-slate-100 rounded-2xl overflow-hidden shadow-[0_2px_20px_rgba(0,0,0,0.04)]">
        {DAY_HEADERS.map((d) => (
          <div key={d} className={`bg-slate-50 text-center text-[11px] font-bold uppercase tracking-widest py-3 ${d === "SAT" || d === "SUN" ? "text-slate-300" : "text-slate-500"}`}>
            {d}
          </div>
        ))}

        {cells.map((cell, idx) => {
          const hasEarnings = (cell.bmo.length > 0 || cell.amc.length > 0) && !cell.isWeekend;
          const topLogos = [...cell.bmo, ...cell.amc].slice(0, 3);

          return (
            <button
              key={idx}
              type="button"
              onClick={() => hasEarnings && onSelectDay(cell.date)}
              disabled={!hasEarnings}
              className={[
                "relative flex flex-col p-2.5 min-h-[110px] transition-all text-left bg-white",
                !cell.isCurrentMonth && "bg-slate-50/70",
                cell.isWeekend && "bg-slate-50/50",
                cell.isToday && "bg-blue-50",
                hasEarnings && "cursor-pointer hover:bg-slate-50 hover:z-10",
                !hasEarnings && "cursor-default",
              ].filter(Boolean).join(" ")}
            >
              <span className={[
                "text-sm font-bold w-7 h-7 flex items-center justify-center rounded-full mb-1.5 shrink-0",
                cell.isToday ? "bg-blue-600 text-white shadow-sm" : cell.isCurrentMonth ? (cell.isWeekend ? "text-slate-300" : "text-slate-700") : "text-slate-300",
              ].join(" ")}>
                {cell.date.getDate()}
              </span>

              {hasEarnings && topLogos.length > 0 && (
                <div className="flex flex-wrap gap-1 mb-1.5">
                  {topLogos.map((e) => (
                    <div key={e.symbol} className="w-5 h-5 rounded-full overflow-hidden border border-slate-100 bg-white shadow-sm shrink-0" title={e.symbol}>
                      <img
                        src={`https://assets.parqet.com/logos/symbol/${e.symbol}?format=svg`}
                        alt={e.symbol}
                        className="w-full h-full object-contain"
                        onError={(ev) => { (ev.target as HTMLImageElement).src = `https://ui-avatars.com/api/?name=${e.symbol}&size=20&background=f1f5f9&color=475569&bold=true&font-size=0.45`; }}
                      />
                    </div>
                  ))}
                </div>
              )}

              {hasEarnings && (
                <div className="flex gap-1 mt-auto flex-wrap">
                  {cell.bmo.length > 0 && (
                    <span className="text-[9px] font-bold bg-orange-50 text-orange-600 border border-orange-100 rounded px-1.5 py-0.5 leading-none">
                      {cell.bmo.length} BMO
                    </span>
                  )}
                  {cell.amc.length > 0 && (
                    <span className="text-[9px] font-bold bg-slate-700 text-white rounded px-1.5 py-0.5 leading-none">
                      {cell.amc.length} AMC
                    </span>
                  )}
                </div>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
