"""Calendar router — earnings calendar using NASDAQ real earnings data.

Uses finance-calendars (NASDAQ public API) for REAL earnings dates.
No estimation needed — actual confirmed dates, BMO/AMC, company names.
Enriches with bulk IEX quotes for real-time prices.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Query

from backend.api.services.earnings_estimator import (
    EarningsEntry,
    extract_report_dates,
    estimate_next_earnings,
)
from backend.api.tiingo_executor import run_tiingo_sync
from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_tiingo() -> TiingoClient:
    return TiingoClient(os.getenv("TIINGO_API", ""))


# ---------------------------------------------------------------------------
# S&P 500 "Popular" stocks — loaded once from CSV
# ---------------------------------------------------------------------------

import csv
from pathlib import Path

_POPULAR_TICKERS: set[str] | None = None


def _get_popular_tickers() -> set[str]:
    """Load S&P 500 tickers as the 'Popular' filter set."""
    global _POPULAR_TICKERS
    if _POPULAR_TICKERS is not None:
        return _POPULAR_TICKERS

    csv_path = Path(__file__).resolve().parent.parent.parent / "constituents.csv"
    if not csv_path.exists():
        _POPULAR_TICKERS = set()
        return _POPULAR_TICKERS

    tickers: set[str] = set()
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            symbol = (row.get("Symbol") or "").strip().upper()
            if symbol:
                tickers.add(symbol)

    _POPULAR_TICKERS = tickers
    logger.info("Loaded %d popular tickers from S&P 500 CSV", len(tickers))
    return _POPULAR_TICKERS


# ---------------------------------------------------------------------------
# NASDAQ earnings data via finance-calendars
# ---------------------------------------------------------------------------

def _fetch_nasdaq_earnings_for_date(dt: datetime) -> list[dict]:
    """Fetch real earnings data from NASDAQ for a specific date.

    Returns list of dicts with: symbol, name, time, marketCap, epsForecast.
    Tries finance-calendars first, then falls back to direct NASDAQ API call.
    """
    # --- Attempt 1: finance-calendars package ---
    try:
        from finance_calendars import finance_calendars as fc
        df = fc.get_earnings_by_date(dt)
        if df is not None and not df.empty:
            return _parse_earnings_dataframe(df)
    except Exception as exc:
        logger.warning("finance-calendars failed for %s: %s", dt.date(), exc)

    # --- Attempt 2: Direct NASDAQ API call (fallback) ---
    try:
        return _fetch_nasdaq_direct(dt)
    except Exception as exc:
        logger.error("NASDAQ direct API also failed for %s: %s", dt.date(), exc)
        return []


def _parse_earnings_dataframe(df) -> list[dict]:
    """Parse a finance-calendars DataFrame into our standard format."""
    results = []
    for symbol, row in df.iterrows():
        time_str = str(row.get("time", ""))
        if "pre" in time_str.lower() or "before" in time_str.lower():
            hour = "BMO"
        elif "after" in time_str.lower():
            hour = "AMC"
        else:
            hour = "TBD"

        mcap_str = str(row.get("marketCap", "0"))
        mcap = 0.0
        try:
            mcap = float(mcap_str.replace("$", "").replace(",", ""))
        except (ValueError, TypeError):
            pass

        eps = 0.0
        try:
            eps = float(row.get("epsForecast", 0) or 0)
        except (ValueError, TypeError):
            pass

        results.append({
            "symbol": str(symbol).upper(),
            "name": str(row.get("name", symbol)),
            "hour": hour,
            "marketCap": mcap,
            "eps": eps,
        })
    return results


def _fetch_nasdaq_direct(dt: datetime) -> list[dict]:
    """Fallback: hit the NASDAQ earnings API directly via httpx (sync).

    NASDAQ exposes a public JSON endpoint for earnings calendar data.
    """
    import httpx

    date_str = dt.strftime("%Y-%m-%d")
    url = "https://api.nasdaq.com/api/calendar/earnings"
    params = {"date": date_str}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    resp = httpx.get(url, params=params, headers=headers, timeout=20, follow_redirects=True)
    resp.raise_for_status()
    body = resp.json()

    rows = (body.get("data") or {}).get("rows") or []
    if not rows:
        return []

    results = []
    for row in rows:
        symbol = (row.get("symbol") or "").strip().upper()
        if not symbol:
            continue

        time_str = str(row.get("time") or "")
        if "before" in time_str.lower() or "bmo" in time_str.lower():
            hour = "BMO"
        elif "after" in time_str.lower() or "amc" in time_str.lower():
            hour = "AMC"
        else:
            hour = "TBD"

        mcap = 0.0
        mcap_raw = row.get("marketCap") or "0"
        try:
            mcap = float(str(mcap_raw).replace("$", "").replace(",", ""))
        except (ValueError, TypeError):
            pass

        eps = 0.0
        try:
            eps = float(row.get("epsForecast") or row.get("epsSurprisePct") or 0)
        except (ValueError, TypeError):
            pass

        results.append({
            "symbol": symbol,
            "name": row.get("name") or row.get("companyName") or symbol,
            "hour": hour,
            "marketCap": mcap,
            "eps": eps,
        })

    logger.info("NASDAQ direct API returned %d earnings for %s", len(results), date_str)
    return results


# ---------------------------------------------------------------------------
# Earnings cache — keyed by date range, 30min TTL
# ---------------------------------------------------------------------------

_EARNINGS_CACHE: dict[str, list[dict]] = {}
_EARNINGS_CACHE_TIMES: dict[str, float] = {}
_EARNINGS_TTL: float = 1800  # 30 minutes


def _fetch_earnings_range_sync(start_str: str, end_str: str) -> list[dict]:
    """Fetch earnings for a date range from NASDAQ (sync, runs in executor)."""
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")

    all_earnings: list[dict] = []
    current = start
    while current <= end:
        # Skip weekends
        if current.weekday() < 5:
            day_earnings = _fetch_nasdaq_earnings_for_date(current)
            date_str = current.strftime("%Y-%m-%d")
            for e in day_earnings:
                e["estimated_date"] = date_str
            all_earnings.extend(day_earnings)
        current += timedelta(days=1)

    return all_earnings


# ---------------------------------------------------------------------------
# Filters & sorting
# ---------------------------------------------------------------------------

def _apply_filters(
    entries: list[dict],
    filter_param: str | None,
    sector: str | None,
    search: str | None,
) -> list[dict]:
    result = entries

    if filter_param:
        fp = filter_param.lower()
        if fp == "popular":
            popular = _get_popular_tickers()
            result = [e for e in result if e.get("symbol", "") in popular]
        elif fp == "mcap100b":
            result = [e for e in result if e.get("marketCap", 0) > 100_000_000_000]
        elif fp == "mcap50b":
            result = [e for e in result if e.get("marketCap", 0) > 50_000_000_000]
        elif fp == "mcap30b":
            result = [e for e in result if e.get("marketCap", 0) > 30_000_000_000]
        elif fp == "mcap5b":
            result = [e for e in result if e.get("marketCap", 0) > 5_000_000_000]
        elif fp == "largecap":
            result = [e for e in result if e.get("marketCap", 0) > 10_000_000_000]

    if search:
        sl = search.lower()
        result = [
            e for e in result
            if sl in e.get("symbol", "").lower()
            or sl in e.get("name", "").lower()
        ]

    return result


def _sort_entries(entries: list[dict], sort: str) -> list[dict]:
    if sort == "marketCap":
        return sorted(entries, key=lambda e: e.get("marketCap", 0), reverse=True)
    elif sort == "alpha":
        return sorted(entries, key=lambda e: e.get("symbol", ""))
    elif sort == "eps":
        return sorted(entries, key=lambda e: e.get("eps", 0), reverse=True)
    return entries


# ---------------------------------------------------------------------------
# GET /earnings — real NASDAQ earnings calendar
# ---------------------------------------------------------------------------

@router.get("/earnings")
async def get_earnings_calendar(
    start: str = Query(..., description="Start date YYYY-MM-DD"),
    end: str = Query(..., description="End date YYYY-MM-DD"),
    filter: str | None = Query(None, description="Filter preset"),
    sector: str | None = Query(None, description="Sector filter"),
    search: str | None = Query(None, description="Search query"),
    sort: str = Query("marketCap", description="Sort field"),
):
    # Check cache
    cache_key = f"{start}_{end}"
    now = time.time()
    cached_time = _EARNINGS_CACHE_TIMES.get(cache_key, 0)

    if cache_key in _EARNINGS_CACHE and (now - cached_time) < _EARNINGS_TTL:
        raw_earnings = _EARNINGS_CACHE[cache_key]
    else:
        # Fetch from NASDAQ in executor (non-blocking)
        loop = asyncio.get_running_loop()
        raw_earnings = await loop.run_in_executor(
            None, _fetch_earnings_range_sync, start, end
        )
        _EARNINGS_CACHE[cache_key] = raw_earnings
        _EARNINGS_CACHE_TIMES[cache_key] = time.time()
        logger.info("Fetched %d earnings from NASDAQ for %s to %s", len(raw_earnings), start, end)

    # Apply filters
    entries = _apply_filters(raw_earnings, filter, sector, search)

    # Enrich with bulk IEX quotes for prices (fast — batches of 100)
    if entries:
        try:
            client = _get_tiingo()
            tickers = list({e["symbol"] for e in entries})
            quotes = await run_tiingo_sync(client.get_bulk_iex_quotes, tickers)
            for e in entries:
                q = quotes.get(e["symbol"], {})
                e["price"] = q.get("price", 0.0) or 0.0
                e["change_pct"] = q.get("change_percent", 0.0) or 0.0
        except Exception as exc:
            logger.warning("Bulk IEX quotes failed: %s", exc)
            for e in entries:
                e.setdefault("price", 0.0)
                e.setdefault("change_pct", 0.0)

    # Sort
    entries = _sort_entries(entries, sort)

    return {
        "status": "success",
        "count": len(entries),
        "earnings": [
            {
                "symbol": e.get("symbol", ""),
                "name": e.get("name", ""),
                "estimated_date": e.get("estimated_date", ""),
                "hour": e.get("hour", "TBD"),
                "marketCap": e.get("marketCap", 0),
                "sector": "",
                "industry": "",
                "eps": e.get("eps", 0),
                "price": e.get("price", 0),
                "change_pct": e.get("change_pct", 0),
            }
            for e in entries
        ],
        "timestamp": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# GET /earnings/{symbol} — detail endpoint (uses Tiingo statements)
# ---------------------------------------------------------------------------

@router.get("/earnings/{symbol}")
async def get_earnings_detail(symbol: str):
    symbol = symbol.strip().upper()
    client = _get_tiingo()

    try:
        raw_stmts = await run_tiingo_sync(client._fetch_all_statements, symbol)
        if not raw_stmts:
            raise HTTPException(status_code=404, detail=f"No se encontraron datos para '{symbol}'.")

        reports = extract_report_dates(raw_stmts)
        if len(reports) < 2:
            raise HTTPException(status_code=404, detail=f"Datos insuficientes para '{symbol}'.")

        report_dates = [r.date for r in reports]
        estimate = estimate_next_earnings(report_dates)

        meta: dict = {}
        daily: dict = {}
        try:
            meta = await run_tiingo_sync(client.get_metadata, symbol)
            if meta is None:
                meta = {}
        except Exception:
            pass
        try:
            daily = await run_tiingo_sync(client.get_fundamentals_daily_latest, symbol)
        except Exception:
            pass

        return {
            "symbol": symbol,
            "name": meta.get("name", symbol),
            "sector": meta.get("sector", ""),
            "industry": meta.get("industry", ""),
            "estimated_date": estimate.estimated_date if estimate else "TBD",
            "hour": estimate.hour if estimate else "TBD",
            "quarterly_history": [
                {"year": r.year, "quarter": r.quarter, "date": r.date, "eps": r.eps, "revenue": r.revenue}
                for r in reports
            ],
            "company_metrics": {
                "marketCap": daily.get("marketCap", 0),
                "peRatio": daily.get("peRatio", 0),
                "roe": daily.get("roe", 0),
                "revenueGrowth": daily.get("revenueGrowth", 0),
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in earnings detail for %s: %s", symbol, e)
        raise HTTPException(status_code=500, detail=str(e))
