"use client";

import React, { useState, useEffect, useMemo, useCallback, useRef } from "react";
import type {
  EarningsEntry,
  CalendarFilters,
  StatsBarData,
  CalendarState,
} from "@/types/earnings";
import { getWeekDays } from "@/lib/calendarDateUtils";
import { apiClient } from "@/lib/apiClient";
import { useLanguage } from "@/context/LanguageContext";
import { StatsBar } from "./StatsBar";
import { DateNavigator } from "./DateNavigator";
import { WeekGrid } from "./WeekGrid";
import { DayView } from "./DayView";
import { MonthView } from "./MonthView";
import { QuarterView } from "./QuarterView";
import { EarningDetailPanel } from "./EarningDetailPanel";
import { FilterPanel } from "./FilterPanel";
import { EarningsSearchBar } from "./EarningsSearchBar";
import { CalendarActions } from "./CalendarActions";
import { EarningsSkeleton, EarningsErrorBoundary } from "./EarningsUI";
import { motion } from "framer-motion";
import { Sparkles, Globe, Binary, RefreshCw, Layers } from "lucide-react";

function toISODate(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function getMonday(date: Date): Date {
  const d = new Date(date);
  const dow = d.getDay();
  const diff = dow === 0 ? -6 : 1 - dow;
  d.setDate(d.getDate() + diff);
  d.setHours(0, 0, 0, 0);
  return d;
}

function getDateRange(baseDate: Date, viewMode: CalendarState["viewMode"]): { start: string; end: string } {
  switch (viewMode) {
    case "Diario": return { start: toISODate(baseDate), end: toISODate(baseDate) };
    case "Semanal": {
      const monday = getMonday(baseDate);
      const friday = new Date(monday);
      friday.setDate(monday.getDate() + 4);
      return { start: toISODate(monday), end: toISODate(friday) };
    }
    case "Mensual": {
      const first = new Date(baseDate.getFullYear(), baseDate.getMonth(), 1);
      const last = new Date(baseDate.getFullYear(), baseDate.getMonth() + 1, 0);
      return { start: toISODate(first), end: toISODate(last) };
    }
    case "Trimestral": {
      const first = new Date(baseDate.getFullYear(), baseDate.getMonth(), 1);
      const last = new Date(baseDate.getFullYear(), baseDate.getMonth() + 3, 0);
      return { start: toISODate(first), end: toISODate(last) };
    }
  }
}

function computeStats(earnings: EarningsEntry[]): StatsBarData {
  let bmoCount = 0, amcCount = 0;
  for (const e of earnings) { if (e.hour === "BMO") bmoCount++; else amcCount++; }
  return { totalEvents: earnings.length, bmoCount, amcCount, beatsCount: 0, missesCount: 0 };
}

const VIEW_MODES: { mode: CalendarState["viewMode"]; key: string }[] = [
  { mode: "Diario", key: "cal_day" },
  { mode: "Semanal", key: "cal_week" },
  { mode: "Mensual", key: "cal_month" },
  { mode: "Trimestral", key: "cal_quarter" },
];

export function CalendarView() {
  return (
    <EarningsErrorBoundary>
      <CalendarViewContent />
    </EarningsErrorBoundary>
  );
}

function CalendarViewContent() {
  const { t } = useLanguage();
  const [earnings, setEarnings] = useState<EarningsEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<CalendarState["viewMode"]>("Semanal");
  const [baseDate, setBaseDate] = useState<Date>(new Date());
  const [searchQuery, setSearchQuery] = useState("");
  const [filters, setFilters] = useState<CalendarFilters>({ marketCapRange: "popular", sector: null, onlyLargeCap: false });
  const [sortBy, setSortBy] = useState("marketCap");
  const [selectedEarning, setSelectedEarning] = useState<EarningsEntry | null>(null);
  const [filterPanelOpen, setFilterPanelOpen] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const statsBar = useMemo(() => computeStats(earnings), [earnings]);
  const weekDays = useMemo(() => getWeekDays(baseDate), [baseDate]);

  const fetchEarnings = useCallback(async () => {
    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    const { start, end } = getDateRange(baseDate, viewMode);
    const params = new URLSearchParams({ start, end, sort: sortBy });
    if (filters.marketCapRange) params.set("filter", filters.marketCapRange);
    if (filters.sector) params.set("sector", filters.sector);
    if (searchQuery.trim()) params.set("search", searchQuery.trim());

    try {
      const data = await apiClient.get<{ earnings: EarningsEntry[] }>(`/calendar/earnings?${params.toString()}`, { signal: controller.signal });
      if (!controller.signal.aborted) setEarnings(data.earnings || []);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (!controller.signal.aborted) setEarnings([]);
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }, [baseDate, viewMode, filters, searchQuery, sortBy]);

  useEffect(() => {
    fetchEarnings();
    return () => { if (abortRef.current) abortRef.current.abort(); };
  }, [fetchEarnings]);

  const handleNavigate = useCallback((newDate: Date) => setBaseDate(newDate), []);
  const handleSelectEarning = useCallback((entry: EarningsEntry) => setSelectedEarning(entry), []);
  const handleCloseDetail = useCallback(() => setSelectedEarning(null), []);
  const handleRefresh = useCallback(() => fetchEarnings(), [fetchEarnings]);
  const handleToggleFilters = useCallback(() => setFilterPanelOpen(prev => !prev), []);
  const handleMonthDaySelect = useCallback((date: Date) => { setBaseDate(date); setViewMode("Diario"); }, []);
  const handleQuarterWeekSelect = useCallback((date: Date) => { setBaseDate(date); setViewMode("Semanal"); }, []);

  return (
    <div className="flex flex-col h-full bg-slate-50 text-slate-900 overflow-hidden font-sans">
      
      {/* ─── TOP HEADER ─────────────────────────────────────────────── */}
      <div className="bg-[#0f111a] px-8 py-4 shrink-0 flex items-center justify-between border-b border-white/5">
        {/* Title + badge */}
        <div className="flex items-center gap-4">
          <div>
            <h1 className="text-sm font-bold text-white tracking-tight leading-none">Earnings Calendar</h1>
            <p className="text-[10px] text-white/40 mt-0.5 tracking-wider">Real-time NASDAQ data</p>
          </div>
          {loading && (
            <div className="flex items-center gap-1.5 bg-blue-500/10 border border-blue-500/20 rounded-full px-3 py-1">
              <div className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" />
              <span className="text-[10px] font-medium text-blue-400 tracking-wide">Syncing…</span>
            </div>
          )}
          {!loading && earnings.length > 0 && (
            <div className="flex items-center gap-1.5 bg-emerald-500/10 border border-emerald-500/20 rounded-full px-3 py-1">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span className="text-[10px] font-medium text-emerald-400 tracking-wide">{earnings.length} events</span>
            </div>
          )}
        </div>

        {/* Stats inline */}
        {!loading && earnings.length > 0 && (
          <div className="hidden lg:flex items-center gap-6 text-center">
            <div>
              <div className="text-xs font-bold text-white">{statsBar.bmoCount}</div>
              <div className="text-[9px] text-white/40 uppercase tracking-wider">Before Open</div>
            </div>
            <div className="w-px h-6 bg-white/10" />
            <div>
              <div className="text-xs font-bold text-white">{statsBar.amcCount}</div>
              <div className="text-[9px] text-white/40 uppercase tracking-wider">After Close</div>
            </div>
          </div>
        )}

        {/* Controls right */}
        <div className="flex items-center gap-3">
          <DateNavigator baseDate={baseDate} viewMode={viewMode} onNavigate={handleNavigate} />

          <div className="flex items-center gap-1 bg-[#1a1c24] p-1 rounded-xl border border-white/5">
            {VIEW_MODES.map(({ mode, key }) => (
              <button
                key={mode} onClick={() => setViewMode(mode)}
                className={`px-4 py-1.5 rounded-lg text-[11px] font-semibold transition-all ${
                  viewMode === mode 
                   ? "bg-white text-slate-900 shadow-sm" 
                   : "text-white/50 hover:text-white"
                }`}
              >
                {t(key as any)}
              </button>
            ))}
          </div>

          <div className="w-[180px]">
            <EarningsSearchBar value={searchQuery} onChange={setSearchQuery} />
          </div>

          <CalendarActions
            earnings={earnings}
            loading={loading}
            onRefresh={handleRefresh}
            onToggleFilters={handleToggleFilters}
          />
        </div>
      </div>

      {/* ─── CALENDAR MATRIX ─────────────────────────────────────────────── */}
      <div className="flex-1 p-6 min-h-0 flex flex-col">
        <div className="flex-1 min-h-0 overflow-y-auto">
          {loading && earnings.length === 0 ? (
            <EarningsSkeleton viewMode={viewMode} count={12} />
          ) : (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.3 }} className="h-full flex flex-col">
              {viewMode === "Semanal" && (
                <WeekGrid days={weekDays} earnings={earnings} onSelectEarning={handleSelectEarning} />
              )}
              {viewMode === "Diario" && (
                <DayView date={baseDate} earnings={earnings} onSelectEarning={handleSelectEarning} />
              )}
              {viewMode === "Mensual" && (
                <MonthView baseDate={baseDate} earnings={earnings} onSelectDay={handleMonthDaySelect} />
              )}
              {viewMode === "Trimestral" && (
                <QuarterView baseDate={baseDate} earnings={earnings} onSelectWeek={handleQuarterWeekSelect} />
              )}
            </motion.div>
          )}
        </div>
      </div>

      <EarningDetailPanel entry={selectedEarning} onClose={handleCloseDetail} />
      <FilterPanel filters={filters} onFiltersChange={setFilters} sortBy={sortBy} onSortChange={setSortBy} isOpen={filterPanelOpen} onClose={() => setFilterPanelOpen(false)} />
    </div>
  );
}
