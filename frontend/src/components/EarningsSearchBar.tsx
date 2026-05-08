"use client";

import React, { useState, useEffect } from "react";
import { useLanguage } from "@/context/LanguageContext";

interface EarningsSearchBarProps {
  value: string;
  onChange: (query: string) => void;
}

/**
 * EarningsSearchBar — Search input with 300ms debounce for the earnings calendar.
 * Filters by symbol, company name, or sector (case-insensitive matching handled by parent/backend).
 * Validates: Requirements 8.1, 8.2
 */
export function EarningsSearchBar({ value, onChange }: EarningsSearchBarProps) {
  const { t } = useLanguage();
  const [localValue, setLocalValue] = useState(value);

  // Sync local state when the controlled value changes externally
  useEffect(() => {
    setLocalValue(value);
  }, [value]);

  // 300ms debounce: call onChange after user stops typing
  useEffect(() => {
    const timer = setTimeout(() => {
      if (localValue !== value) {
        onChange(localValue);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [localValue, onChange, value]);

  const handleClear = () => {
    setLocalValue("");
    onChange("");
  };

  return (
    <div className="relative w-full">
      {/* Search icon */}
      <svg
        className="absolute left-3 top-1/2 -translate-y-1/2 text-mango-secondary pointer-events-none"
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <circle cx="11" cy="11" r="8" />
        <path d="M21 21l-4.35-4.35" />
      </svg>

      <input
        type="text"
        value={localValue}
        onChange={(e) => setLocalValue(e.target.value)}
        placeholder={t("cal_search" as never)}
        className="w-full pl-10 pr-9 py-2 text-xs font-medium bg-[#1a1c24] border border-white/5 rounded-xl text-white placeholder:text-white/40 focus:outline-none focus:ring-1 focus:ring-white/20 transition-all shadow-sm"
        aria-label={t("cal_search" as never)}
      />

      {/* Clear button — visible only when text is present */}
      {localValue && (
        <button
          type="button"
          onClick={handleClear}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 p-0.5 rounded text-mango-secondary hover:text-mango-primary transition-colors"
          aria-label="Clear search"
        >
          <svg
            width="14"
            height="14"
            viewBox="0 0 20 20"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          >
            <path d="M5 5l10 10M15 5L5 15" />
          </svg>
        </button>
      )}
    </div>
  );
}
