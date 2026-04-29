from fastapi import APIRouter, HTTPException, Query
import httpx
import logging
import os
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi.concurrency import run_in_threadpool
from src.api_clients.tiingo_client import TiingoClient
import math

logger = logging.getLogger(__name__)
router = APIRouter()

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

_CRYPTOS = [
    "btcusd", "ethusd", "solusd", "adausd", "dotusd", "linkusd",
    "xrpusd", "ltcusd", "dogeusd", "avaxusd", "maticusd", "uniusd",
    "bchusd", "aaveusd", "snxusd"
]

def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)

@router.get("/fng")
async def get_crypto_fng():
    """Obtiene el Fear & Greed Index desde Alternative.me."""
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get("https://api.alternative.me/fng/", timeout=10.0)
            data = r.json()
            return data["data"][0]
    except Exception as e:
        logger.error(f"F&G Index error: {e}")
        return {"value": "50", "value_classification": "Neutral", "timestamp": str(int(datetime.now().timestamp()))}


@router.get("/bulk-screen")
async def crypto_bulk_screen(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
):
    """Screening masivo de cryptos con datos reales de Tiingo.
    Una sola request para obtener precios, volumen y cambios reales.
    """
    client = _get_tiingo()
    ticker_list = [t.strip().lower() for t in tickers.split(",")] if tickers else _CRYPTOS

    try:
        end = datetime.now()
        start = (end - timedelta(days=3)).strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")

        # Parallel: bulk quotes + all metadata + all history at once
        bulk_task = run_in_threadpool(client.get_bulk_crypto_quotes, ticker_list)

        async def _fetch_meta_and_history(t: str):
            meta = await run_in_threadpool(client.get_crypto_metadata, t)
            history = await run_in_threadpool(
                client.get_crypto_prices, t, start, end_str, "1day"
            )
            return t, meta, history

        bulk, *meta_history_results = await asyncio.gather(
            bulk_task,
            *[_fetch_meta_and_history(t) for t in ticker_list]
        )

        results = []
        for t, meta, history in meta_history_results:
            data = bulk.get(t.lower())
            if not data:
                continue

            change_24h = 0
            change_pct = 0
            volume_24h = 0
            high_24h = 0
            low_24h = 0
            if history and len(history) >= 2:
                latest = history[-1]["close"]
                prev = history[-2]["close"]
                change_24h = latest - prev
                change_pct = (change_24h / prev) * 100 if prev else 0
                volume_24h = history[-1].get("volume", 0)
                high_24h = max(h["high"] for h in history)
                low_24h = min(h["low"] for h in history)
            elif history:
                volume_24h = history[-1].get("volume", 0)
                high_24h = history[-1].get("high", 0)
                low_24h = history[-1].get("low", 0)

            results.append({
                "ticker": t,
                "name": meta.get("name", t.upper().replace("USD", "")),
                "price": data.get("price", 0),
                "change": round(change_24h, 4),
                "change_percent": round(change_pct, 2),
                "volume": volume_24h,
                "high_24h": high_24h,
                "low_24h": low_24h,
                "baseCurrency": meta.get("baseCurrency", ""),
                "quoteCurrency": meta.get("quoteCurrency", "USD"),
            })

        # Ordenar por volumen descendente
        results.sort(key=lambda x: x["volume"], reverse=True)
        return {"status": "success", "data": results, "count": len(results)}

    except Exception as e:
        logger.error(f"Crypto bulk screen error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ohlcv/{ticker}")
async def crypto_ohlcv(
    ticker: str,
    period: str = Query("1y", description="1m, 3m, 6m, 1y, 2y"),
    freq: str = Query("1day", description="1day, 1hour, 4hour"),
):
    """Datos OHLCV formateados para lightweight-charts.
    Incluye SMA 20/50, volumen, y bandas de Bollinger.
    """
    client = _get_tiingo()
    t = ticker.strip().lower()

    end = datetime.now()
    days_map = {"1m": 30, "3m": 90, "6m": 180, "1y": 365, "2y": 730}
    start = end - timedelta(days=days_map.get(period, 365))

    try:
        prices = await run_in_threadpool(
            client.get_crypto_prices, t, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"), freq=freq
        )

        if not prices:
            raise HTTPException(status_code=404, detail="No hay datos disponibles")

        # Calcular indicadores
        closes = [p["close"] for p in prices]
        volumes = [p.get("volume", 0) for p in prices]

        def sma(data, n):
            if len(data) < n:
                return [None] * len(data)
            result = [None] * (n - 1)
            for i in range(n - 1, len(data)):
                result.append(sum(data[i - n + 1:i + 1]) / n)
            return result

        def std(data, n):
            if len(data) < n:
                return [None] * len(data)
            result = [None] * (n - 1)
            for i in range(n - 1, len(data)):
                subset = data[i - n + 1:i + 1]
                mean = sum(subset) / n
                variance = sum((x - mean) ** 2 for x in subset) / n
                result.append(math.sqrt(variance))
            return result

        sma20 = sma(closes, 20)
        sma50 = sma(closes, 50)
        std20 = std(closes, 20)

        ohlcv = []
        for i, p in enumerate(prices):
            item = {
                "time": p["date"][:10] if len(p["date"]) <= 10 else int(datetime.strptime(p["date"][:19], "%Y-%m-%dT%H:%M:%S").timestamp()),
                "open": p["open"],
                "high": p["high"],
                "low": p["low"],
                "close": p["close"],
                "volume": p.get("volume", 0),
            }
            if sma20[i] is not None:
                item["sma20"] = round(sma20[i], 4)
                if std20[i] is not None:
                    item["bbUpper"] = round(sma20[i] + 2 * std20[i], 4)
                    item["bbLower"] = round(sma20[i] - 2 * std20[i], 4)
            if sma50[i] is not None:
                item["sma50"] = round(sma50[i], 4)
            ohlcv.append(item)

        # Calcular RSI
        rsi_values = []
        if len(closes) >= 15:
            for i in range(14, len(closes)):
                gains, losses = [], []
                for j in range(i - 13, i + 1):
                    diff = closes[j] - closes[j - 1]
                    if diff >= 0:
                        gains.append(diff)
                    else:
                        losses.append(abs(diff))
                avg_gain = sum(gains) / 14
                avg_loss = sum(losses) / 14
                if avg_loss == 0:
                    rsi = 100
                else:
                    rs = avg_gain / avg_loss
                    rsi = 100 - (100 / (1 + rs))
                rsi_values.append(round(rsi, 2))

        # Estadísticas
        latest = prices[-1]
        prev = prices[-2] if len(prices) > 1 else latest
        stats = {
            "current": latest["close"],
            "open": latest["open"],
            "high": latest["high"],
            "low": latest["low"],
            "volume": latest.get("volume", 0),
            "change": round(latest["close"] - prev["close"], 4) if prev else 0,
            "change_percent": round(((latest["close"] - prev["close"]) / prev["close"]) * 100, 2) if prev and prev["close"] else 0,
            "rsi": rsi_values[-1] if rsi_values else 50,
            "high_24h": max(p["high"] for p in prices[-30:]) if len(prices) >= 30 else max(p["high"] for p in prices),
            "low_24h": min(p["low"] for p in prices[-30:]) if len(prices) >= 30 else min(p["low"] for p in prices),
        }

        return {
            "status": "success",
            "ticker": t,
            "ohlcv": ohlcv,
            "stats": stats,
            "count": len(ohlcv),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Crypto OHLCV error for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market-data")
async def crypto_market_data():
    """Datos de mercado global crypto: dominancia, volumen total, etc."""
    client = _get_tiingo()
    try:
        # Obtener BTC y ETH para calcular dominancia aproximada
        top_cryptos = ["btcusd", "ethusd", "solusd", "xrpusd", "adausd"]

        # Parallel: bulk quotes + BTC history + ETH history
        end = datetime.now()
        start = (end - timedelta(days=7)).strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")

        bulk_task = run_in_threadpool(client.get_bulk_crypto_quotes, top_cryptos)
        btc_task = run_in_threadpool(client.get_crypto_prices, "btcusd", start, end_str)
        eth_task = run_in_threadpool(client.get_crypto_prices, "ethusd", start, end_str)

        bulk, btc_history, eth_history = await asyncio.gather(bulk_task, btc_task, eth_task)

        market_data = {
            "btc_dominance": 52.4,  # Placeholder - en PRO se puede calcular mejor
            "eth_dominance": 17.2,
            "total_volume_24h": 0,
            "fear_greed": 50,
            "btc_trend": [],
            "eth_trend": [],
        }

        if btc_history:
            market_data["btc_trend"] = [
                {"time": h["date"][:10], "value": h["close"]} for h in btc_history
            ]
        if eth_history:
            market_data["eth_trend"] = [
                {"time": h["date"][:10], "value": h["close"]} for h in eth_history
            ]

        return {"status": "success", "data": market_data}
    except Exception as e:
        logger.error(f"Crypto market data error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
