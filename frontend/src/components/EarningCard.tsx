"use client";

import React from "react";
import { StockLogo } from "./StockLogo";
import type { EarningsEntry } from "@/types/earnings";

interface EarningCardProps {
  entry: EarningsEntry;
  onClick: (entry: EarningsEntry) => void;
}

function fmt(n: number): string {
  if (n >= 1e12) return `$${(n/1e12).toFixed(1)}T`;
  if (n >= 1e9)  return `$${(n/1e9).toFixed(0)}B`;
  if (n >= 1e6)  return `$${(n/1e6).toFixed(0)}M`;
  return "";
}

export function EarningCard({ entry, onClick }: EarningCardProps) {
  const changePct = entry.change_pct ?? 0;
  const isPos = changePct >= 0;
  const hasPrice = entry.price > 0;
  const hasCap = entry.marketCap > 0;

  return (
    <button
      type="button"
      onClick={() => onClick(entry)}
      className="flex flex-col items-center gap-1 p-2 bg-white rounded-xl border border-slate-100/70 hover:border-slate-200 hover:shadow-[0_6px_20px_rgba(0,0,0,0.07)] hover:-translate-y-0.5 transition-all duration-200 cursor-pointer group w-full text-center"
      title={`${entry.symbol} — ${entry.name}`}
    >
      {/* Logo */}
      <div className="w-9 h-9 rounded-full overflow-hidden border border-slate-100 shadow-sm group-hover:shadow-md transition-shadow shrink-0">
        <StockLogo symbol={entry.symbol} className="!rounded-none !border-0 w-full h-full" size="small" />
      </div>

      {/* Ticker */}
      <span className="text-[11px] font-bold text-slate-700 tracking-wide leading-none">{entry.symbol}</span>

      {/* Price + change */}
      {hasPrice && (
        <div className="flex flex-col items-center gap-0.5 w-full">
          <span className="text-[11px] font-semibold text-slate-600">${entry.price.toFixed(2)}</span>
          <span className={`text-[10px] font-bold leading-none ${isPos ? "text-emerald-600" : "text-red-500"}`}>
            {isPos ? "+" : ""}{changePct.toFixed(2)}%
          </span>
        </div>
      )}

      {/* Market cap pill */}
      {hasCap && (
        <span className="text-[9px] font-medium text-slate-400 leading-none">{fmt(entry.marketCap)}</span>
      )}
    </button>
  );
}
