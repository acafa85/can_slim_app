from fastapi import APIRouter, HTTPException, Query
import logging
import os
from datetime import datetime, timedelta
from typing import Optional, List
from src.api_clients.tiingo_client import TiingoClient
from backend.api.services.dividend_analyzer import DividendAnalyzer

logger = logging.getLogger(__name__)

router = APIRouter()

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

# Canasta institucional de dividendos expandida (Aristócratas, Kings y Tech Yield)
INSTITUTIONAL_DIVIDEND_TICKERS = [
    # Aristócratas y Blue Chips
    "JNJ", "PG", "KO", "PEP", "CVX", "XOM", "T", "VZ", "ABBV", "MRK", 
    "MCD", "WMT", "IBM", "MMM", "MO", "PM", "O", "HD", "LOW", "CAT",
    "DE", "SYY", "TGT", "ABT", "GPC", "NUE", "SPGI", "ED", "EMR", "DOV",
    # Tech Yielders
    "MSFT", "AAPL", "AVGO", "TXN", "INTC", "CSCO", "ORCL", "IBM", "QCOM",
    # Financials
    "JPM", "BAC", "WFC", "GS", "MS", "BLK", "BX", "SCHW",
    # ETFs
    "SPY", "DIA", "QQQ", "SCHD", "VYM", "VIG", "DGRO", "NOBL"
]

def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)

@router.get("/calendar")
async def get_dividend_calendar(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100)
):
    """
    Obtiene el calendario de dividendos institucional enriquecido.
    Analiza crecimiento, consistencia y yield real.
    """
    client = _get_tiingo()
    analyzer = DividendAnalyzer(client)
    
    if not start_date:
        # Buscamos desde hace 7 días hasta 45 días en el futuro
        start_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    
    if not end_date:
        end_date = (datetime.now() + timedelta(days=45)).strftime("%Y-%m-%d")
    
    try:
        results = await analyzer.get_enhanced_calendar(
            INSTITUTIONAL_DIVIDEND_TICKERS, 
            start_date, 
            end_date
        )
        
        # Ordenar por ex-date (más cercanos primero)
        # Filtrar los que no tienen exDate
        valid_results = [r for r in results if r.get("exDate")]
        valid_results.sort(key=lambda x: x["exDate"])
        
        return {
            "status": "success",
            "count": len(valid_results),
            "data": valid_results[:limit],
            "period": {"start": start_date, "end": end_date},
            "source": "tiingo_institutional_analyzer"
        }
    except Exception as e:
        logger.exception("Error in get_dividend_calendar")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        client.close()

@router.get("/summary")
async def get_dividend_summary():
    """
    Resumen ejecutivo de dividendos: Yield promedio, mayores crecimientos y próximos pagos clave.
    """
    # Esta es una versión simplificada que podría usarse para un widget en el dashboard
    client = _get_tiingo()
    try:
        # Tomamos una muestra representativa
        tickers = ["JNJ", "MSFT", "O", "SCHD", "AAPL", "XOM"]
        analyzer = DividendAnalyzer(client)
        start = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        end = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
        
        data = await analyzer.get_enhanced_calendar(tickers, start, end)
        
        return {
            "status": "success",
            "featured": data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        client.close()

