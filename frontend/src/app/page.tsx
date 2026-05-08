"use client";

import dynamic from "next/dynamic";
import { useView } from "@/context/ViewContext";
import { ErrorBoundary } from "@/components/ErrorBoundary";

// Dynamic imports to prevent SSR issues and initialization errors during build
const BentoGrid = dynamic(() => import("@/components/Dashboard").then(mod => mod.BentoGrid), { ssr: false });
const AssetAnalysis = dynamic(() => import("@/components/AssetAnalysis").then(mod => mod.AssetAnalysis), { ssr: false });
const Screener = dynamic(() => import("@/components/Screener").then(mod => mod.Screener), { ssr: false });
const Watchlist = dynamic(() => import("@/components/Watchlist").then(mod => mod.Watchlist), { ssr: false });
const CalendarView = dynamic(() => import("@/components/CalendarView").then(mod => mod.CalendarView), { ssr: false });
const Trending = dynamic(() => import("@/components/Trending").then(mod => mod.Trending), { ssr: false });
const Ideas = dynamic(() => import("@/components/Ideas").then(mod => mod.Ideas), { ssr: false });
const TopInvestors = dynamic(() => import("@/components/TopInvestors").then(mod => mod.TopInvestors), { ssr: false });
const MangoChat = dynamic(() => import("@/components/MangoChat").then(mod => mod.MangoChat), { ssr: false });
const Alerts = dynamic(() => import("@/components/Alerts").then(mod => mod.Alerts), { ssr: false });
const Charting = dynamic(() => import("@/components/Charting").then(mod => mod.Charting), { ssr: false });
const Settings = dynamic(() => import("@/components/Settings").then(mod => mod.Settings), { ssr: false });

const CryptoTerminal = dynamic(() => import("@/components/CryptoTerminal").then(mod => mod.CryptoTerminal), { ssr: false });
const ForexTerminal = dynamic(() => import("@/components/ForexTerminal").then(mod => mod.ForexTerminal), { ssr: false });
const IndicesETFs = dynamic(() => import("@/components/IndicesETFs").then(mod => mod.IndicesETFs), { ssr: false });
const Dividends = dynamic(() => import("@/components/Dividends").then(mod => mod.Dividends), { ssr: false });
const NewsTerminal = dynamic(() => import("@/components/NewsTerminal").then(mod => mod.NewsTerminal), { ssr: false });
const MarketPulse = dynamic(() => import("@/components/MarketPulse").then(mod => mod.MarketPulse), { ssr: false });
const SectorTreemap = dynamic(() => import("@/components/SectorTreemap").then(mod => mod.SectorTreemap), { ssr: false });
const NeuralTerminal = dynamic(() => import("@/components/NeuralTerminal").then(mod => mod.NeuralTerminal), { ssr: false });
const AdvancedAnalysisHub = dynamic(() => import("@/components/AdvancedAnalysisHub").then(mod => mod.AdvancedAnalysisHub), { ssr: false });
const BacktestingDashboard = dynamic(() => import("@/components/BacktestingDashboard").then(mod => mod.BacktestingDashboard), { ssr: false });



export default function Home() {
  const { view, setView, ticker, result } = useView();


  return (
    <main className={`w-full relative ${view === "mangoai" ? "h-full" : "min-h-full"}`}>
      <ErrorBoundary>
        {/* Dynamic View Rendering */}
        {view === "dashboard" && (
          <BentoGrid />
        )}

        {view === "analysis" && ticker && (
          <AssetAnalysis 
            ticker={ticker} 
            data={result || {}} 
            onBack={() => setView("dashboard")} 
          />
        )}

        {view === "screener" && (
          <Screener />
        )}

        {view === "watchlist" && (
          <Watchlist />
        )}

        {view === "calendar" && (
          <CalendarView />
        )}

        {view === "trending" && (
          <Trending />
        )}

        {view === "ideas" && (
          <Ideas />
        )}

        {view === "topinvestors" && (
          <TopInvestors />
        )}

        {view === "mangoai" && (
          <MangoChat />
        )}

        {view === "alerts" && (
          <Alerts />
        )}

        {view === "charting" && (
          <Charting />
        )}

        {view === "settings" && (
          <Settings />
        )}

        {view === "crypto" && (
          <CryptoTerminal />
        )}

        {view === "forex" && (
          <ForexTerminal />
        )}

        {view === "marketpulse" && (
          <MarketPulse />
        )}

        {view === "etfs" && (
          <IndicesETFs />
        )}

        {view === "dividends" && (
          <Dividends />
        )}

        {view === "news" && (
          <NewsTerminal />
        )}

        {view === "treemap" && (
          <SectorTreemap />
        )}

        {view === "neural" && (
          <NeuralTerminal />
        )}

        {view === "advanced_analysis" && (
          <AdvancedAnalysisHub />
        )}

        {view === "backtesting" && (
          <BacktestingDashboard />
        )}
      </ErrorBoundary>
    </main>
  );
}
