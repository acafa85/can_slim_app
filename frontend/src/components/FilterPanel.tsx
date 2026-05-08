"use client";

import React from "react";
import type { CalendarFilters } from "@/types/earnings";
import { useLanguage } from "@/context/LanguageContext";

interface FilterPanelProps {
  filters: CalendarFilters;
  onFiltersChange: (filters: CalendarFilters) => void;
  sortBy: string;
  onSortChange: (sort: string) => void;
  isOpen: boolean;
  onClose: () => void;
}

const STOCK_FILTERS = [
  { value: null, label: "All" },
  { value: "popular", label: "Popular" },
  { value: "mcap50b", label: "US + Market Cap >$50B" },
  { value: "mcap100b", label: "Market Cap > $100B" },
  { value: "mcap30b", label: "Market Cap > $30B" },
  { value: "mcap5b", label: "Market Cap > $5B" },
] as const;

const SORT_OPTIONS = [
  { value: "marketCap", label: "Market Cap" },
  { value: "alpha", label: "Alphabetical" },
  { value: "eps", label: "EPS (TTM)" },
] as const;

export function FilterPanel({
  filters,
  onFiltersChange,
  sortBy,
  onSortChange,
  isOpen,
  onClose,
}: FilterPanelProps) {
  const { t } = useLanguage();

  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/40 z-40"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Modal */}
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <div className="bg-[#16181D] rounded-3xl shadow-[0_40px_100px_rgba(0,0,0,0.8)] border border-white/5 w-full max-w-md p-8 relative">
          {/* Close button */}
          <button
            type="button"
            onClick={onClose}
            className="absolute top-6 right-6 text-gray-500 hover:text-white transition-all"
            aria-label="Close"
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <path d="M5 5l10 10M15 5L5 15" />
            </svg>
          </button>

          {/* Stock Filter section */}
          <div className="mb-8">
            <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4">
              Stock Filter
            </h3>
            <div className="grid grid-cols-2 gap-2">
              {STOCK_FILTERS.map((opt) => {
                const isActive = filters.marketCapRange === opt.value;
                return (
                  <label
                    key={opt.value ?? "all"}
                    className="flex items-center gap-2.5 cursor-pointer py-1.5"
                  >
                    <span
                      className={`w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 transition-colors ${
                        isActive
                          ? "border-mango-accent shadow-[0_0_10px_rgba(255,140,0,0.5)] bg-mango-accent/10"
                          : "border-white/10"
                      }`}
                    >
                      {isActive && (
                        <span className="w-2.5 h-2.5 rounded-full bg-mango-accent shadow-[0_0_5px_rgba(255,140,0,0.8)]" />
                      )}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        onFiltersChange({ ...filters, marketCapRange: opt.value })
                      }
                      className={`text-[10px] font-black uppercase tracking-widest text-left transition-all ${isActive ? "text-white" : "text-gray-500"}`}
                    >
                      {opt.label}
                    </button>
                  </label>
                );
              })}
            </div>
          </div>

          {/* Sort Earnings By section */}
          <div className="mb-8">
            <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4">
              Sort Earnings By
            </h3>
            <div className="grid grid-cols-2 gap-2">
              {SORT_OPTIONS.map((opt) => {
                const isActive = sortBy === opt.value;
                return (
                  <label
                    key={opt.value}
                    className="flex items-center gap-2.5 cursor-pointer py-1.5"
                  >
                    <span
                      className={`w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 transition-colors ${
                        isActive
                          ? "border-mango-accent shadow-[0_0_10px_rgba(255,140,0,0.5)] bg-mango-accent/10"
                          : "border-white/10"
                      }`}
                    >
                      {isActive && (
                        <span className="w-2.5 h-2.5 rounded-full bg-mango-accent shadow-[0_0_5px_rgba(255,140,0,0.8)]" />
                      )}
                    </span>
                    <button
                      type="button"
                      onClick={() => onSortChange(opt.value)}
                      className={`text-[10px] font-black uppercase tracking-widest text-left transition-all ${isActive ? "text-white" : "text-gray-500"}`}
                    >
                      {opt.label}
                    </button>
                  </label>
                );
              })}
            </div>
          </div>

          {/* Close button */}
          <button
            type="button"
            onClick={onClose}
            className="w-full py-4 rounded-xl bg-mango-accent text-[#090A0F] font-black tracking-widest uppercase text-[10px] shadow-[0_0_20px_rgba(255,140,0,0.3)] hover:shadow-[0_0_30px_rgba(255,140,0,0.5)] transition-all"
          >
            Close
          </button>
        </div>
      </div>
    </>
  );
}
