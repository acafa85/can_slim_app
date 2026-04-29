import logging
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
import os
import asyncio
import time
from typing import Optional
from src.api_clients.tiingo_client import TiingoClient

router = APIRouter()
logger = logging.getLogger(__name__)

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)

# Institutional ETF & Index Tracking Universe
ETF_UNIVERSE = {
    "Global & World": {
        "Global Equities": ["VT", "URTH", "ACWI", "IOO", "DGT"],
        "Developed Markets": ["VEA", "EFA", "SPDW", "IEFA", "SCHF"],
        "Emerging Markets": ["VWO", "IEMG", "EEM", "SCHE", "SPEM"],
        "Global Fixed Income": ["BNDX", "IAGG", "IGOV", "VWOB"]
    },
    "Americas": {
        "United States (Core)": ["SPY", "IVV", "VTI", "QQQ", "DIA", "IWM"],
        "US Value & Growth": ["VTV", "VUG", "IWD", "IWF", "SCHG", "SCHV"],
        "Canada": ["EWC", "BBCA", "FLCA", "EWC"],
        "Brazil": ["EWZ", "FLBR", "BRF"],
        "Mexico": ["EWW", "FLMX"],
        "Argentina": ["ARGT"],
        "Latin America Broad": ["ILF", "EEML"]
    },
    "Europe": {
        "Europe Broad": ["VGK", "IEUR", "EZU", "BBEU", "FEZ"],
        "United Kingdom": ["EWU", "FLGB", "FXB"],
        "Germany": ["EWG", "FLGR", "HEWG"],
        "France": ["EWQ", "FLFR"],
        "Switzerland": ["EWL", "FSZ"],
        "Italy": ["EWI", "FLIY"],
        "Spain": ["EWP"],
        "Nordic Region": ["EWD", "EDEN"]
    },
    "Asia Pacific": {
        "Asia Broad": ["VPL", "IPAC", "EPP", "VPEA"],
        "Japan": ["EWJ", "BBJP", "FLJP", "DXJ"],
        "China": ["MCHI", "FXI", "KWEB", "ASHR", "CQQQ"],
        "India": ["INDA", "EPI", "PIN", "INDY"],
        "Taiwan": ["EWT", "FLTW"],
        "South Korea": ["EWY", "FLKR"],
        "Australia": ["EWA", "FLAU"]
    },
    "Sectors & Thematic": {
        "Technology & AI": ["XLK", "VGT", "SMH", "IGV", "BOTZ", "SOXX"],
        "Financials": ["XLF", "VFH", "KRE", "XLF"],
        "Healthcare & Biotech": ["XLV", "VHT", "IBB", "XBI"],
        "Energy": ["XLE", "VDE", "XOP", "OIH"],
        "Industrials & Defense": ["XLI", "VIS", "ITA", "PPA"],
        "Real Estate": ["VNQ", "XLRE", "SCHH", "IYR"],
        "Commodities & Gold": ["GLD", "SLV", "PDBC", "USO", "UUM"]
    }
}

# Cache to avoid throttling
_ETF_CACHE = {}
_LAST_FETCH = {}

@router.get("/regions")
async def get_etf_regions():
    """Returns available regions for the ETF Screener."""
    return {"status": "success", "regions": list(ETF_UNIVERSE.keys())}

@router.get("/region/{region_name}")
async def get_etfs_by_region(region_name: str):
    """
    Obtiene el estado de los ETFs para una región específica.
    Institutional grade data via Tiingo bulk quotes.
    """
    if region_name not in ETF_UNIVERSE:
        raise HTTPException(status_code=404, detail="Region no encontrada")
        
    global _ETF_CACHE, _LAST_FETCH
    current_time = time.time()
    
    # Cache valid for 60 seconds per region
    if region_name in _ETF_CACHE and (current_time - _LAST_FETCH.get(region_name, 0) < 60):
        return {
            "status": "success",
            "region": region_name,
            "categories": _ETF_CACHE[region_name],
            "source": "cache"
        }

    client = _get_tiingo()
    categories = ETF_UNIVERSE[region_name]
    
    all_tickers = []
    for t_list in categories.values():
        all_tickers.extend(t_list)
        
    try:
        # 1. Fetch bulk quotes
        quotes = await run_in_threadpool(client.get_bulk_quotes, all_tickers)
        
        # 2. Fetch bulk metadata (names, sectors)
        meta_map = await run_in_threadpool(client.get_bulk_metadata, all_tickers)
        
        async def _enrich_simple(ticker):
            # Fetch logo and fees (fees are slower, we might skip if it fails)
            logo_task = run_in_threadpool(client.get_logo_url, ticker)
            fees_task = run_in_threadpool(client.get_etf_fees, ticker)
            
            try:
                logo, fees = await asyncio.gather(logo_task, fees_task)
            except:
                logo, fees = "", {}
            
            quote = quotes.get(ticker.upper(), {})
            meta = meta_map.get(ticker.upper(), {})
            
            # Expense ratio from fees
            expense_ratio = (fees.get("expenseRatio", 0) * 100) if fees and fees.get("expenseRatio") else None
            
            return {
                "symbol": ticker.upper(),
                "name": meta.get("name", ticker),
                "image": logo,
                "price": quote.get("price", 0),
                "change_amount": quote.get("change", 0),
                "change_percent": quote.get("change_percent", 0),
                "volume": quote.get("volume", 0),
                "expense_ratio": expense_ratio,
                "fees_description": fees.get("feeDescription") if fees else "Standard ETF"
            }
            
        # Parallel enrichment
        results = await asyncio.gather(*[_enrich_simple(t) for t in all_tickers])
        
        # Group back into sub-categories
        results_by_cat = {}
        for cat, t_list in categories.items():
            results_by_cat[cat] = [r for r in results if r["symbol"] in t_list]
            
        # Update Cache
        _ETF_CACHE[region_name] = results_by_cat
        _LAST_FETCH[region_name] = current_time
            
        return {
            "status": "success",
            "region": region_name,
            "categories": results_by_cat,
            "source": "tiingo_bulk_optimized"
        }
    except Exception as e:
        logger.error(f"Error fetching ETFs for region {region_name}: {e}")
        if region_name in _ETF_CACHE:
            return {
                "status": "success", "region": region_name, 
                "categories": _ETF_CACHE[region_name], "note": "stale cache"
            }
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        client.close()
