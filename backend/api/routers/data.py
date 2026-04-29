"""Data router — unified historical market data endpoint."""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect

from backend.api.services.data_core import DataCore, TiingoAPIError
from backend.api.services.macro_adapter import DataNotAvailableError

logger = logging.getLogger(__name__)

router = APIRouter()

# Shared DataCore instance (created once, reused across requests)
_data_core = DataCore()

# ISO 8601 date pattern (YYYY-MM-DD)
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Timeout for upstream data fetching (seconds)
_UPSTREAM_TIMEOUT: float = 15.0


def _validate_date(value: str, param_name: str) -> None:
    """Raise HTTP 422 if *value* is not a valid ISO 8601 date (YYYY-MM-DD)."""
    if not _ISO_DATE_RE.match(value):
        raise HTTPException(
            status_code=422,
            detail=f"Formato de fecha inválido. Use ISO 8601 (YYYY-MM-DD)",
        )
    # Also verify it's a real calendar date
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=f"Formato de fecha inválido. Use ISO 8601 (YYYY-MM-DD)",
        )


@router.get("/historical")
async def get_historical(
    tickers: str = Query(..., description="Comma-separated list of tickers"),
    start_date: str = Query(..., description="Start date in ISO 8601 (YYYY-MM-DD)"),
    end_date: str = Query(..., description="End date in ISO 8601 (YYYY-MM-DD)"),
    frequency: str = Query("daily", description="Data frequency: daily, weekly, monthly"),
) -> dict:
    """Return historical OHLCV data for the requested tickers.

    Response format::

        {
            "data": {
                "AAPL": [{"date": "...", "open": ..., ...}, ...],
                ...
            },
            "source": {
                "AAPL": "tiingo",
                ...
            }
        }
    """
    # --- Validate tickers ---
    ticker_list = [t.strip() for t in tickers.split(",") if t.strip()]
    if not ticker_list:
        raise HTTPException(
            status_code=422,
            detail="El parámetro 'tickers' es requerido",
        )

    # --- Validate dates ---
    _validate_date(start_date, "start_date")
    _validate_date(end_date, "end_date")

    # --- Fetch data with timeout ---
    try:
        results = await asyncio.wait_for(
            _data_core.get_historical(ticker_list, start_date, end_date, frequency),
            timeout=_UPSTREAM_TIMEOUT,
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Upstream timeout")
    except TiingoAPIError as exc:
        status = 504 if exc.status_code == 504 else 502
        raise HTTPException(status_code=status, detail=exc.message)
    except DataNotAvailableError as exc:
        raise HTTPException(
            status_code=404,
            detail=f"Data not available for ticker '{exc.ticker}' from provider '{exc.provider}'",
        )

    # --- Build response ---
    data: dict[str, list[dict]] = {}
    source: dict[str, str] = {}

    for ticker, (df, src) in results.items():
        # Convert DataFrame rows to JSON-serializable dicts
        records = df.to_dict(orient="records")
        # Ensure dates are ISO strings
        for record in records:
            if hasattr(record.get("date"), "isoformat"):
                record["date"] = record["date"].isoformat()
        data[ticker] = records
        source[ticker] = src

    return {"data": data, "source": source}


@router.websocket("/ws/live-prices")
async def live_prices(ws: WebSocket) -> None:
    """WebSocket endpoint for live price streaming via DataCore fan-out."""
    await ws.accept()
    try:
        # Wait for subscription message with tickers
        data = await ws.receive_json()
        tickers = data.get("tickers", [])
        await _data_core.subscribe_live(tickers, ws)
        # Keep connection alive — client can send ping/updates
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await _data_core.unsubscribe(ws)
