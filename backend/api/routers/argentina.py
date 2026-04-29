from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from backend.api.cache_warmer import get_cached
from src.api_clients.dolar_api_client import DolarApiClient

router = APIRouter()

@router.get("/metrics")
async def get_argentina_metrics():
    """Argentina metrics — Powered by DolarAPI."""
    cached = get_cached("argentina_metrics")
    if cached is not None:
        return cached

    try:
        client = DolarApiClient()
        rates = await run_in_threadpool(client.get_all_rates)
        await run_in_threadpool(client.close)
        
        return {
            "status": "success",
            "source": "DolarAPI",
            "dolares": rates,
            "merval": {"price": 0, "change": "0%"}, # TODO: Add Merval if needed
            "bcra": {"inflation_monthly": "N/D", "reserves_usd": "N/D", "date": "N/D"}
        }
    except Exception as e:
        return {
            "status": "error",
            "detail": str(e),
            "note": "Error consultando DolarAPI.",
            "merval": {"price": 0, "change": "0%"},
            "bcra": {"inflation_monthly": "N/D", "reserves_usd": "N/D", "date": "N/D"}
        }
