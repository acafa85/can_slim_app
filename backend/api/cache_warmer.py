"""Background Cache Warmer — Tiingo-only.

Pre-fetches market data periodically from Tiingo so that
user-facing endpoints serve cached data instantaneously (<50ms).
Uses WebSockets for real-time updates of core symbols.
"""

import asyncio
import logging
import time
import os
import json
from datetime import datetime
from typing import Any, Optional, Tuple
from threading import Lock

from src.api_clients.tiingo_client import TiingoClient, TiingoWSClient
from src.api_clients.dolar_api_client import DolarApiClient

logger = logging.getLogger(__name__)

# ── Thread-safe in-memory store ───────────────────────────────────────────────

_store: dict[str, dict[str, Any]] = {}
_store_lock = Lock()

# ── Warm intervals (seconds) ─────────────────────────────────────────────────

INTERVALS = {
    "market_overview": 300,        # 5 minutos (refresco REST si falla WS)
    "argentina_metrics": 600,      # 10 minutos
    "screener": 1800,              # 30 minutos
    "trending": 600,               # 10 minutos
    "quotes_portfolio": 300,       # 5 minutos
    "tiingo_crypto": 600,          # 10 minutos
}

# Symbols to track via WebSocket for real-time cache
HOT_SYMBOLS = ["SPY", "QQQ", "DIA", "IWM", "AAPL", "MSFT", "NVDA", "TSLA", "GOOGL", "META", "AMZN"]
HOT_CRYPTO = ["btcusd", "ethusd", "solusd"]

# ── Stale threshold (seconds) ─────────────────────────────────────────────────

STALE_THRESHOLD_SECONDS = 1800  # 30 minutes


def get_cached(category: str) -> Optional[dict]:
    with _store_lock:
        entry = _store.get(category)
        if entry is None:
            return None
        return entry.get("data")


def get_cached_age(category: str) -> Optional[float]:
    with _store_lock:
        entry = _store.get(category)
        if entry is None:
            return None
        return time.time() - entry.get("timestamp", 0)


def get_cached_with_age(category: str) -> Tuple[Optional[Any], Optional[float]]:
    """Return (data, age_seconds) for a cached category.

    Returns (None, None) when no cache entry exists.
    """
    with _store_lock:
        entry = _store.get(category)
        if entry is None:
            return None, None
        age = time.time() - entry.get("timestamp", 0)
        return entry.get("data"), age


def get_stale_fallback(category: str) -> Tuple[Optional[Any], Optional[int], bool]:
    """Try to serve stale cached data as a fallback.

    Returns (data, age_seconds_int, is_stale).
    - If data exists and age < STALE_THRESHOLD_SECONDS → returns data with stale=True.
    - If data is too old (>= threshold) or missing → returns (None, None, False).
    """
    data, age = get_cached_with_age(category)
    if data is None or age is None:
        return None, None, False
    if age < STALE_THRESHOLD_SECONDS:
        return data, int(age), True
    return None, None, False


def build_stale_response(data: Any, age_seconds: int) -> dict:
    """Wrap data with stale metadata for JSON response body.

    Routers should also set the ``X-Data-Age`` header on the Response object:
        response.headers["X-Data-Age"] = str(age_seconds)
    """
    if isinstance(data, dict):
        return {**data, "stale": True, "data_age_seconds": age_seconds}
    return {"data": data, "stale": True, "data_age_seconds": age_seconds}


def _set_cached(category: str, data: Any) -> None:
    with _store_lock:
        _store[category] = {
            "data": data,
            "timestamp": time.time(),
            "updated_at": datetime.now().isoformat(),
        }


def get_cache_stats() -> dict:
    with _store_lock:
        stats = {}
        for category, entry in _store.items():
            age = time.time() - entry.get("timestamp", 0)
            stats[category] = {
                "age_seconds": round(age, 1),
                "updated_at": entry.get("updated_at", "never"),
                "has_data": entry.get("data") is not None,
                "interval_seconds": INTERVALS.get(category, 0),
            }
        return stats


def get_all_realtime_prices() -> dict[str, float]:
    """Returns a flat map of ticker -> latest price from all sources."""
    with _store_lock:
        prices = {}
        # 1. Realtime WS quotes (Highest priority)
        rt_entry = _store.get("realtime_quotes")
        if rt_entry and isinstance(rt_entry, dict):
            rt = rt_entry.get("data")
            if isinstance(rt, dict):
                for t, val in rt.items():
                    # Defensive check: ensure val is a dict before accessing 'price'
                    if isinstance(val, dict) and "price" in val:
                        prices[t.upper()] = val["price"]
        
        # 2. Screener data (Fallback)
        screener_entry = _store.get("screener")
        if screener_entry and isinstance(screener_entry, dict):
            data = screener_entry.get("data")
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "ticker" in item and "price" in item:
                        t = item["ticker"].upper()
                        if t not in prices:
                            prices[t] = item["price"]
                
        # 3. Portfolio quotes (Fallback)
        portfolio_entry = _store.get("quotes_portfolio")
        if portfolio_entry and isinstance(portfolio_entry, dict):
            data = portfolio_entry.get("data")
            if isinstance(data, dict):
                for t, val in data.items():
                    # Defensive check: ensure val is a dict before accessing 'price'
                    if isinstance(val, dict) and "price" in val:
                        t_up = t.upper()
                        if t_up not in prices:
                            prices[t_up] = val["price"]
        
        # 4. Realtime Crypto (Fallback)
        crypto_entry = _store.get("realtime_crypto")
        if crypto_entry and isinstance(crypto_entry, dict):
            data = crypto_entry.get("data")
            if isinstance(data, dict):
                for t, val in data.items():
                    if isinstance(val, dict) and "price" in val:
                        t_up = t.upper()
                        if t_up not in prices:
                            prices[t_up] = val["price"]

        return prices


# ── WebSockets Warmer ────────────────────────────────────────────────────────

async def _ws_warmer_task():
    """Background task to keep HOT_SYMBOLS fresh via WebSockets."""
    api_key = os.getenv("TIINGO_API", "")
    if not api_key:
        logger.warning("Cache Warmer WS: No API key found, real-time cache disabled")
        return

    ws_client = TiingoWSClient(api_key)
    
    async def iex_callback(data: dict):
        ticker = data.get("ticker", "").upper()
        price = data.get("price")
        if ticker and price:
            with _store_lock:
                # Update specific quote in a nested 'realtime_quotes' entry
                if "realtime_quotes" not in _store:
                    _store["realtime_quotes"] = {"data": {}, "timestamp": time.time(), "updated_at": datetime.now().isoformat()}
                
                _store["realtime_quotes"]["data"][ticker] = {
                    "price": price,
                    "timestamp": data.get("timestamp"),
                    "type": data.get("type"),
                    "updated_at": datetime.now().isoformat()
                }
                
                # Also try to update market_overview if this symbol is an index
                for cat in list(_store.keys()):
                    if cat.startswith("market_overview"):
                        overview = _store[cat]["data"]
                        for idx in overview.get("indices", []):
                            if idx["symbol"] == ticker:
                                old_price = idx.get("price", price)
                                idx["price"] = round(price, 2)
                                # We don't have change_percent easily here without prevClose, 
                                # but at least we have the latest price.
                
            # logger.debug(f"Cache Warmer WS: Updated {ticker} -> {price}")


    async def crypto_callback(data: dict):
        ticker = data.get("ticker", "").lower()
        price = data.get("price")
        if ticker and price:
            with _store_lock:
                if "realtime_crypto" not in _store:
                    _store["realtime_crypto"] = {"data": {}, "timestamp": time.time(), "updated_at": datetime.now().isoformat()}
                _store["realtime_crypto"]["data"][ticker] = {
                    "price": price,
                    "updated_at": datetime.now().isoformat()
                }

    while True:
        try:
            logger.info("Cache Warmer WS: Connecting to Tiingo streams...")
            tasks = [
                ws_client.stream_iex(HOT_SYMBOLS, iex_callback),
                ws_client.stream_crypto(HOT_CRYPTO, crypto_callback)
            ]
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Cache Warmer WS error: {e}. Reconnecting in 10s...")
            await asyncio.sleep(10)


# ── REST Warmers ─────────────────────────────────────────────────────────────

async def _warm_market_overview_all() -> None:
    """Warms overview for multiple regions in parallel."""
    regions = ["US", "China", "Global"]
    await asyncio.gather(*[_warm_market_overview(region) for region in regions])


async def _warm_market_overview(region: str = "US") -> None:
    from fastapi.concurrency import run_in_threadpool
    tiingo_key = os.getenv("TIINGO_API", "")
    
    indices_map = {
        "US": ["SPY", "QQQ", "DIA", "IWM"],
        "China": ["FXI", "MCHI", "ASHR", "EWH"],
        "Global": ["EFA", "EEM", "EWU", "EWJ"]
    }
    symbols = indices_map.get(region, indices_map["US"])

    def _fetch_indices():
        if not tiingo_key: return []
        try:
            client = TiingoClient(tiingo_key)
            # Bulk IEX fetch — single HTTP request for all symbols
            bulk = client.get_bulk_iex_quotes(symbols)
            results = []
            for sym in symbols:
                q = bulk.get(sym.upper(), {})
                if q:
                    price = q.get("price", 0)
                    prev = q.get("prevClose", price)
                    change = price - prev if prev else 0
                    change_pct = ((change / prev) * 100) if prev else 0
                    results.append({
                        "symbol": sym,
                        "price": round(price, 2),
                        "change": round(change, 2),
                        "change_percent": f"{change_pct:.2f}%",
                    })
                else:
                    # Fallback to EOD for this symbol
                    try:
                        latest = client.get_latest_price(sym)
                        if latest:
                            price = latest.get("close", 0)
                            open_p = latest.get("open", price)
                            change_pct = ((price - open_p) / open_p * 100) if open_p else 0
                            results.append({
                                "symbol": sym,
                                "price": round(price, 2),
                                "change": round(price - open_p, 2),
                                "change_percent": f"{change_pct:.2f}%",
                            })
                    except Exception: pass
            client.close()
            return results
        except Exception: return []

    def _fetch_rates():
        try:
            client = DolarApiClient()
            rates = client.get_mapped_rates()
            client.close()
            return rates
        except Exception: return {}

    try:
        indices = await run_in_threadpool(_fetch_indices)
        rates = await run_in_threadpool(_fetch_rates)
        overview = {
            "indices": indices,
            "exchange_rates": rates,
            "timestamp": datetime.now().isoformat(),
            "_source": "background_warmer_rest",
        }
        _set_cached(f"market_overview_{region.lower()}", overview)
        # Compatibility with legacy key
        if region == "US":
            _set_cached("market_overview", overview)
        
        logger.info(f"Cache warmed: market_overview_{region.lower()}")
    except Exception as e:
        logger.error(f"Cache warm failed: market_overview_{region.lower()} — {e}")


async def _warm_argentina_metrics() -> None:
    from fastapi.concurrency import run_in_threadpool
    def _fetch():
        try:
            client = DolarApiClient()
            rates = client.get_all_rates()
            client.close()
            return {
                "status": "success",
                "source": "DolarAPI",
                "dolares": rates,
                "merval": {"price": 0, "change": "0%"},
                "bcra": {"inflation_monthly": "N/D", "reserves_usd": "N/D", "date": "N/D"}
            }
        except Exception as e: return {"status": "error", "detail": str(e)}

    try:
        data = await run_in_threadpool(_fetch)
        _set_cached("argentina_metrics", data)
        logger.info("Cache warmed: argentina_metrics")
    except Exception as e:
        logger.error(f"Cache warm failed: argentina_metrics — {e}")


async def _warm_screener() -> None:
    from fastapi.concurrency import run_in_threadpool
    tiingo_key = os.getenv("TIINGO_API", "")
    # Expanded ticker universe
    from backend.api.routers.treemap import SECTOR_UNIVERSE
    tickers = []
    for sector_list in SECTOR_UNIVERSE.values():
        tickers.extend(sector_list)
    
    # Remove duplicates
    tickers = list(set(tickers))

    def _fetch():
        if not tiingo_key: return []
        try:
            client = TiingoClient(tiingo_key)
            # 1. Fetch bulk quotes (single IEX request)
            bulk = client.get_bulk_quotes(tickers)
            
            # 2. Fetch bulk metadata (parallel via ThreadPoolExecutor)
            metas = client.get_bulk_metadata(tickers)
            
            # 3. Fetch fundamentals daily for ALL tickers concurrently
            #    Uses httpx.AsyncClient with semaphore — ~40 concurrent requests
            #    instead of sequential ThreadPoolExecutor (10x faster)
            daily_map = client.get_bulk_fundamentals_daily_latest(tickers)
            
            results = []
            for t in tickers:
                try:
                    data = bulk.get(t.upper())
                    if not data: continue
                    
                    meta = metas.get(t.upper(), {})
                    daily = daily_map.get(t.upper(), {})
                    
                    results.append({
                        "ticker": t,
                        "name": meta.get("name", t),
                        "sector": meta.get("sector", "N/A"),
                        "market_cap": daily.get("marketCap"),
                        "price": round(data.get("price", 0), 2),
                        "change_percent": round(data.get("change_percent", 0), 2),
                        "pe_ratio": daily.get("peRatio"),
                        "eps": daily.get("eps"),
                        "roe": daily.get("roe"),
                        "revenueGrowth": daily.get("revenueGrowth"),
                        "earningsGrowth": daily.get("earningsGrowth"),
                        "netMargin": daily.get("netMargin"),
                        "operatingMargin": daily.get("operatingMargin"),
                        "dividend_yield": daily.get("dividendYield"),
                        "volume": data.get("volume"),
                        "image": f"/logos/{t}.png",
                        "source": "tiingo_bulk",
                    })
                except Exception: continue
            
            client.close()
            return results
        except Exception as e:
            logger.warning(f"Tiingo screener massive warm failed: {e}")
            return []

    try:
        screener_data = await run_in_threadpool(_fetch)
        payload = {
            "tickers": tickers,
            "data": screener_data,
            "source": "tiingo",
            "count": len(screener_data),
        }
        _set_cached("screener", payload)
        logger.info(f"Cache warmed: screener ({len(screener_data)} tickers)")
    except Exception as e:
        logger.error(f"Cache warm failed: screener — {e}")


async def _warm_trending() -> None:
    from fastapi.concurrency import run_in_threadpool
    tiingo_key = os.getenv("TIINGO_API", "")
    tickers = ["NVDA", "AAPL", "MSFT", "TSLA", "AMZN"]

    def _fetch():
        if not tiingo_key: return {}
        try:
            client = TiingoClient(tiingo_key)
            bulk = client.get_bulk_quotes(tickers)
            client.close()
            results = []
            for t in tickers:
                data = bulk.get(t)
                if not data: continue
                results.append({
                    "symbol": t,
                    "price": data.get("price"),
                    "change_amount": round(data.get("change", 0), 2),
                    "change_percentage": f"{data.get('change_percent', 0):.2f}%",
                    "volume": data.get("volume"),
                })
            results.sort(key=lambda x: x.get("volume") or 0, reverse=True)
            return {"status": "success", "most_active": results, "source": "tiingo"}
        except Exception as e:
            logger.warning(f"Tiingo trending warm failed: {e}")
            return {}

    try:
        data = await run_in_threadpool(_fetch)
        _set_cached("trending", data)
        logger.info(f"Cache warmed: trending ({len(data.get('most_active', []))} stocks)")
    except Exception as e:
        logger.error(f"Cache warm failed: trending — {e}")


async def _warm_portfolio_quotes() -> None:
    from fastapi.concurrency import run_in_threadpool
    tiingo_key = os.getenv("TIINGO_API", "")
    # Common tickers for default portfolio
    tickers = ["TSLA", "GOOGL", "AAPL", "MSFT", "NVDA", "PYPL", "MELI"]

    def _fetch():
        if not tiingo_key: return {}
        try:
            client = TiingoClient(tiingo_key)
            bulk = client.get_bulk_quotes(tickers)
            client.close()
            results = {}
            for t in tickers:
                data = bulk.get(t)
                if not data: continue
                results[t] = {
                    "price": round(data.get("price", 0), 2),
                    "change_percent": round(data.get("change_percent", 0), 2),
                    "volume": data.get("volume", 0),
                    "source": "tiingo",
                }
            return results
        except Exception as e:
            logger.warning(f"Tiingo portfolio quotes warm failed: {e}")
            return {}

    try:
        quotes = await run_in_threadpool(_fetch)
        _set_cached("quotes_portfolio", quotes)
        logger.info(f"Cache warmed: quotes_portfolio ({len(quotes)} tickers)")
    except Exception as e:
        logger.error(f"Cache warm failed: quotes_portfolio — {e}")


async def _warm_tiingo_crypto() -> None:
    from fastapi.concurrency import run_in_threadpool
    tiingo_key = os.getenv("TIINGO_API", "")
    top_cryptos = ["btcusd", "ethusd", "solusd"]

    def _fetch():
        if not tiingo_key: return {}
        try:
            client = TiingoClient(tiingo_key)
            results = {}

            # Bulk fetch all crypto quotes in one request
            bulk_quotes = client.get_bulk_crypto_quotes(top_cryptos)

            # Parallel fetch prices + metadata for all cryptos
            from concurrent.futures import ThreadPoolExecutor, as_completed
            price_map = {}
            meta_map = {}
            with ThreadPoolExecutor(max_workers=6) as pool:
                price_futures = {pool.submit(client.get_crypto_prices, c): ("price", c) for c in top_cryptos}
                meta_futures = {pool.submit(client.get_crypto_metadata, c): ("meta", c) for c in top_cryptos}
                all_futures = {**price_futures, **meta_futures}
                for future in as_completed(all_futures):
                    kind, c = all_futures[future]
                    try:
                        if kind == "price":
                            price_map[c] = future.result()
                        else:
                            meta_map[c] = future.result()
                    except Exception:
                        if kind == "price":
                            price_map[c] = []
                        else:
                            meta_map[c] = {}

            for c in top_cryptos:
                prices = price_map.get(c, [])
                meta = meta_map.get(c, {})
                if prices:
                    latest = prices[-1]
                    prev = prices[-2] if len(prices) > 1 else latest
                    change = latest.get("close", 0) - prev.get("close", 0)
                    change_pct = (change / prev.get("close", 1) * 100) if prev.get("close") else 0
                    results[c] = {
                        "ticker": c,
                        "name": meta.get("name", c.upper()),
                        "price": round(latest.get("close", 0), 2),
                        "change": round(change, 2),
                        "change_percent": round(change_pct, 2),
                        "volume": round(latest.get("volume", 0), 2),
                        "date": latest.get("date", ""),
                    }

            client.close()
            return results
        except Exception as e:
            logger.warning(f"Tiingo crypto warm failed: {e}")
            return {}

    try:
        data = await run_in_threadpool(_fetch)
        _set_cached("tiingo_crypto", data)
        logger.info(f"Cache warmed: tiingo_crypto ({len(data)} cryptos)")
    except Exception as e:
        logger.error(f"Cache warm failed: tiingo_crypto — {e}")


# ── Warmer categories ─────────────────────────────────────────────────────────

WARMERS = {
    "market_overview_all": _warm_market_overview_all,
    "argentina_metrics": _warm_argentina_metrics,
    "screener": _warm_screener,
    "trending": _warm_trending,
    "quotes_portfolio": _warm_portfolio_quotes,
    "tiingo_crypto": _warm_tiingo_crypto,
}


# ── Main loop ─────────────────────────────────────────────────────────────────

async def _warm_loop() -> None:
    last_run: dict[str, float] = {}

    logger.info("Cache Warmer: Initial warm-up starting...")
    # Run initial warm-up in parallel for faster startup
    async def _safe_warm(category: str, warmer_fn):
        try:
            await warmer_fn()
            return category, time.time()
        except Exception as e:
            logger.error(f"Initial warm failed for {category}: {e}")
            return category, 0

    results = await asyncio.gather(*[
        _safe_warm(cat, fn) for cat, fn in WARMERS.items()
    ])
    for category, ts in results:
        last_run[category] = ts

    logger.info("Cache Warmer: Initial warm-up complete. Entering refresh loop.")

    while True:
        await asyncio.sleep(10)
        now = time.time()
        due_warmers = []
        for category, warmer_fn in WARMERS.items():
            base_category = category.split("_all")[0]
            interval = INTERVALS.get(base_category, 600)
            elapsed = now - last_run.get(category, 0)
            if elapsed >= interval:
                due_warmers.append((category, warmer_fn))

        if due_warmers:
            async def _safe_refresh(category, warmer_fn):
                try:
                    await warmer_fn()
                    return category, time.time()
                except Exception as e:
                    logger.error(f"Cache refresh failed for {category}: {e}")
                    return category, last_run.get(category, 0)

            refresh_results = await asyncio.gather(*[
                _safe_refresh(cat, fn) for cat, fn in due_warmers
            ])
            for category, ts in refresh_results:
                last_run[category] = ts


_warmer_task: Optional[asyncio.Task] = None
_ws_task: Optional[asyncio.Task] = None


async def start_warmer() -> None:
    global _warmer_task, _ws_task
    _warmer_task = asyncio.create_task(_warm_loop())
    _ws_task = asyncio.create_task(_ws_warmer_task())
    logger.info("Background Cache Warmer + Real-time WS started")


async def stop_warmer() -> None:
    global _warmer_task, _ws_task
    if _warmer_task:
        _warmer_task.cancel()
    if _ws_task:
        _ws_task.cancel()
    
    try:
        if _warmer_task: await _warmer_task
        if _ws_task: await _ws_task
    except asyncio.CancelledError: pass
    
    _warmer_task = None
    _ws_task = None
    logger.info("Background Cache Warmer stopped")
