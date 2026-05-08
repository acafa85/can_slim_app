"use client";

import React, { useState, useEffect, useMemo } from "react";
import axios from "axios";
import {
  Newspaper, Search, ExternalLink, Clock, TrendingUp, TrendingDown,
  Minus, Loader2, ArrowUpRight, Radio, Bookmark, BookmarkCheck
} from "lucide-react";
import { useView } from "@/context/ViewContext";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface NewsItem {
  title: string;
  description: string;
  url: string;
  publishedDate: string;
  source: string;
  tickers: string[];
  tags: string[];
  sentiment: {
    sentimentScore?: number;
    sentimentWord?: string;
  };
}

const CATEGORIES = [
  { id: "all", label: "All Stories", keywords: null },
  { id: "markets", label: "Markets", keywords: ["market", "fed", "rate", "rates", "economy", "gdp", "inflation", "recession", "fomc", "powell"] },
  { id: "earnings", label: "Earnings", keywords: ["earnings", "revenue", "profit", "eps", "quarterly", "beat", "miss", "guidance"] },
  { id: "crypto", label: "Crypto", keywords: ["crypto", "bitcoin", "ethereum", "blockchain", "btc", "eth", "cryptocurrency"] },
  { id: "tech", label: "Tech", keywords: ["tech", "technology", "ai", "artificial intelligence", "chip", "semiconductor", "software", "cloud"] },
  { id: "ma", label: "M&A", keywords: ["merger", "acquisition", "deal", "buyout", "takeover", "acquire"] },
];

function timeAgo(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = Math.floor((now.getTime() - date.getTime()) / 1000);
  if (diff < 60) return "Just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

function getSentiment(score?: number) {
  if (score == null) return { label: "Neutral", color: "#8B6914", Icon: Minus };
  if (score > 0.05) return { label: "Bullish", color: "#FF8C00", Icon: TrendingUp };
  if (score < -0.05) return { label: "Bearish", color: "#f43f5e", Icon: TrendingDown };
  return { label: "Neutral", color: "#8B6914", Icon: Minus };
}

// ─── NEWS CARD ──────────────────────────────────────────────────────
const NewsCard = React.memo(function NewsCard({
  item, onTickerClick, isBookmarked, onToggleBookmark, language
}: {
  item: NewsItem;
  onTickerClick: (t: string) => void;
  isBookmarked: boolean;
  onToggleBookmark: () => void;
  language: string;
}) {
  const sent = getSentiment(item.sentiment?.sentimentScore);
  const SentIcon = sent.Icon;

  return (
    <a
      href={item.url}
      target="_blank"
      rel="noopener noreferrer"
      className="group relative bg-[#FFF8F0] rounded-3xl border border-[#FF8C00]/10 p-6 hover:border-[#FF8C00]/20 hover:shadow-2xl hover:shadow-black/40 transition-all duration-300 flex flex-col gap-4"
    >
      {/* Top bar */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-black uppercase tracking-widest text-[#2D1B06] bg-[#FF8C00]/8 px-2 py-1 rounded-lg border border-[#FF8C00]/10">
            {item.source}
          </span>
          {item.tags?.slice(0, 1).map(tag => (
            <span key={tag} className="text-[9px] font-bold text-mango-secondary bg-[#FF8C00]/5 px-2 py-1 rounded-lg uppercase tracking-wider">
              {tag}
            </span>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <span className="flex items-center gap-1 text-[10px] font-black px-2 py-1 rounded-lg bg-[#FF8C00]/5" style={{ color: sent.color }}>
            <SentIcon size={11} /> {sent.label}
          </span>
          <span className="text-[10px] text-mango-secondary flex items-center gap-1 font-bold">
            <Clock size={10} /> {timeAgo(item.publishedDate)}
          </span>
        </div>
      </div>

      {/* Title & desc */}
      <div className="flex-1">
        <h3 className="text-[15px] font-black text-[#2D1B06] leading-snug group-hover:text-mango-accent transition-colors mb-2">
          {item.title} {language !== 'en' && <span className="text-[10px] font-medium text-mango-secondary ml-1">(EN)</span>}
        </h3>
        <p className="text-xs text-[#8B6914] leading-relaxed line-clamp-3">
          {item.description}
        </p>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-4 border-t border-[#FF8C00]/10">
        <div className="flex flex-wrap gap-1.5">
          {item.tickers?.slice(0, 5).map(t => (
            <button
              key={t}
              onClick={(e) => { e.preventDefault(); e.stopPropagation(); onTickerClick(t); }}
              className="text-[9px] font-black px-2 py-1 rounded-lg bg-[#FF8C00]/5 text-mango-secondary hover:bg-mango-accent hover:text-[#2D1B06] transition-all uppercase tracking-wide"
            >
              {t}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={(e) => { e.preventDefault(); e.stopPropagation(); onToggleBookmark(); }}
            className={`p-1.5 rounded-lg transition-all ${isBookmarked ? "text-mango-accent bg-mango-accent/10" : "text-mango-secondary hover:text-[#2D1B06] hover:bg-[#FF8C00]/5"}`}
            title={isBookmarked ? "Saved" : "Save article"}
          >
            {isBookmarked ? <BookmarkCheck size={14} /> : <Bookmark size={14} />}
          </button>
          <ExternalLink size={14} className="text-mango-secondary group-hover:text-[#2D1B06] transition-colors" />
        </div>
      </div>
    </a>
  );
});

// ─── FEATURED CARD (first item) ─────────────────────────────────────
const FeaturedCard = React.memo(function FeaturedCard({
  item, onTickerClick, isBookmarked, onToggleBookmark, language
}: {
  item: NewsItem;
  onTickerClick: (t: string) => void;
  isBookmarked: boolean;
  onToggleBookmark: () => void;
  language: string;
}) {
  const sent = getSentiment(item.sentiment?.sentimentScore);
  const SentIcon = sent.Icon;

  return (
    <a
      href={item.url}
      target="_blank"
      rel="noopener noreferrer"
      className="group relative col-span-1 lg:col-span-2 bg-gradient-to-br from-[#FFF8F0] to-[#FFF8F0] rounded-3xl border border-[#FF8C00]/10 p-8 hover:border-mango-accent/30 hover:shadow-2xl hover:shadow-mango-accent/10 transition-all duration-500 flex flex-col gap-5 overflow-hidden"
    >
      {/* Ambient glow */}
      <div className="absolute -top-20 -right-20 w-60 h-60 bg-mango-accent/5 rounded-full blur-[100px] pointer-events-none group-hover:bg-mango-accent/10 transition-all" />

      <div className="relative z-10 flex flex-col h-full">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-widest text-mango-accent bg-mango-accent/10 px-2.5 py-1 rounded-lg border border-mango-accent/20">
              <Radio size={10} /> Breaking
            </span>
            <span className="text-[10px] font-black uppercase tracking-widest text-[#2D1B06] bg-[#FF8C00]/8 px-2 py-1 rounded-lg">
              {item.source}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="flex items-center gap-1 text-[10px] font-black px-2 py-1 rounded-lg bg-[#FF8C00]/5" style={{ color: sent.color }}>
              <SentIcon size={11} /> {sent.label}
            </span>
            <span className="text-[10px] text-mango-secondary font-bold flex items-center gap-1">
              <Clock size={10} /> {timeAgo(item.publishedDate)}
            </span>
          </div>
        </div>

        <h2 className="text-xl md:text-2xl font-black text-[#2D1B06] leading-tight group-hover:text-mango-accent transition-colors mb-3">
          {item.title} {language !== 'en' && <span className="text-xs font-medium text-mango-secondary ml-1">(EN)</span>}
        </h2>
        <p className="text-sm text-[#8B6914] leading-relaxed mb-5 max-w-3xl">
          {item.description}
        </p>

        <div className="mt-auto flex items-center justify-between pt-5 border-t border-[#FF8C00]/10">
          <div className="flex flex-wrap gap-2">
            {item.tickers?.slice(0, 6).map(t => (
              <button
                key={t}
                onClick={(e) => { e.preventDefault(); e.stopPropagation(); onTickerClick(t); }}
                className="text-[10px] font-black px-3 py-1.5 rounded-xl bg-[#FF8C00]/5 text-mango-secondary hover:bg-mango-accent hover:text-[#2D1B06] transition-all uppercase tracking-wide"
              >
                {t}
              </button>
            ))}
            {item.tags?.slice(0, 3).map(tag => (
              <span key={tag} className="text-[9px] font-bold px-2 py-1 rounded-lg bg-[#FF8C00]/5 text-[#8B6914] uppercase tracking-wider">
                #{tag}
              </span>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={(e) => { e.preventDefault(); e.stopPropagation(); onToggleBookmark(); }}
              className={`p-2 rounded-xl transition-all ${isBookmarked ? "text-mango-accent bg-mango-accent/10" : "text-mango-secondary hover:text-[#2D1B06] hover:bg-[#FF8C00]/5"}`}
            >
              {isBookmarked ? <BookmarkCheck size={16} /> : <Bookmark size={16} />}
            </button>
            <span className="flex items-center gap-1 text-xs font-black text-[#2D1B06] group-hover:text-mango-accent transition-colors">
              Read Article <ArrowUpRight size={14} className="group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
            </span>
          </div>
        </div>
      </div>
    </a>
  );
});

// ─── MAIN COMPONENT ─────────────────────────────────────────────────
export function NewsFeed() {
  const { handleSearch } = useView();
  const { showToast } = useToast();
  const { t, language } = useLanguage();

  const [news, setNews] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState("all");
  const [bookmarks, setBookmarks] = useState<Set<string>>(new Set());

  // Load bookmarks
  useEffect(() => {
    try {
      const raw = localStorage.getItem("mango_news_bookmarks");
      if (raw) setBookmarks(new Set(JSON.parse(raw)));
    } catch { /* ignore */ }
  }, []);

  const saveBookmarks = (next: Set<string>) => {
    setBookmarks(next);
    localStorage.setItem("mango_news_bookmarks", JSON.stringify([...next]));
  };

  const toggleBookmark = (url: string) => {
    const next = new Set(bookmarks);
    if (next.has(url)) {
      next.delete(url);
      showToast("info", t('toast_article_removed'));
    } else {
      next.add(url);
      showToast("success", t('toast_article_saved'));
    }
    saveBookmarks(next);
  };

  // Fetch news
  useEffect(() => {
    fetchNews();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchNews = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_URL}/tiingo/news?limit=50`);
      setNews(res.data || []);
    } catch (err) {
      console.error("Error fetching news:", err);
      showToast("error", t('toast_news_load_error'));
    } finally {
      setLoading(false);
    }
  };

  // Filtered news
  const filteredNews = useMemo(() => {
    let result = [...news];

    if (activeCategory !== "all") {
      const cat = CATEGORIES.find(c => c.id === activeCategory);
      if (cat?.keywords) {
        result = result.filter(n => {
          const text = `${n.title} ${n.description} ${n.tags?.join(" ") || ""}`.toLowerCase();
          return cat.keywords!.some(k => text.includes(k));
        });
      }
    }

    if (search.trim()) {
      const q = search.toLowerCase();
      result = result.filter(n =>
        n.title.toLowerCase().includes(q) ||
        n.description.toLowerCase().includes(q) ||
        n.source.toLowerCase().includes(q) ||
        n.tickers?.some(t => t.toLowerCase().includes(q))
      );
    }

    return result;
  }, [news, activeCategory, search]);

  const featured = filteredNews[0];
  const rest = filteredNews.slice(1);

  return (
    <div className="p-4 md:p-8 bg-[#FFFAF5] min-h-screen flex flex-col gap-8 animate-in fade-in duration-700 pb-10">
      {/* ═══ HERO ═══════════════════════════════════════════════════════ */}
      <div className="relative overflow-hidden rounded-[2.5rem] border border-[#FF8C00]/10 bg-gradient-to-br from-[#FFF8F0] to-[#FFF3E0] p-8 md:p-12">
        <div className="absolute top-0 right-0 w-96 h-96 bg-mango-accent/5 rounded-full blur-[120px] pointer-events-none" />
        <div className="relative z-10 max-w-2xl">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-3 rounded-2xl bg-mango-accent/10 border border-mango-accent/20 shadow-[0_0_20px_rgba(255,140,0,0.1)]">
              <Newspaper className="text-mango-accent" size={24} />
            </div>
            <span className="text-[10px] font-black text-mango-success uppercase tracking-[0.3em]">Intelligence Feed</span>
          </div>
          <h1 className="text-3xl md:text-5xl font-black tracking-tighter text-[#2D1B06] mb-3">
            News Terminal
          </h1>
          <p className="text-[#8B6914] text-sm md:text-base font-medium leading-relaxed">
            Market-moving headlines, sentiment analysis, and institutional news flow in real time. Filter by theme, ticker, or source.
          </p>
        </div>
      </div>

      {/* ═══ TOOLBAR ════════════════════════════════════════════════════ */}
      <div className="flex flex-col lg:flex-row gap-3">
        <div className="relative flex-1 max-w-lg">
          <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-mango-secondary" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search headlines, tickers, sources..."
            className="w-full bg-[#FFF8F0] border border-[#FF8C00]/15 rounded-2xl pl-11 pr-4 py-3.5 text-sm text-[#2D1B06] placeholder:text-mango-secondary/50 focus:outline-none focus:border-mango-accent/30 focus:ring-1 focus:ring-mango-accent/10 transition-all"
          />
        </div>
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 hide-scrollbar">
          {CATEGORIES.map(cat => (
            <button
              key={cat.id}
              onClick={() => setActiveCategory(cat.id)}
              className={`shrink-0 px-4 py-2.5 rounded-xl text-[11px] font-black uppercase tracking-wider transition-all border ${
                activeCategory === cat.id
                  ? "bg-white text-mango-primary border-white shadow-lg"
                  : "bg-transparent text-[#8B6914] border-[#FF8C00]/10 hover:border-[#FF8C00]/20 hover:text-[#2D1B06]"
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>
      </div>

      {/* ═══ NEWS GRID ══════════════════════════════════════════════════ */}
      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 gap-3">
          <Loader2 size={32} className="animate-spin text-mango-accent" />
          <p className="text-[10px] font-black text-mango-secondary uppercase tracking-widest">Fetching intelligence feed...</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Featured */}
          {featured && (
            <FeaturedCard
              item={featured}
              onTickerClick={handleSearch}
              isBookmarked={bookmarks.has(featured.url)}
              onToggleBookmark={() => toggleBookmark(featured.url)}
              language={language}
            />
          )}

          {/* Rest */}
          {rest.map((item, idx) => (
            <NewsCard
              key={`${item.url}-${idx}`}
              item={item}
              onTickerClick={handleSearch}
              isBookmarked={bookmarks.has(item.url)}
              onToggleBookmark={() => toggleBookmark(item.url)}
              language={language}
            />
          ))}
        </div>
      )}

      {!loading && filteredNews.length === 0 && (
        <div className="text-center py-20">
          <Newspaper size={40} className="mx-auto text-[#2D1B06]/10 mb-4" />
          <p className="text-mango-secondary font-bold">No se encontraron noticias</p>
          <p className="text-mango-secondary text-sm">Probá con otros filtros o búsqueda</p>
        </div>
      )}
    </div>
  );
}
