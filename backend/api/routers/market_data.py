from fastapi import APIRouter, HTTPException
import logging
import os
from datetime import datetime

from backend.api.cache_warmer import get_cached, get_cached_age
from src.api_clients.tiingo_client import TiingoClient
from src.api_clients.dolar_api_client import DolarApiClient

logger = logging.getLogger(__name__)

router = APIRouter()

TIINGO_KEY = os.getenv("TIINGO_API", "")

REGION_INDICES = {
    "US": [
        {"symbol": "SPY", "name": "S&P 500"},
        {"symbol": "DIA", "name": "Dow Jones"},
        {"symbol": "QQQ", "name": "Nasdaq 100"},
        {"symbol": "IWM", "name": "Russell 2000"},
    ],
    "China": [
        {"symbol": "FXI", "name": "FTSE China 50"},
        {"symbol": "MCHI", "name": "MSCI China"},
        {"symbol": "ASHR", "name": "CSI 300 (A-Shares)"},
        {"symbol": "EWH", "name": "MSCI Hong Kong"},
    ],
    "Global": [
        {"symbol": "EFA", "name": "MSCI EAFE (Dev)"},
        {"symbol": "EEM", "name": "MSCI Em Markets"},
        {"symbol": "EWU", "name": "FTSE 100 (UK)"},
        {"symbol": "EWJ", "name": "Nikkei 225 (JP)"},
    ]
}

@router.get("/overview")
async def get_market_overview(region: str = "US"):
    """Market overview 100% Tiingo with Regional awareness."""
    # Use cache key with region
    cache_key = f"market_overview_{region.lower()}"
    warmed = get_cached(cache_key)
    
    if warmed is not None:
        age = get_cached_age(cache_key)
        warmed["_cache_age_seconds"] = round(age, 1) if age else 0
        warmed["_source"] = "background_warmer"
        return warmed

    if not TIINGO_KEY:
        raise HTTPException(status_code=503, detail="TIINGO_API no configurada")

    try:
        client = TiingoClient(TIINGO_KEY)
        indices_config = REGION_INDICES.get(region, REGION_INDICES["US"])
        indices = []
        
        for idx in indices_config:
            try:
                latest = client.get_latest_price(idx["symbol"])
                if latest:
                    price = latest.get("close", 0)
                    open_p = latest.get("open", price)
                    change_pct = ((price - open_p) / open_p * 100) if open_p else 0
                    indices.append({
                        "symbol": idx["symbol"],
                        "name": idx["name"],
                        "price": round(price, 2),
                        "change": round(price - open_p, 2),
                        "change_percent": f"{change_pct:.2f}%",
                    })
                else:
                    indices.append({"symbol": idx["symbol"], "name": idx["name"], "price": 0, "change": 0, "change_percent": "0%"})
            except Exception:
                indices.append({"symbol": idx["symbol"], "name": idx["name"], "price": 0, "change": 0, "change_percent": "0%"})
        
        client.close()

        # Fetch Exchange Rates from DolarAPI
        exchange_rates = {}
        try:
            dolar_client = DolarApiClient()
            exchange_rates = dolar_client.get_mapped_rates()
            dolar_client.close()
        except Exception as e:
            logger.error("Error fetching exchange rates: %s", e)

        return {
            "indices": indices,
            "exchange_rates": exchange_rates,
            "timestamp": datetime.now().isoformat(),
            "_source": "tiingo+dolarapi",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/merval")
async def get_merval_data():
    """Merval data no disponible en Tiingo."""
    return {
        "status": "unavailable",
        "note": "Argentina/Merval data no disponible en Tiingo API. Requiere fuente alternativa (DolarAPI / yfinance).",
        "stocks": []
    }
