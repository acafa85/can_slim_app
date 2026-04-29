from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
import logging
import os
import asyncio
from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)

router = APIRouter()

TIINGO_KEY = os.getenv("TIINGO_API", "")

@router.get("/market")
async def get_market_trending():
    """Obtiene los activos más movidos en tiempo real usando Tiingo IEX."""
    if not TIINGO_KEY:
        raise HTTPException(status_code=503, detail="TIINGO_API no configurada")

    try:
        client = TiingoClient(TIINGO_KEY)
        # 1. Obtener top movers reales de IEX
        movers = await run_in_threadpool(client.get_top_iex_movers)
        
        if not movers:
            # Fallback a tickers populares si IEX no devuelve nada
            movers_tickers = ["NVDA", "TSLA", "AAPL", "AMD", "MSFT", "AMZN", "META", "GOOGL", "PLTR", "MSTR", "COIN"]
            bulk = await run_in_threadpool(client.get_bulk_quotes, movers_tickers)
            movers = []
            for t in movers_tickers:
                if t.lower() in bulk:
                    m = bulk[t.lower()]
                    m["ticker"] = t
                    movers.append(m)
        
        # 2. Enriquecer con logos en paralelo
        async def _enrich_mover(m):
            ticker = (m.get("ticker") or m.get("symbol") or "").upper()
            if not ticker: return None
            
            logo = await run_in_threadpool(client.get_logo_url, ticker)
            
            # Normalizar campos entre IEX y BulkQuote
            price = m.get("last") or m.get("lastPrice") or m.get("price") or 0
            prev_close = m.get("prevClose") or (price - m.get("change", 0))
            change = m.get("change") or (price - prev_close)
            change_pct = m.get("changePercent") or ((change / prev_close * 100) if prev_close else 0)
            volume = m.get("volume") or m.get("lastSize", 0)
            
            return {
                "symbol": ticker,
                "price": round(price, 2),
                "change_amount": round(change, 2),
                "change_percentage": f"{change_pct:.2f}%",
                "volume": volume,
                "image": logo
            }

        enriched_tasks = [_enrich_mover(m) for m in movers]
        results = await asyncio.gather(*enriched_tasks)
        enriched = [r for r in results if r]
        
        client.close()

        # Categorizar
        gainers = sorted([e for e in enriched if float(str(e["change_percentage"]).replace('%','')) > 0], key=lambda x: float(str(x["change_percentage"]).replace('%','')), reverse=True)
        losers = sorted([e for e in enriched if float(str(e["change_percentage"]).replace('%','')) < 0], key=lambda x: float(str(x["change_percentage"]).replace('%','')))
        active = sorted(enriched, key=lambda x: x["volume"], reverse=True)

        return {
            "status": "success",
            "top_gainers": gainers[:10],
            "top_losers": losers[:10],
            "most_active": active[:10],
            "source": "tiingo_iex_realtime",
        }
    except Exception as e:
        logger.exception("Error in get_market_trending")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/insiders")
async def get_insider_trending():
    """Placeholder para consistencia, Tiingo no tiene agregador de insiders."""
    return {
        "status": "unavailable",
        "note": "Insider transactions agregadas no disponibles en Tiingo REST API.",
        "count": 0,
        "transactions": []
    }
