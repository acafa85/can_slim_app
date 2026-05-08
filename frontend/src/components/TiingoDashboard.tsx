"use client";

import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import {
  Search,
  Newspaper,
  BarChart3,
  Activity,
  AlertCircle,
  Loader2,
  Zap,
  Clock,
  ChevronRight,
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface ScreenerRow {
  ticker: string;
  name: string;
  sector: string;
  price: number;
  change_percent: number;
  volume: number;
}

interface NewsItem {
  title: string;
  description: string;
  url: string;
  publishedDate: string;
  source: string;
  tickers: string[];
  sentiment: {
    sentimentScore: number;
    sentimentLabel: string;
  } | null;
}

interface SearchResult {
  ticker: string;
  name: string;
  assetType: string;
  exchange: string;
  permaTicker: string;
}

interface IdentityResult {
  identity: {
    ticker: string;
    name: string;
    assetType: string;
    isActive: boolean;
    permaTicker: string;
    openFIGI: string;
  };
}

export function TiingoDashboard() {
  const { setView, setTicker } = useView();
  const { t, language } = useLanguage();
  const { showToast } = useToast();
  const [screener, setScreener] = useState<ScreenerRow[]>([]);
  const [news, setNews] = useState<NewsItem[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [loadingScreener, setLoadingScreener] = useState(false);
  const [loadingNews, setLoadingNews] = useState(false);
  const [error, setError] = useState("");

  const fetchScreener = useCallback(async () => {
    setLoadingScreener(true);
    try {
      const res = await axios.get(`${API_URL}/tiingo/screener?max_tickers=20`, { timeout: 30000 });
      setScreener(res.data.data || []);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.detail || "Error cargando screener");
      } else {
        setError("Error cargando screener");
      }
      console.error("Tiingo screener error:", err);
    } finally {
      setLoadingScreener(false);
    }
  }, []);

  const fetchNews = useCallback(async () => {
    setLoadingNews(true);
    try {
      const res = await axios.get(`${API_URL}/tiingo/news?limit=15`, { timeout: 15000 });
      setNews(res.data || []);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.detail || "Error cargando noticias");
      } else {
        setError("Error cargando noticias");
      }
      console.error("Tiingo news error:", err);
    } finally {
      setLoadingNews(false);
    }
  }, []);

  useEffect(() => {
    fetchScreener();
    fetchNews();
  }, [fetchScreener, fetchNews]);

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (searchQuery.length > 1) {
        try {
          const res = await axios.get(`${API_URL}/tiingo/search?query=${encodeURIComponent(searchQuery)}&limit=8`);
          setSearchResults(res.data || []);
        } catch {
          setSearchResults([]);
        }
      } else {
        setSearchResults([]);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const [activeTab, setActiveTab] = useState<"screener" | "identity">("screener");
  const [identifyQuery, setIdentifyQuery] = useState("");
  const [identityResult, setIdentityResult] = useState<IdentityResult | null>(null);
  const [loadingIdentity, setLoadingIdentity] = useState(false);

  const handleAnalyze = (ticker: string) => {
    setTicker(ticker);
    setView("analysis");
  };

  const handleIdentify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!identifyQuery) return;
    setLoadingIdentity(true);
    try {
      const res = await axios.get(`${API_URL}/tiingo/search/identify/${identifyQuery}`);
      setIdentityResult(res.data);
    } catch {
      setError("No se pudo identificar el activo");
    } finally {
      setLoadingIdentity(false);
    }
  };

  return (
    <div className="p-6 space-y-6 animate-in fade-in duration-500">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-black flex items-center gap-2">
            <Zap className="text-mango-accent" size={24} />
            Market Terminal
          </h1>
          <p className="text-mango-secondary text-sm font-medium mt-1">
            Datos institucionales en tiempo real · Fuente primaria
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-2 py-1 rounded-md bg-mango-accent/10 text-mango-accent text-[10px] font-black uppercase tracking-wider border border-mango-accent/20">
            Free Trial
          </span>
          <span className="px-2 py-1 rounded-md bg-mango-darkCard text-[#2D1B06] text-[10px] font-black uppercase tracking-wider">
            Live Data
          </span>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-mango-error/10 border border-mango-error/20 rounded-xl flex items-center gap-3 text-mango-error text-sm font-bold">
          <AlertCircle size={18} /> {error}
        </div>
      )}

      {/* Tab Switcher */}
      <div className="flex items-center gap-1 bg-mango-bg p-1 rounded-xl w-fit border border-mango-border">
        <button 
          onClick={() => setActiveTab("screener")}
          className={`px-4 py-2 rounded-lg text-xs font-black uppercase tracking-wider transition-all ${activeTab === "screener" ? "bg-white text-mango-primary shadow-sm" : "text-mango-secondary hover:text-mango-primary"}`}
        >
          Market Screener
        </button>
        <button 
          onClick={() => setActiveTab("identity")}
          className={`px-4 py-2 rounded-lg text-xs font-black uppercase tracking-wider transition-all ${activeTab === "identity" ? "bg-white text-mango-primary shadow-sm" : "text-mango-secondary hover:text-mango-primary"}`}
        >
          Identity Lab
        </button>
      </div>

      {activeTab === "identity" ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 animate-in slide-in-from-bottom-4 duration-500">
           <div className="bg-white rounded-2xl border border-mango-border shadow-sm p-6">
              <h2 className="text-sm font-black uppercase tracking-wider mb-4 flex items-center gap-2">
                <Search size={16} className="text-mango-accent" />
                Asset Identification Tool
              </h2>
              <p className="text-xs text-mango-secondary mb-6">
                Obtén el PermaTicker y FIGI (Financial Instrument Global Identifier) para asegurar la trazabilidad institucional.
              </p>
              
              <form onSubmit={handleIdentify} className="flex gap-2">
                <input
                  type="text"
                  value={identifyQuery}
                  onChange={(e) => setIdentifyQuery(e.target.value)}
                  placeholder="Ej: AAPL, BTCUSD..."
                  className="flex-1 bg-mango-bg border border-mango-border rounded-xl px-4 py-2 text-sm focus:ring-2 focus:ring-mango-accent outline-none"
                />
                <button 
                  type="submit"
                  disabled={loadingIdentity}
                  className="bg-mango-accent text-mango-primary px-4 py-2 rounded-xl text-xs font-black uppercase hover:brightness-110 disabled:opacity-50"
                >
                  {loadingIdentity ? <Loader2 size={14} className="animate-spin" /> : "Identificar"}
                </button>
              </form>

              {identityResult && (
                <div className="mt-8 space-y-4 animate-in fade-in duration-300">
                  <div className="p-4 bg-mango-bg rounded-2xl border border-mango-border">
                    <div className="flex justify-between items-start mb-4">
                      <div>
                        <h3 className="text-lg font-black text-mango-primary">{identityResult.identity.ticker}</h3>
                        <p className="text-xs text-mango-secondary font-medium">{identityResult.identity.name}</p>
                      </div>
                      <span className="bg-mango-accent/10 text-mango-accent text-[10px] font-black px-2 py-1 rounded border border-mango-accent/20">
                        {identityResult.identity.assetType}
                      </span>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-1">
                        <p className="text-[9px] font-black text-mango-secondary uppercase tracking-widest">PermaTicker</p>
                        <p className="text-sm font-mono font-bold text-mango-primary bg-white px-2 py-1 rounded border border-mango-border/50">
                          {identityResult.identity.permaTicker || "N/A"}
                        </p>
                      </div>
                      <div className="space-y-1">
                        <p className="text-[9px] font-black text-mango-secondary uppercase tracking-widest">Open FIGI</p>
                        <p className="text-sm font-mono font-bold text-mango-primary bg-white px-2 py-1 rounded border border-mango-border/50">
                          {identityResult.identity.openFIGI || "N/A"}
                        </p>
                      </div>
                    </div>

                    <div className="mt-4 pt-4 border-t border-mango-border/50 flex justify-between items-center">
                      <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${identityResult.identity.isActive ? 'bg-mango-success' : 'bg-mango-error'}`}></div>
                        <span className="text-[10px] font-bold text-mango-secondary uppercase">
                          {identityResult.identity.isActive ? 'Activo' : 'Delistado'}
                        </span>
                      </div>
                      <p className="text-[9px] text-mango-secondary italic">Source: Tiingo Global Search</p>
                    </div>
                  </div>
                  
                  <button 
                    onClick={() => handleAnalyze(identityResult.identity.ticker)}
                    className="w-full py-3 bg-mango-darkCard text-[#2D1B06] rounded-xl text-xs font-black uppercase hover:bg-mango-accent hover:text-mango-primary transition-all"
                  >
                    Ver Análisis Profundo
                  </button>
                </div>
              )}
           </div>

           <div className="bg-mango-darkCard rounded-2xl border border-mango-dark-border p-6 text-[#2D1B06] overflow-hidden relative">
              <div className="absolute top-0 right-0 p-8 opacity-10">
                <Search size={120} />
              </div>
              <h3 className="text-sm font-black uppercase tracking-wider mb-4">¿Por qué usar FIGI?</h3>
              <div className="space-y-4 relative z-10">
                <p className="text-xs text-[#8889b0] leading-relaxed">
                  A diferencia de los tickers que pueden cambiar durante una fusión o cambio de nombre, el <span className="text-mango-accent font-bold">FIGI</span> es un identificador global único y persistente.
                </p>
                <p className="text-xs text-[#8889b0] leading-relaxed">
                  El <span className="text-mango-accent font-bold">PermaTicker</span> de Tiingo asegura que tus datos históricos se mantengan íntegros incluso si la empresa cambia su símbolo en la bolsa.
                </p>
                <div className="pt-4 flex items-center gap-4">
                  <div className="flex flex-col">
                    <span className="text-[10px] font-black text-mango-accent">ESTÁNDAR</span>
                    <span className="text-xs font-bold">Bloomberg/FIGI</span>
                  </div>
                  <div className="h-8 w-px bg-[rgba(255,140,0,0.12)]"></div>
                  <div className="flex flex-col">
                    <span className="text-[10px] font-black text-mango-accent">MAPPING</span>
                    <span className="text-xs font-bold">Multi-Exchange</span>
                  </div>
                </div>
              </div>
           </div>
        </div>
      ) : (
        <div className="space-y-6 animate-in fade-in duration-500">
          {/* Search + Quick Quote */}
          <div className="bg-white rounded-2xl border border-mango-border shadow-sm p-5">
            <div className="relative max-w-md">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 text-mango-secondary/60" size={16} />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Buscar ticker, ETF o crypto..."
                className="w-full bg-white border border-mango-border rounded-xl py-2.5 pl-10 pr-4 text-sm focus:ring-2 focus:ring-mango-accent focus:border-mango-accent outline-none transition-all placeholder:text-mango-secondary/60"
              />
              {searchResults.length > 0 && (
                <div className="absolute top-full left-0 right-0 mt-2 bg-white rounded-xl shadow-xl border border-mango-border z-50 overflow-hidden">
                  {searchResults.map((s: SearchResult) => (
                    <div
                      key={s.ticker}
                      onClick={() => handleAnalyze(s.ticker)}
                      className="flex items-center justify-between px-4 py-3 hover:bg-mango-bg cursor-pointer transition-colors border-b border-mango-border/50 last:border-0"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-mango-bg flex items-center justify-center text-[10px] font-black text-mango-secondary border border-mango-border">
                          {s.ticker.substring(0, 2)}
                        </div>
                        <div>
                          <p className="font-bold text-sm text-mango-primary">{s.ticker}</p>
                          <p className="text-[11px] text-mango-secondary">{s.name}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        {s.permaTicker && <span className="text-[8px] font-mono text-mango-secondary/60">ID: {s.permaTicker}</span>}
                        <span className="text-[10px] font-black uppercase bg-mango-bg px-1.5 py-0.5 rounded text-mango-secondary">{s.exchange}</span>
                        <span className="text-[10px] font-black uppercase bg-mango-accent/10 text-mango-accent px-1.5 py-0.5 rounded">{s.assetType}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Screener */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-mango-border shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-mango-border flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BarChart3 size={16} className="text-mango-accent" />
              <h2 className="text-sm font-black uppercase tracking-wider">Market Screener</h2>
            </div>
            <button onClick={fetchScreener} className="text-mango-secondary hover:text-mango-accent transition-colors">
              <Activity size={16} />
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-mango-bg/50 text-[10px] uppercase tracking-wider text-mango-secondary font-black">
                  <th className="px-4 py-3 text-left">Ticker</th>
                  <th className="px-4 py-3 text-left">Nombre</th>
                  <th className="px-4 py-3 text-left">Sector</th>
                  <th className="px-4 py-3 text-right">Precio</th>
                  <th className="px-4 py-3 text-right">Cambio %</th>
                  <th className="px-4 py-3 text-right">Volumen</th>
                  <th className="px-4 py-3"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-mango-border/50">
                {loadingScreener && screener.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center">
                      <Loader2 size={20} className="animate-spin mx-auto text-mango-accent" />
                    </td>
                  </tr>
                ) : (
                  screener.map((row) => (
                    <tr key={row.ticker} className="hover:bg-mango-bg/40 transition-colors">
                      <td className="px-4 py-3 font-bold text-mango-primary">{row.ticker}</td>
                      <td className="px-4 py-3 text-mango-secondary">{row.name}</td>
                      <td className="px-4 py-3 text-mango-secondary text-xs">{row.sector}</td>
                      <td className="px-4 py-3 text-right font-bold">${row.price?.toFixed(2) ?? '0.00'}</td>
                      <td className="px-4 py-3 text-right">
                        <span className={`font-bold text-xs ${(row.change_percent ?? 0) >= 0 ? "text-mango-success" : "text-mango-error"}`}>
                          {(row.change_percent ?? 0) >= 0 ? "+" : ""}{row.change_percent?.toFixed(2) ?? '0.00'}%
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right text-mango-secondary text-xs">{row.volume.toLocaleString()}</td>
                      <td className="px-4 py-3">
                        <button
                          onClick={() => handleAnalyze(row.ticker)}
                          className="text-mango-accent hover:underline text-[11px] font-bold"
                        >
                          Analizar
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* News */}
        <div className="bg-white rounded-2xl border border-mango-border shadow-sm overflow-hidden flex flex-col h-full">
          <div className="px-5 py-4 border-b border-mango-border flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Newspaper size={16} className="text-mango-accent" />
              <h2 className="text-sm font-black uppercase tracking-wider">News Feed</h2>
            </div>
            <button onClick={fetchNews} className="text-mango-secondary hover:text-mango-accent transition-colors">
              <Clock size={14} />
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-4 space-y-3 max-h-[500px]">
            {loadingNews && news.length === 0 ? (
              <div className="py-8 text-center">
                <Loader2 size={20} className="animate-spin mx-auto text-mango-accent" />
              </div>
            ) : (
              news.map((item, idx) => (
                <a
                  key={idx}
                  href={item.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block p-3 rounded-xl border border-mango-border/60 hover:border-mango-accent/40 hover:bg-mango-bg/40 transition-all group"
                >
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-xs font-bold text-mango-primary group-hover:text-mango-accent transition-colors line-clamp-2">
                      {item.title} {language !== 'en' && <span className="text-[10px] font-medium text-mango-secondary ml-1">(EN)</span>}
                    </h3>
                    <ChevronRight size={14} className="text-mango-secondary flex-shrink-0 mt-0.5" />
                  </div>
                  <p className="text-[11px] text-mango-secondary mt-1 line-clamp-2">{item.description}</p>
                  <div className="flex items-center gap-2 mt-2">
                    <span className="text-[10px] font-black uppercase bg-mango-darkCard text-[#2D1B06] px-1.5 py-0.5 rounded">{item.source}</span>
                    {item.tickers?.slice(0, 3).map((t) => (
                      <span key={t} className="text-[10px] font-bold text-mango-accent">{t}</span>
                    ))}
                  </div>
                </a>
              ))
            )}
          </div>
        </div>
          </div>
        </div>
      )}

      {/* Bottom CTA */}
      <div className="bg-gradient-to-r from-mango-darkCard to-[#FFF8F0] rounded-2xl p-6 flex items-center justify-between border border-mango-dark-border">
        <div>
          <h3 className="text-[#2D1B06] font-black text-sm uppercase tracking-wider">Potencia tu análisis</h3>
          <p className="text-[#8889b0] text-xs mt-1">Datos intradía, indicadores técnicos avanzados y más en camino.</p>
        </div>
        <button
          onClick={() => showToast("info", t('toast_feature_dev'))}
          className="bg-mango-accent text-mango-primary px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider hover:brightness-110 transition-all"
        >
          Próximamente
        </button>
      </div>
    </div>
  );
}
