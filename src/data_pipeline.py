"""Tiingo-only data collection pipeline for CAN SLIM analysis.

100% Tiingo API — no Yahoo Finance, no Finnhub, no Alpha Vantage, no SEC, no FMP.
Technical indicators are computed locally from Tiingo price history.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable
import logging
import os

from src.api_clients.tiingo_client import TiingoClient
from src.analysis.indicators import compute_indicators_locally
import config

logger = logging.getLogger(__name__)

class DataPipeline:
    """Tiingo-only data collection pipeline (OPTIMIZED FOR TIINGO PRO).

    All financial data comes from Tiingo. Technical indicators are computed
    locally via pandas/ta-lib.
    """

    def __init__(self, max_workers: int = 5):
        self.tiingo_key = os.getenv("TIINGO_API", "")
        if not self.tiingo_key:
            raise RuntimeError("TIINGO_API key is required.")
        self.tiingo = TiingoClient(self.tiingo_key)
        self.max_workers = max_workers

    # ------------------------------------------------------------------
    # Public API (kept compatible with rest of app)
    # ------------------------------------------------------------------

    def fetch_single_ticker(self, symbol: str, enrich_social: bool = False) -> dict:
        """Fetches ALL data for a single ticker from Tiingo in parallel.

        Args:
            symbol: Ticker symbol.
            enrich_social: If True, also fetch social sentiment (adds ~5-10s but provides
                           Reddit/StockTwits/Fear&Greed data for master report).
        """
        symbol = symbol.strip().upper()

        tasks: dict[str, tuple] = {
            "tiingo_bundle": (self._fetch_tiingo_bundle, symbol),
            "tiingo_news":   (self._fetch_tiingo_news, symbol),
            "peers":         (self._fetch_peers_data, symbol),
        }
        if enrich_social:
            tasks["social_sentiment"] = (self._fetch_social_sentiment, symbol)

        results = {}
        max_w = min(len(tasks), 5)
        with ThreadPoolExecutor(max_workers=max_w) as executor:
            futures: dict = {}
            for source, (fn, sym) in tasks.items():
                futures[executor.submit(fn, sym)] = source
            for future in as_completed(futures, timeout=config.ANALYSIS_TIMEOUT_SECONDS):
                source = futures[future]
                try:
                    results[source] = future.result()
                except Exception as e:
                    logger.warning("Data fetch failed for %s/%s: %s", symbol, source, e)
                    results[source] = {}

        tiingo_data   = results.get("tiingo_bundle", {})
        news_data     = results.get("tiingo_news", {})
        peers_data    = results.get("peers", [])
        social_data   = results.get("social_sentiment", None)

        prices = tiingo_data.get("price_history", [])
        indicators = compute_indicators_locally(prices) if len(prices) >= 30 else {}

        merged = self._merge_data(symbol, tiingo_data, news_data, peers_data, indicators)
        if social_data:
            merged["social_sentiment"] = social_data
        return merged

    def fetch_multiple_tickers(self, symbols: list, progress_callback=None) -> list:
        """Fetches data for multiple tickers with parallelization."""
        total = len(symbols)
        results = []
        with ThreadPoolExecutor(max_workers=min(total, self.max_workers)) as executor:
            futures = {
                executor.submit(self.fetch_single_ticker, sym): sym for sym in symbols
            }
            completed = 0
            for future in as_completed(futures, timeout=config.ANALYSIS_TIMEOUT_SECONDS * total):
                sym = futures[future]
                completed += 1
                try:
                    data = future.result()
                    results.append(data)
                    if progress_callback:
                        progress_callback(completed, total, sym, "OK")
                except Exception as e:
                    logger.error("Pipeline failed for %s: %s", sym, e)
                    results.append({"symbol": sym, "error": str(e)})
                    if progress_callback:
                        progress_callback(completed, total, sym, f"Error: {e}")
        order = {s.strip().upper(): i for i, s in enumerate(symbols)}
        results.sort(key=lambda r: order.get(r.get("symbol", ""), 999))
        return results

    def get_rich_data(self, ticker: str) -> dict:
        """Rich data for LLM context — 100% Tiingo."""
        symbol = ticker.strip().upper()
        bundle = self.tiingo.get_full_bundle(symbol)
        prices = bundle.get("price_history", [])
        latest = prices[-1] if prices else {}
        prev = prices[-2] if len(prices) > 1 else latest
        change_pct = 0
        if prev and prev.get("close"):
            change_pct = ((latest.get("close", 0) - prev.get("close", 0)) / prev["close"]) * 100
        return {
            "symbol": symbol,
            "tiingo": {
                "currentPrice": latest.get("close"),
                "volume": latest.get("volume"),
                "5DayPctChange": round(change_pct, 2) if change_pct else None,
            },
            "financials": {
                "income_quarterly": bundle.get("income_statement_quarterly", []),
                "income_annual": bundle.get("income_statement_annual", []),
                "balance_sheet": bundle.get("balance_sheet", {}),
                "cash_flow": bundle.get("cash_flow_summary", {}),
                "ratios": bundle.get("financial_ratios", []),
            },
        }

    # ------------------------------------------------------------------
    # Tiingo-specific fetch methods
    # ------------------------------------------------------------------

    def _fetch_tiingo_bundle(self, symbol: str) -> dict:
        try:
            return self.tiingo.get_full_bundle(symbol)
        except Exception as e:
            logger.warning("Tiingo bundle failed for %s: %s", symbol, e)
            return {}

    def _fetch_tiingo_news(self, symbol: str) -> dict:
        try:
            # En el plan PRO, ticker-filtered news está habilitado.
            news = self.tiingo.get_news(tickers=[symbol], limit=20)
            return {"news": news}
        except Exception as e:
            logger.warning("Tiingo news failed for %s: %s", symbol, e)
            return {"news": []}

    def _fetch_social_sentiment(self, symbol: str) -> dict:
        """Optional social sentiment enrichment (Reddit + StockTwits + Tiingo News)."""
        try:
            from src.analysis.social_sentiment import analyze_social_sentiment
            return analyze_social_sentiment(symbol)
        except Exception as e:
            logger.debug("Social sentiment failed for %s: %s", symbol, e)
            return {}

    def _fetch_peers_data(self, symbol: str) -> list[dict]:
        peers = []
        try:
            meta = self.tiingo.get_metadata(symbol)
            sector = meta.get("sector", "")
            if sector:
                search_results = self.tiingo.search_tickers(sector, limit=6)
                for item in search_results:
                    peer_ticker = item.get("ticker", "")
                    if peer_ticker and peer_ticker != symbol and item.get("assetType") == "Stock":
                        peers.append({
                            "symbol": peer_ticker,
                            "name": item.get("name", peer_ticker),
                        })
                        if len(peers) >= 4:
                            break
        except Exception as e:
            logger.debug("Peers fetch failed for %s: %s", symbol, e)
        return peers

    # ------------------------------------------------------------------
    # Data merge
    # ------------------------------------------------------------------

    def _merge_data(self, symbol, tiingo_data, news_data, peers_data, indicators):
        merged = dict(tiingo_data) if tiingo_data else {"symbol": symbol}
        merged["symbol"] = symbol
        merged["external_news"] = news_data.get("news", [])
        if indicators:
            merged["technical_indicators"] = indicators
        if peers_data:
            merged["peers"] = peers_data

        merged["data_quality"] = self._assess_data_quality(merged)
        merged["computed_eps_growth"] = self._compute_eps_growth(merged)
        return merged

    def _assess_data_quality(self, data: dict) -> str:
        has_price = bool(data.get("price") and float(data.get("price") or 0) > 0)
        has_history = len(data.get("price_history", [])) >= 30
        has_financials = bool(
            data.get("income_statement_quarterly") or data.get("income_statement_annual")
        )
        if has_price and has_history and has_financials:
            return "full"
        if has_price or has_history:
            return "limited"
        return "minimal"

    def _compute_eps_growth(self, data: dict) -> float:
        quarterly = data.get("income_statement_quarterly", [])
        if len(quarterly) < 5:
            return 0.0
        try:
            eps_current = float(quarterly[0].get("eps", 0) or 0)
            eps_year_ago = float(quarterly[4].get("eps", 0) or 0)
            if eps_year_ago and eps_year_ago != 0:
                return round(((eps_current - eps_year_ago) / abs(eps_year_ago)) * 100, 2)
        except (IndexError, ValueError, TypeError):
            pass
        return 0.0
