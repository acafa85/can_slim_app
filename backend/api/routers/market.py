import asyncio
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Union

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import JSONResponse

from backend.api.schemas import QuoteData, QuoteErrorEntry, ScreenerItem
from backend.api.cache_warmer import (
    get_cached,
    get_stale_fallback,
    build_stale_response,
)
from backend.api.rate_limiter import tiingo_limiter
from backend.api.sanitizers import sanitize_float
from backend.api.tiingo_executor import run_tiingo_sync
from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)

router = APIRouter()

_SCREENER_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "NFLX", "AMD",
    "BRK-B", "JPM", "V", "MA", "BAC", "WFC",
    "JNJ", "UNH", "PG", "XOM", "WMT", "COST",
    "AVGO", "ORCL", "CRM", "CRWD", "PLTR",
    "MELI", "YPF", "GGAL", "BMA", "CEPU", "PAM", "TGS",
    "COIN", "MSTR", "UBER"
]

TIINGO_KEY = os.getenv("TIINGO_API", "")


def _get_tiingo() -> TiingoClient:
    if not TIINGO_KEY:
        raise HTTPException(status_code=503, detail="TIINGO_API not configured")
    return TiingoClient(TIINGO_KEY)



def _sanitize_screener_item(item: dict) -> dict:
    """Apply sanitize_float to all numeric fields in a screener item."""
    return {
        "ticker": item.get("ticker", ""),
        "name": item.get("name", ""),
        "sector": item.get("sector", "N/A"),
        "price": sanitize_float(item.get("price", 0)) or 0,
        "change_percent": sanitize_float(item.get("change_percent", 0)) or 0,
        "market_cap": sanitize_float(item.get("market_cap")),
        "pe_ratio": sanitize_float(item.get("pe_ratio")),
        "eps": sanitize_float(item.get("eps")),
        "dividend_yield": sanitize_float(item.get("dividend_yield")),
        "volume": item.get("volume"),
        "image": item.get("image"),
        "source": item.get("source", "tiingo"),
    }


def _sanitize_screener_payload(payload: dict) -> dict:
    """Sanitize all items in a screener payload."""
    data = payload.get("data", [])
    if isinstance(data, list):
        sanitized = [_sanitize_screener_item(item) for item in data]
        return {**payload, "data": sanitized}
    return payload


def _sanitize_quote(data: dict) -> dict:
    """Apply sanitize_float to all numeric fields in a quote entry."""
    return {
        "price": sanitize_float(data.get("price", 0)) or 0,
        "change_percent": sanitize_float(data.get("change_percent", 0)) or 0,
        "volume": data.get("volume", 0),
        "name": data.get("name", ""),
        "sector": data.get("sector", ""),
        "exchange": data.get("exchange", ""),
        "source": data.get("source", "tiingo"),
    }


@router.get("/screener")
async def get_screener(response: Response):
    """Screener Institucional — Fallback cascade: cache → Tiingo → stale → 503."""
    # 1. Try fresh cache first
    cached = get_cached("screener")
    if cached is not None:
        return _sanitize_screener_payload(cached)

    # 2. Try Tiingo with rate limiter
    try:
        await tiingo_limiter.acquire()
        client = _get_tiingo()
        bulk = await run_tiingo_sync(client.get_bulk_quotes, _SCREENER_TICKERS)
        client.close()
        
        # Intentar obtener métricas del cache_warmer si están disponibles
        cached_screener = get_cached("screener")
        fundamentals_map = {}
        if cached_screener and isinstance(cached_screener, dict) and "data" in cached_screener:
            for item in cached_screener.get("data", []):
                fundamentals_map[item["ticker"]] = item

        results = []
        for t in _SCREENER_TICKERS:
            data = bulk.get(t)
            if not data:
                continue
            
            fund = fundamentals_map.get(t, {})
            results.append(_sanitize_screener_item({
                "ticker": t,
                "name": fund.get("name") or data.get("name", t),
                "sector": fund.get("sector") or data.get("sector", "N/A"),
                "price": round(data.get("price", 0), 2),
                "change_percent": round(data.get("change_percent", 0), 2),
                "market_cap": fund.get("market_cap"),
                "pe_ratio": fund.get("pe_ratio"),
                "dividend_yield": fund.get("dividend_yield"),
                "volume": data.get("volume"),
                "image": fund.get("image") or None,
                "source": "tiingo_fallback",
            }))
        return {"data": results, "count": len(results), "source": "tiingo_fallback"}
    except HTTPException:
        # Re-raise HTTPExceptions (e.g. 503 for missing API key)
        raise
    except Exception as exc:
        logger.warning("Tiingo screener call failed: %s", exc)

    # 3. Try stale cache fallback
    stale_data, age_seconds, is_stale = get_stale_fallback("screener")
    if is_stale and stale_data is not None and age_seconds is not None:
        sanitized = _sanitize_screener_payload(stale_data)
        body = build_stale_response(sanitized, age_seconds)
        response.headers["X-Data-Age"] = str(age_seconds)
        return body

    # 4. Everything failed → 503
    raise HTTPException(
        status_code=503,
        detail="Datos temporalmente no disponibles",
        headers={"Retry-After": "60"},
    )


@router.get("/quotes")
async def get_quotes(
    response: Response,
    tickers: str = Query(default="", description="Comma-separated list of tickers"),
):
    """Quotes 100% Tiingo — Fallback cascade: cache → Tiingo → stale → 503."""
    if not tickers or not tickers.strip():
        raise HTTPException(status_code=422, detail="El parámetro 'tickers' es requerido")

    ticker_list = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    if not ticker_list:
        raise HTTPException(status_code=422, detail="El parámetro 'tickers' es requerido")
    if len(ticker_list) > 50:
        raise HTTPException(status_code=400, detail="Máximo 50 tickers por solicitud")

    # 1. Try fresh cache (quotes_portfolio covers common tickers)
    cached = get_cached("quotes_portfolio")
    if cached is not None:
        # Check if all requested tickers are in cache
        results = {}
        all_found = True
        for t in ticker_list:
            if t in cached:
                results[t] = _sanitize_quote(cached[t])
            else:
                all_found = False
                break
        if all_found:
            return results

    # 2. Try Tiingo with rate limiter
    try:
        await tiingo_limiter.acquire()
        client = _get_tiingo()
        bulk = await run_tiingo_sync(client.get_bulk_quotes, ticker_list)
        results = {}
        for t in ticker_list:
            data = bulk.get(t)
            if not data:
                results[t] = {"error": "not_found"}
                continue
            results[t] = _sanitize_quote(data)
        client.close()
        return results
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Tiingo quotes call failed: %s", exc)

    # 3. Try stale cache fallback
    stale_data, age_seconds, is_stale = get_stale_fallback("quotes_portfolio")
    if is_stale and stale_data is not None and age_seconds is not None:
        results = {}
        for t in ticker_list:
            if t in stale_data:
                results[t] = _sanitize_quote(stale_data[t])
            else:
                results[t] = {"error": "not_found"}
        body = build_stale_response(results, age_seconds)
        response.headers["X-Data-Age"] = str(age_seconds)
        return body

    # 4. Everything failed → 503
    raise HTTPException(
        status_code=503,
        detail="Datos temporalmente no disponibles",
        headers={"Retry-After": "60"},
    )


@router.get("/watchlist-sparklines")
async def get_watchlist_sparklines(
    response: Response,
    tickers: str = Query(default="", description="Comma-separated list of tickers"),
):
    """Sparklines — Fallback cascade: Tiingo → stale → 503."""
    if not tickers or not tickers.strip():
        raise HTTPException(status_code=422, detail="El parámetro 'tickers' es requerido")

    ticker_list = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    if not ticker_list:
        raise HTTPException(status_code=422, detail="El parámetro 'tickers' es requerido")
    if len(ticker_list) > 30:
        raise HTTPException(status_code=400, detail="Máximo 30 tickers por solicitud")

    # Try Tiingo with rate limiter — PARALLEL fetch for all tickers
    try:
        await tiingo_limiter.acquire()
        client = _get_tiingo()
        start_dt = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        end_dt = datetime.now().strftime("%Y-%m-%d")

        # Bulk parallel fetch using ThreadPoolExecutor inside TiingoClient
        all_prices = await run_tiingo_sync(
            client.get_bulk_eod_prices, ticker_list, start_dt, end_dt
        )

        results = {}
        for t in ticker_list:
            prices = all_prices.get(t, [])
            if prices:
                results[t] = [
                    {
                        "date": p["date"],
                        "close": sanitize_float(round(p["close"], 2)) or 0,
                    }
                    for p in prices[-15:]
                ]
            else:
                results[t] = []

        client.close()
        return {"tickers": ticker_list, "data": results}
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Tiingo sparklines call failed: %s", exc)

    # No specific cache category for sparklines, go straight to 503
    raise HTTPException(
        status_code=503,
        detail="Datos temporalmente no disponibles",
        headers={"Retry-After": "60"},
    )


@router.get("/explosive-screener")
async def get_explosive_screener():
    """Alpha screener usando Tiingo prices — parallel execution."""
    try:
        from src.analysis.alpha_momentum import compute_alpha_momentum
        default_tickers = ["NVDA", "PLTR", "TSLA", "AMD", "MSTR", "COIN", "MARA"]

        async def _compute_one(t: str):
            try:
                return await run_tiingo_sync(compute_alpha_momentum, t)
            except Exception:
                return {"error": True}

        all_results = await asyncio.gather(*[_compute_one(t) for t in default_tickers])
        results = [r for r in all_results if "error" not in r]
        return {
            "status": "success",
            "top_picks": results[:10]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
