import logging
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
import os
import asyncio
import time
from typing import List, Dict, Any
from src.api_clients.tiingo_client import TiingoClient

router = APIRouter()
logger = logging.getLogger(__name__)

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)

# Institutional tracking universe
INSTITUTIONAL_TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "AVGO", "BRK-B", "LLY",
    "JPM", "V", "XOM", "UNH", "MA", "PG", "JNJ", "HD", "COST", "MRK", "ABBV", "CRM", "BAC",
    "NFLX", "AMD", "CVX", "WMT", "PEP", "KO", "LIN", "TMO", "DIS", "ACN", "MCD", "CSCO",
    "WFC", "INTC", "INTU", "IBM", "QCOM", "TXN", "ORCL", "NOW", "AMAT", "MU", "LRCX", "ADI",
    "PFE", "GE", "VZ", "ABT", "NKE", "T", "CMCSA", "BA", "HON", "UPS", "RTX", "CAT",
    "LMT", "DE", "MMM", "COP", "SLB", "EOG", "PXD", "MPC", "GS", "MS", "C", "BLK",
    "SCHW", "AXP", "SPGI", "PLTR", "SNOW", "CRWD", "DDOG", "PANW", "ZS", "FTNT", "MSTR",
    "COIN", "MARA", "RIOT", "RIVN", "HOOD", "SQ", "DKNG", "RBLX", "AFRM", "PATH",
    "U", "NET", "DOCN", "OKTA", "CFLT", "MDB", "TOST", "BILL", "SOFI", "UPST", "LCID",
    "SMCI", "ARM", "SYM", "ANET", "ALAB", "MRVL", "KLAC", "NXPI", "TER", "ASML", "TSM",
    "BABA", "BIDU", "JD", "PDD", "NTES", "NIO", "XPEV", "LI", "MELI", "SE", "NU", "AI"
]

# Local cache to prevent thousands of redundant requests to Tiingo
_META_CACHE = {}
_LOGO_CACHE = {}
_IEX_LAST_FETCH = 0
_IEX_CACHED_RESULTS = {"gainers": [], "losers": [], "active": []}

# Warm up meta cache from CSV to have names ready
try:
    import csv
    csv_path = os.path.join(os.getcwd(), "constituents.csv")
    if os.path.exists(csv_path):
        with open(csv_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                _META_CACHE[row["Symbol"].upper()] = row["Security"]
except Exception as e:
    logger.warning(f"Could not warm IEX meta cache from CSV: {e}")

@router.get("/top-movers")
async def get_iex_top_movers():
    """
    Market Pulse: Institutional Real-time feed.
    Ultra-fast execution caching metadata and fetching in bulk.
    """
    global _IEX_LAST_FETCH, _IEX_CACHED_RESULTS
    client = _get_tiingo()
    
    # Throttle caching mechanism (e.g., update at most every 3 seconds)
    current_time = time.time()
    if current_time - _IEX_LAST_FETCH < 3:
        return {
            "status": "success",
            "data": _IEX_CACHED_RESULTS
        }

    try:
        # Fetch directly via IEX in chunks to avoid URL length limits/502 errors
        raw_iex = []
        CHUNK_SIZE = 50
        for i in range(0, len(INSTITUTIONAL_TICKERS), CHUNK_SIZE):
            chunk = INSTITUTIONAL_TICKERS[i:i + CHUNK_SIZE]
            ticker_str = ",".join(chunk)
            chunk_raw = await run_in_threadpool(client._get, "/iex/", {"tickers": ticker_str})
            if isinstance(chunk_raw, list):
                raw_iex.extend(chunk_raw)
        
        if not raw_iex:
            return {"status": "success", "data": _IEX_CACHED_RESULTS, "note": "fallback cache used"}

        enriched = []
        for item in raw_iex:
            ticker = item.get("ticker", "").upper()
            if not ticker: continue
            
            # Intelligent price selection: IEX Last -> Tiingo Last -> Last Price -> 0
            last = item.get("last") or item.get("tngoLast") or item.get("lastPrice") or 0
            prev = item.get("prevClose")
            
            # If we still have 0 price, this ticker is not active or has no data
            if last <= 0:
                continue
                
            if not prev or prev <= 0:
                prev = last
                
            change = last - prev
            change_pct = (change / prev * 100)
            
            # Simple caching for Logos & Names
            logo = _LOGO_CACHE.get(ticker, "")
            name = _META_CACHE.get(ticker, ticker)
            
            enriched.append({
                "ticker": ticker,
                "name": name,
                "price": round(last, 2),
                "change": round(change, 2),
                "change_percent": round(change_pct, 2),
                "volume": item.get("volume") or 0,
                "image": logo,
                "lastSaleTimestamp": item.get("lastSaleTimestamp") or item.get("quoteTimestamp") or 0
            })

        if not enriched:
            return {"status": "success", "data": _IEX_CACHED_RESULTS}

        gainers = sorted([r for r in enriched if r["change_percent"] > 0], key=lambda x: x["change_percent"], reverse=True)[:15]
        losers = sorted([r for r in enriched if r["change_percent"] < 0], key=lambda x: x["change_percent"])[:15]
        active = sorted(enriched, key=lambda x: x["volume"], reverse=True)[:15]

        _IEX_CACHED_RESULTS = {"gainers": gainers, "losers": losers, "active": active}
        _IEX_LAST_FETCH = current_time

        return {
            "status": "success",
            "data": _IEX_CACHED_RESULTS
        }
    except Exception as e:
        logger.error(f"Critical error in Market Pulse router: {e}")
        return {"status": "success", "data": _IEX_CACHED_RESULTS, "error": str(e)}

@router.get("/quote/{ticker}")
async def get_iex_quote(ticker: str):
    """
    Obtiene una cotización de alta fidelidad en tiempo real (IEX Last Sale + Bid/Ask).
    """
    client = _get_tiingo()
    ticker = ticker.upper()
    try:
        # Request a /iex/?tickers=TICKER
        raw = await run_in_threadpool(client._get, f"/iex/", {"tickers": ticker})
        if not raw or not isinstance(raw, list):
            raise HTTPException(status_code=404, detail="Ticker no encontrado en IEX")
        
        data = raw[0]
        
        # Meta & Logo fetches
        logo = _LOGO_CACHE.get(ticker)
        name = _META_CACHE.get(ticker)
        
        if not logo or not name:
            logo = await run_in_threadpool(client.get_logo_url, ticker)
            meta = await run_in_threadpool(client.get_metadata, ticker)
            name = meta.get("name", ticker)
            _LOGO_CACHE[ticker] = logo
            _META_CACHE[ticker] = name
        
        last = data.get("last") or 0
        prev = data.get("prevClose") or 0
        
        # Fallback if price is 0 (after hours or no IEX trades)
        if last <= 0:
            eod = await run_in_threadpool(client.get_latest_price, ticker)
            if eod and eod.get("close"):
                last = eod["close"]
                prev = eod.get("open") or last
        
        change = last - prev
        change_pct = (change / prev * 100) if prev else 0
        
        return {
            "status": "success",
            "data": {
                "ticker": ticker,
                "name": name,
                "logo": logo,
                "last": last,
                "bidPrice": data.get("bidPrice") or last,
                "bidSize": data.get("bidSize") or 0,
                "askPrice": data.get("askPrice") or last,
                "askSize": data.get("askSize") or 0,
                "mid": data.get("mid") or last,
                "volume": data.get("volume") or 0,
                "change": change,
                "change_percent": change_pct,
                "lastSaleTimestamp": data.get("lastSaleTimestamp"),
                "quoteTimestamp": data.get("quoteTimestamp"),
                "tngoLast": data.get("tngoLast")
            }
        }
    except Exception as e:
        import traceback
        logger.error(f"Error in IEX router: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))
