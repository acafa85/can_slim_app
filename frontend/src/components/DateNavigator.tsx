"use client";

import React from "react";
import type { CalendarState } from "@/types/earnings";
import { getWeekDays, getDateRangeText } from "@/lib/calendarDateUtils";
import { useLanguage } from "@/context/LanguageContext";
import { ChevronLeft, ChevronRight, Calendar as CalendarIcon } from "lucide-react";

interface DateNavigatorProps {
  baseDate: Date;
  viewMode: CalendarState["viewMode"];
  onNavigate: (newDate: Date) => void;
}

export function DateNavigator({ baseDate, viewMode, onNavigate }: DateNavigatorProps) {
  const { t } = useLanguage();

  const navigate = (direction: -1 | 1) => {
    const next = new Date(baseDate);
    switch (viewMode) {
      case "Diario": next.setDate(next.getDate() + direction); break;
      case "Semanal": next.setDate(next.getDate() + direction * 7); break;
      case "Mensual": next.setMonth(next.getMonth() + direction); break;
      case "Trimestral": next.setMonth(next.getMonth() + direction * 3); break;
    }
    onNavigate(next);
  };

  const days = getWeekDays(baseDate);
  const rangeText = getDateRangeText(days, viewMode, t);

  return (
    <div className="flex items-center gap-6">
      <div className="flex bg-[#1a1c24] rounded-xl border border-white/5 p-1">
        <button
          onClick={() => navigate(-1)}
          className="p-2 rounded-lg hover:bg-white/[0.05] text-white/60 hover:text-white transition-all"
        >
          <ChevronLeft size={18} />
        </button>
        
        <div className="flex items-center gap-3 px-6 border-x border-white/5 min-w-[220px] justify-center">
          <CalendarIcon size={14} className="text-white/40" />
          <span className="text-[11px] font-bold uppercase tracking-widest text-white select-none">
            {rangeText}
          </span>
        </div>

        <button
          onClick={() => navigate(1)}
          className="p-2 rounded-lg hover:bg-white/[0.05] text-white/60 hover:text-white transition-all"
        >
          <ChevronRight size={18} />
        </button>
      </div>
    </div>
  );
}
