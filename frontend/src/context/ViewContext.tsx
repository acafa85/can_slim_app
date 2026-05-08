"use client";

import React, { createContext, useContext, useState, ReactNode } from "react";
import type { AnalysisData } from "@/components/AssetAnalysis";

export type View = "dashboard" | "analysis" | "scanner" | "momentum" | "portfolio" | "screener" | "alerts" | "calendar" | "charting" | "watchlist" | "etfs" | "dividends" | "ideas" | "trending" | "topinvestors" | "mangoai" | "settings" | "crypto" | "forex" | "marketpulse" | "news" | "treemap" | "neural" | "advanced_analysis" | "backtesting";
export type AnalysisTab = "overview" | "key_financials" | "financials" | "kpis" | "estimates" | "valuation" | "scoring" | "ai_report" | "ownership" | "dividends" | "filings" | "investor_relations";
export type MarketRegion = 
  // Americas
  | "US" | "CA" | "MX" | "BR" | "AR" | "CL" | "CO" | "PE" | "AR_BA"
  // Europe
  | "GB" | "DE" | "FR" | "IT" | "ES" | "NL" | "CH" | "SE" | "NO" | "DK" | "FI" | "BE" | "AT" | "IE" | "PT" | "PL" | "CZ" | "HU" | "RO" | "GR" | "RU" | "UA"
  // Asia Pacific
  | "JP" | "HK" | "SG" | "AU" | "NZ" | "KR" | "TW" | "IN" | "CN" | "ID" | "MY" | "TH" | "PH" | "VN"
  // Middle East & Africa
  | "SA" | "AE" | "IL" | "TR" | "ZA" | "NG" | "KE" | "EG"
  // Composite
  | "GLOBAL" | "EMERGING" | "DEVELOPED" | "ASIAPAC" | "EUROPE" | "AMERICAS";

interface ViewContextType {
  view: View;
  setView: (view: View) => void;
  analysisTab: AnalysisTab;
  setAnalysisTab: (tab: AnalysisTab) => void;
  region: MarketRegion;
  setRegion: (region: MarketRegion) => void;
  ticker: string;
  setTicker: (ticker: string) => void;
  result: AnalysisData | null;
  setResult: (result: AnalysisData | null) => void;
  handleSearch: (t: string) => void;
}

const ViewContext = createContext<ViewContextType | undefined>(undefined);

export function ViewProvider({ children }: { children: ReactNode }) {
  const [view, setView] = useState<View>("dashboard");
  const [analysisTab, setAnalysisTab] = useState<AnalysisTab>("overview");
  const [region, setRegion] = useState<MarketRegion>("US");
  const [ticker, setTicker] = useState("");
  const [result, setResult] = useState<AnalysisData | null>(null);

  const handleSearch = (t: string) => {
    const symbol = t.toUpperCase();
    setTicker(symbol);
    setView("analysis");
    setAnalysisTab("overview");
    // Don't clear result if it's the same ticker, but usually we want fresh data
    setResult(null);
  };

  return (
    <ViewContext.Provider value={{ 
      view, setView, 
      analysisTab, setAnalysisTab,
      region, setRegion,
      ticker, setTicker, 
      result, setResult, 
      handleSearch 
    }}>
      {children}
    </ViewContext.Provider>
  );
}

export function useView() {
  const context = useContext(ViewContext);
  if (context === undefined) {
    throw new Error("useView must be used within a ViewProvider");
  }
  return context;
}
