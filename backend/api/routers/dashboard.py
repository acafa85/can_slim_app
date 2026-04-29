from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool
import os
import asyncio
from typing import Optional, List
from datetime import datetime

from backend.api.cache_warmer import get_cached, get_cached_age
from src.api_clients.tiingo_client import TiingoClient

router = APIRouter()

@router.get("/init")
async def get_dashboard_init(
    region: str = "US",
    portfolio_tickers: Optional[str] = Query(None, description="Tickers in user portfolio")
):
    """Bulk initialization endpoint for the dashboard.
    Returns market overview, screener, and portfolio quotes in a single request.
    Priority is always given to cached data (memory-speed).
    """
    
    # 1. Market Overview (Regional)
    overview = get_cached(f"market_overview_{region.lower()}")
    if overview is None:
        overview = get_cached("market_overview") # fallback to US
        
    # 2. Screener (Top movers)
    screener = get_cached("screener")
    
    # 3. Trending
    trending = get_cached("trending")
    
    # 4. Argentina Metrics
    argentina = get_cached("argentina_metrics")
    
    # 5. Portfolio Quotes (Specific to user)
    portfolio_data = {}
    if portfolio_tickers:
        ticker_list = [t.strip().upper() for t in portfolio_tickers.split(",") if t.strip()]
        # Check global realtime cache first
        realtime = get_cached("realtime_quotes") or {}
        rt_data = realtime.get("data", {})
        
        # Check general portfolio cache
        port_cache = get_cached("quotes_portfolio") or {}
        
        missing = []
        for t in ticker_list:
            if t in rt_data:
                portfolio_data[t] = rt_data[t]
            elif t in port_cache:
                portfolio_data[t] = port_cache[t]
            else:
                missing.append(t)
        
        # If any missing and we have API key, try a quick bulk fetch (only if few missing)
        if missing and len(missing) < 10:
            tiingo_key = os.getenv("TIINGO_API", "")
            if tiingo_key:
                try:
                    # Non-blocking fetch for missing
                    async def fetch_missing():
                        client = TiingoClient(tiingo_key)
                        bulk = await run_in_threadpool(client.get_bulk_quotes, missing)
                        await run_in_threadpool(client.close)
                        return bulk
                    
                    bulk_data = await fetch_missing()
                    for t, d in bulk_data.items():
                        portfolio_data[t] = {
                            "price": d.get("price"),
                            "change_percent": d.get("change_percent"),
                            "changePercent": d.get("change_percent"),
                            "volume": d.get("volume"),
                            "prevClose": d.get("prevClose"),
                            "source": "on_demand_bulk"
                        }
                except:
                    pass

    return {
        "overview": overview,
        "screener": screener,
        "trending": trending,
        "argentina": argentina,
        "portfolio_quotes": portfolio_data,
        "server_time": datetime.now().isoformat(),
        "config": {
            "region": region,
            "has_tiingo": bool(os.getenv("TIINGO_API"))
        }
    }
