"""
Social Sentiment — Reddit, StockTwits, Tiingo News, Fear & Greed
================================================================
All sources fetched in parallel via ThreadPoolExecutor.
Reddit subreddits are also parallelized (8 concurrent requests).
Exponential backoff for Reddit rate-limit (429) responses.
"""

import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import requests

from src.api_clients.tiingo_client import TiingoClient

log = logging.getLogger(__name__)

REDDIT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

BULLISH_KW = {"moon", "rocket", "calls", "buy", "bullish", "rally", "gains",
              "breakout", "squeeze", "rip", "🚀", "long", "accumulate"}
BEARISH_KW = {"puts", "short", "bearish", "dump", "crash", "sell", "drop",
              "red", "fade", "collapse", "drill"}

STOCK_SUBREDDITS = [
    "wallstreetbets",
    "stocks",
    "investing",
    "StockMarket",
    "options",
    "pennystocks",
    "Daytrading",
    "ValueInvesting",
]

GENERIC_PATTERNS = [
    r"daily discussion",
    r"megathread",
    r"daily thread",
    r"what are your moves",
    r"weekend discussion",
]


# ── Reddit ────────────────────────────────────────────────────────────────────

def _search_one_subreddit(subreddit: str, symbol: str) -> List[dict]:
    """Search a single subreddit with retry on 429."""
    url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {
        "q": f"${symbol} OR {symbol}",
        "restrict_sr": "on",
        "sort": "new",
        "limit": 100,
        "t": "week",
    }
    for attempt in range(3):
        try:
            resp = requests.get(
                url, headers=REDDIT_HEADERS, params=params, timeout=10
            )
            if resp.status_code == 200:
                children = resp.json().get("data", {}).get("children", [])
                return [c.get("data", {}) for c in children]
            if resp.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            return []
        except requests.exceptions.Timeout:
            return []
        except Exception:
            return []
    return []


def _is_relevant(post: dict, symbol: str) -> bool:
    title = post.get("title", "").lower()
    selftext = post.get("selftext", "").lower()
    sym_lo = symbol.lower()
    if any(re.search(p, title) for p in GENERIC_PATTERNS):
        return False
    return (
        f"${sym_lo}" in title
        or f" {sym_lo} " in f" {title} "
        or f"${sym_lo}" in selftext
    )


def _post_sentiment(post: dict) -> float:
    title = (post.get("title", "") + " " + post.get("selftext", "")).lower()
    bull = sum(1 for kw in BULLISH_KW if kw in title)
    bear = sum(1 for kw in BEARISH_KW if kw in title)
    base = 60.0 if post.get("score", 0) >= 0 else 40.0
    if bull > bear:
        base += min(15, bull * 5)
    elif bear > bull:
        base -= min(15, bear * 5)
    return max(0.0, min(100.0, base))


def _weighted_sentiment(posts: List[dict], symbol: str) -> float:
    if not posts:
        return 50.0
    total_s, total_w = 0.0, 0.0
    for p in posts:
        w = max(1, p.get("score", 0) + p.get("num_comments", 0))
        total_s += _post_sentiment(p) * w
        total_w += w
    return round(total_s / total_w, 1) if total_w else 50.0


def _is_recent(ts: float, hours: int = 24) -> bool:
    return bool(ts) and datetime.fromtimestamp(ts) > datetime.now() - timedelta(hours=hours)


def _buzz_level(n24: int) -> str:
    if n24 > 100: return "EXTREMO"
    if n24 > 50:  return "ALTO"
    if n24 > 20:  return "MODERADO"
    if n24 > 5:   return "BAJO"
    return "MÍNIMO"


def analyze_reddit_wsb(symbol: str) -> Dict:
    """Fetch all subreddits in parallel, aggregate mentions & sentiment."""
    all_posts: List[dict] = []
    subreddit_counts: Dict[str, int] = {}

    with ThreadPoolExecutor(max_workers=8) as ex:
        future_map = {
            ex.submit(_search_one_subreddit, sr, symbol): sr
            for sr in STOCK_SUBREDDITS
        }
        for future in as_completed(future_map, timeout=15):
            sr = future_map[future]
            try:
                posts = future.result() or []
                if posts:
                    all_posts.extend(posts)
                    subreddit_counts[sr] = len(posts)
            except Exception:
                pass

    relevant = [p for p in all_posts if _is_relevant(p, symbol)]
    mentions_24h = sum(1 for p in relevant if _is_recent(p.get("created_utc", 0), 24))
    mentions_7d  = len(relevant)
    sentiment    = _weighted_sentiment(relevant, symbol)

    top_posts = sorted(relevant, key=lambda x: x.get("score", 0), reverse=True)[:10]

    key_phrases = []
    phrase_list = [
        "buy the dip", "short squeeze", "breakout", "resistance",
        "support", "earnings play", "gamma squeeze", "all in",
    ]
    for p in top_posts[:20]:
        title = p.get("title", "").lower()
        for ph in phrase_list:
            if ph in title and ph not in key_phrases:
                key_phrases.append(ph)

    return {
        "mentions_24h": mentions_24h,
        "mentions_7d": mentions_7d,
        "sentiment_score": sentiment,
        "sentiment_label": _label(sentiment),
        "top_posts": [
            {
                "title": p.get("title", ""),
                "score": p.get("score", 0),
                "comments": p.get("num_comments", 0),
                "url": f"https://reddit.com{p.get('permalink', '')}",
                "created": datetime.fromtimestamp(p.get("created_utc", 0)).strftime("%Y-%m-%d %H:%M")
                           if p.get("created_utc") else "",
                "subreddit": p.get("subreddit", ""),
            }
            for p in top_posts
        ],
        "trending": mentions_24h > 50 or (mentions_24h > 10 and mentions_7d > 100),
        "buzz_level": _buzz_level(mentions_24h),
        "key_phrases": key_phrases,
        "subreddit_breakdown": subreddit_counts,
        "error": None,
    }


# ── StockTwits ────────────────────────────────────────────────────────────────

def get_stocktwits_sentiment(symbol: str) -> Dict:
    try:
        url = f"https://api.stocktwits.com/api/2/streams/symbol/{symbol}.json"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            msgs = resp.json().get("messages", [])
            bull = sum(1 for m in msgs
                       if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bullish")
            bear = sum(1 for m in msgs
                       if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bearish")
            total = bull + bear or 1
            pct   = bull / total * 100
            return {
                "messages_count": len(msgs),
                "bullish": bull,
                "bearish": bear,
                "sentiment_pct": round(pct, 1),
                "error": None,
            }
        return {"error": f"HTTP {resp.status_code}", "sentiment_pct": 50}
    except Exception as e:
        return {"error": str(e), "sentiment_pct": 50}


# ── Tiingo News Sentiment ─────────────────────────────────────────────────────

def get_tiingo_news_sentiment(symbol: str) -> Dict:
    try:
        api_key = os.getenv("TIINGO_API", "")
        if not api_key:
            return {"error": "No API key", "sentiment_score": 50}

        with TiingoClient(api_key) as client:
            news = client.get_news(tickers=[symbol], limit=30)

        if not news:
            return {"total": 0, "sentiment_score": 50, "label": "NEUTRAL", "error": None}

        sentiments = [
            n.get("sentiment", {}).get("sentimentScore", 0)
            for n in news
            if n.get("sentiment") and n["sentiment"].get("sentimentScore") is not None
        ]
        avg = (sum(sentiments) / len(sentiments)) if sentiments else 0
        score_100 = round((avg + 1) * 50, 1)   # map -1…1 → 0…100

        return {
            "total": len(news),
            "sentiment_score": score_100,
            "label": _label(score_100),
            "articles": news[:5],
            "error": None,
        }
    except Exception as e:
        return {"error": str(e), "sentiment_score": 50}


# ── Fear & Greed ──────────────────────────────────────────────────────────────

def get_fear_greed_index() -> Dict:
    try:
        resp = requests.get(
            "https://api.alternative.me/fng/?limit=1",
            timeout=8
        )
        if resp.status_code == 200:
            val = int(resp.json()["data"][0]["value"])
            return {
                "value": val,
                "label": "CODICIA" if val > 50 else "MIEDO",
                "error": None,
            }
        return {"error": f"HTTP {resp.status_code}", "value": 50}
    except Exception as e:
        return {"error": str(e), "value": 50}


# ── Helper ────────────────────────────────────────────────────────────────────

def _label(score: float) -> str:
    if score >= 65: return "ALCISTA"
    if score <= 35: return "BAJISTA"
    return "NEUTRAL"


# ── Public API ────────────────────────────────────────────────────────────────

class SocialSentimentAnalyzer:
    """Public class for backwards-compat with master_report.py."""

    def __init__(self, tiingo_api_key: str = ""):
        self.tiingo_api_key = tiingo_api_key or os.getenv("TIINGO_API", "")

    def analyze_reddit_wsb(self, symbol: str) -> Dict:
        return analyze_reddit_wsb(symbol)

    def get_stocktwits_sentiment(self, symbol: str) -> Dict:
        return get_stocktwits_sentiment(symbol)

    def get_tiingo_news_sentiment(self, symbol: str) -> Dict:
        return get_tiingo_news_sentiment(symbol)

    def get_fear_greed_index(self) -> Dict:
        return get_fear_greed_index()

    @staticmethod
    def _sentiment_to_label(score: float) -> str:
        return _label(score)


def analyze_social_sentiment(symbol: str) -> Dict:
    """Run all 4 sentiment sources in parallel and combine."""
    with ThreadPoolExecutor(max_workers=4) as ex:
        f_reddit   = ex.submit(analyze_reddit_wsb, symbol)
        f_twits    = ex.submit(get_stocktwits_sentiment, symbol)
        f_tiingo   = ex.submit(get_tiingo_news_sentiment, symbol)
        f_fg       = ex.submit(get_fear_greed_index)

        reddit   = f_reddit.result(timeout=20)
        twits    = f_twits.result(timeout=15)
        tiingo   = f_tiingo.result(timeout=15)
        fg       = f_fg.result(timeout=10)

    # Weighted combination
    scores, weights = [], []
    if not reddit.get("error") and reddit.get("mentions_7d", 0) > 0:
        scores.append(reddit["sentiment_score"]); weights.append(0.20)
    if not twits.get("error") and twits.get("messages_count", 0) > 0:
        scores.append(twits["sentiment_pct"]); weights.append(0.20)
    if not tiingo.get("error"):
        scores.append(tiingo["sentiment_score"]); weights.append(0.50)
    if not fg.get("error"):
        scores.append(float(fg["value"])); weights.append(0.10)

    if scores:
        total_w  = sum(weights)
        combined = round(sum(s * w for s, w in zip(scores, weights)) / total_w, 1)
    else:
        combined = 50.0

    return {
        "symbol":           symbol,
        "reddit":           reddit,
        "stocktwits":       twits,
        "tiingo_news":      tiingo,
        "fear_greed":       fg,
        "combined_sentiment": combined,
        "combined_label":   _label(combined),
        "timestamp":        datetime.now().isoformat(),
    }
