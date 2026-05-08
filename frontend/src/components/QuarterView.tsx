"use client";

import React, { useMemo } from "react";
import type { EarningsEntry } from "@/types/earnings";

interface QuarterViewProps {
  baseDate: Date;
  earnings: EarningsEntry[];
  onSelectWeek: (date: Date) => void;
}

const MONTH_NAMES = ["January","February","March","April","May","June","July","August","September","October","November","December"];
const MONTH_SHORT = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function toDateKey(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function getMonday(date: Date): Date {
  const d = new Date(date);
  const day = d.getDay();
  d.setDate(d.getDate() + (day === 0 ? -6 : 1 - day));
  d.setHours(0, 0, 0, 0);
  return d;
}

interface WeekRow {
  monday: Date;
  friday: Date;
  total: number;
  bmo: number;
  amc: number;
  topSymbols: string[];
}

function buildWeeksForMonth(year: number, month: number, earningsByDate: Map<string, EarningsEntry[]>): WeekRow[] {
  const firstOfMonth = new Date(year, month, 1);
  const lastOfMonth = new Date(year, month + 1, 0);
  let currentMonday = getMonday(firstOfMonth);
  const weeks: WeekRow[] = [];

  while (currentMonday <= lastOfMonth) {
    const friday = new Date(currentMonday);
    friday.setDate(currentMonday.getDate() + 4);
    let total = 0, bmo = 0, amc = 0;
    const topSymbols: string[] = [];

    for (let i = 0; i < 5; i++) {
      const day = new Date(currentMonday);
      day.setDate(currentMonday.getDate() + i);
      if (day.getMonth() !== month) continue;
      const dayEarnings = earningsByDate.get(toDateKey(day)) ?? [];
      total += dayEarnings.length;
      for (const e of dayEarnings) {
        if (e.hour === "BMO") bmo++; else amc++;
        if (topSymbols.length < 6) topSymbols.push(e.symbol);
      }
    }

    weeks.push({ monday: new Date(currentMonday), friday, total, bmo, amc, topSymbols });
    currentMonday.setDate(currentMonday.getDate() + 7);
  }

  return weeks;
}

export function QuarterView({ baseDate, earnings, onSelectWeek }: QuarterViewProps) {
  const months = useMemo(() => {
    const earningsByDate = new Map<string, EarningsEntry[]>();
    for (const e of earnings) {
      if (!earningsByDate.has(e.estimated_date)) earningsByDate.set(e.estimated_date, []);
      earningsByDate.get(e.estimated_date)!.push(e);
    }
    const startMonth = baseDate.getMonth();
    const startYear = baseDate.getFullYear();
    return Array.from({ length: 3 }, (_, i) => {
      const m = (startMonth + i) % 12;
      const y = startYear + Math.floor((startMonth + i) / 12);
      return { month: m, year: y, label: `${MONTH_NAMES[m]} ${y}`, weeks: buildWeeksForMonth(y, m, earningsByDate) };
    });
  }, [baseDate, earnings]);

  const fmtDay = (date: Date) => `${date.getDate()} ${MONTH_SHORT[date.getMonth()]}`;

  return (
    <div className="flex flex-col gap-8 w-full pb-8">
      {months.map((mo) => (
        <div key={`${mo.year}-${mo.month}`} className="flex flex-col gap-3">
          <div className="flex items-center gap-4">
            <h3 className="text-base font-bold text-slate-800">{mo.label}</h3>
            <div className="h-px flex-1 bg-slate-100" />
            <span className="text-xs text-slate-400">{mo.weeks.reduce((s, w) => s + w.total, 0)} events</span>
          </div>

          <div className="bg-white rounded-2xl border border-slate-100 shadow-[0_2px_15px_rgba(0,0,0,0.03)] overflow-hidden">
            {mo.weeks.map((week, wi) => {
              const hasEarnings = week.total > 0;
              return (
                <button
                  key={week.monday.toISOString()}
                  type="button"
                  onClick={() => onSelectWeek(week.monday)}
                  className={[
                    "w-full flex items-center gap-5 px-6 py-4 transition-all text-left",
                    wi > 0 && "border-t border-slate-50",
                    hasEarnings ? "hover:bg-slate-50 cursor-pointer" : "cursor-default opacity-50",
                  ].filter(Boolean).join(" ")}
                >
                  <div className="min-w-[140px] shrink-0">
                    <span className="text-sm font-semibold text-slate-700">{fmtDay(week.monday)}</span>
                    <span className="text-slate-300 mx-2">–</span>
                    <span className="text-sm font-semibold text-slate-700">{fmtDay(week.friday)}</span>
                  </div>

                  {week.topSymbols.length > 0 && (
                    <div className="flex items-center gap-1.5">
                      {week.topSymbols.map((sym) => (
                        <div key={sym} className="w-7 h-7 rounded-full overflow-hidden border border-slate-100 bg-slate-50 shrink-0" title={sym}>
                          <img
                            src={`https://assets.parqet.com/logos/symbol/${sym}?format=svg`}
                            alt={sym}
                            className="w-full h-full object-contain"
                            onError={(ev) => { (ev.target as HTMLImageElement).src = `https://ui-avatars.com/api/?name=${sym}&size=28&background=f1f5f9&color=475569&bold=true&font-size=0.45`; }}
                          />
                        </div>
                      ))}
                      {week.total > 6 && (
                        <span className="text-[11px] font-semibold text-slate-400 ml-1">+{week.total - 6}</span>
                      )}
                    </div>
                  )}

                  <div className="flex-1" />

                  <div className="flex items-center gap-2 shrink-0">
                    {week.bmo > 0 && (
                      <span className="text-[11px] font-bold bg-orange-50 text-orange-600 border border-orange-100 rounded-full px-2.5 py-1 leading-none">
                        {week.bmo} BMO
                      </span>
                    )}
                    {week.amc > 0 && (
                      <span className="text-[11px] font-bold bg-slate-700 text-white rounded-full px-2.5 py-1 leading-none">
                        {week.amc} AMC
                      </span>
                    )}
                    {week.total > 0 && (
                      <span className="text-xs text-slate-400 ml-1">{week.total} total</span>
                    )}
                  </div>

                  {hasEarnings && (
                    <svg className="w-4 h-4 text-slate-300 shrink-0" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                      <path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
