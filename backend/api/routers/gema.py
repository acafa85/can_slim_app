from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
import logging
from typing import List, Dict, Any, Optional
from src.analysis.gem_finder import (
    get_universe_tickers, 
    screen_for_gems_fast, 
    STOCK_UNIVERSES, 
    UNIVERSE_FILTER_PROFILES,
    get_recommended_filters
)
from src.data_pipeline import DataPipeline

logger = logging.getLogger(__name__)
router = APIRouter()

def _get_pipeline():
    return DataPipeline()

@router.get("/universes")
async def get_universes():
    """Obtiene los universos de mercado disponibles para el screener de Gemas."""
    return [
        {
            "id": key,
            "name": val["name"],
            "description": val["description"],
            "profile": UNIVERSE_FILTER_PROFILES.get(key, {})
        }
        for key, val in STOCK_UNIVERSES.items()
    ]

@router.get("/screen/{universe_key}")
async def screen_gems(
    universe_key: str, 
    min_price: Optional[float] = None,
    min_market_cap: Optional[float] = None,
    days_lookback: int = 22
):
    """Ejecuta el screener de La Gema para un universo específico."""
    try:
        pipeline = _get_pipeline()
        
        # Obtener tickers del universo
        tickers = await run_in_threadpool(get_universe_tickers, universe_key)
        
        # Obtener filtros recomendados si no se proporcionan
        rec_filters = get_recommended_filters(universe_key)
        
        f_min_price = min_price if min_price is not None else rec_filters.get("min_price", 10.0)
        f_min_market_cap = min_market_cap if min_market_cap is not None else rec_filters.get("min_market_cap", 500_000_000)
        
        # Ejecutar screener RÁPIDO
        results = await run_in_threadpool(
            screen_for_gems_fast,
            tickers=tickers,
            pipeline=pipeline,
            days_to_lookback=days_lookback,
            min_price=f_min_price,
            min_market_cap=f_min_market_cap
        )
        
        # Filtrar solo los que son "Gemas" o tienen score alto para mostrar algo interesante
        gems = [r for r in results if r.get("is_gem") or r.get("final_score", 0) > 60]
        
        return {
            "status": "success",
            "universe": universe_key,
            "count": len(gems),
            "results": gems[:50]  # Limitar a top 50
        }
    except Exception as e:
        logger.error(f"Error en screener de gemas para {universe_key}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
