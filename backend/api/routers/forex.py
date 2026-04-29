from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
import os
import math
from datetime import datetime, timedelta
from typing import List, Optional
from src.api_clients.tiingo_client import TiingoClient

router = APIRouter()

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

_MAJORS = ["USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "NZD"]
_MAJOR_PAIRS = [
    "eurusd", "gbpusd", "usdjpy", "audusd", "usdcad", "usdchf", "nzdusd",
    "eurjpy", "gbpjpy", "eurgbp", "euraud", "gbpaud", "usdars", "usdmxn"
]

def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)

@router.get("/top")
async def get_forex_top(tickers: Optional[str] = None):
    """Obtiene las cotizaciones actuales de los pares de Forex más importantes."""
    client = _get_tiingo()
    ticker_list = tickers.split(",") if tickers else _MAJOR_PAIRS
    try:
        data = await run_in_threadpool(client.get_fx_top, ticker_list)
        return {"status": "success", "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history/{ticker}")
async def get_forex_history(
    ticker: str, 
    start_date: Optional[str] = None, 
    end_date: Optional[str] = None,
    freq: str = "1day"
):
    """Obtiene el historial de precios para un par de divisas específico."""
    client = _get_tiingo()
    try:
        data = await run_in_threadpool(client.get_fx_prices, ticker, start_date, end_date, freq)
        return {"status": "success", "ticker": ticker.upper(), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ohlcv/{ticker}")
async def get_forex_ohlcv(
    ticker: str,
    period: str = Query("6m", description="1m, 3m, 6m, 1y"),
    freq: str = Query("1day", description="1day, 1hour, 4hour"),
):
    """Datos OHLCV formateados para lightweight-charts con indicadores."""
    client = _get_tiingo()
    t = ticker.strip().lower()

    end = datetime.now()
    days_map = {"1m": 30, "3m": 90, "6m": 180, "1y": 365}
    start = end - timedelta(days=days_map.get(period, 180))

    try:
        prices = await run_in_threadpool(
            client.get_fx_prices, t, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"), freq
        )

        if not prices:
            raise HTTPException(status_code=404, detail="No hay datos disponibles")

        closes = [p["close"] for p in prices]

        def sma(data, n):
            if len(data) < n:
                return [None] * len(data)
            result = [None] * (n - 1)
            for i in range(n - 1, len(data)):
                result.append(sum(data[i - n + 1:i + 1]) / n)
            return result

        sma20 = sma(closes, 20)
        sma50 = sma(closes, 50)

        ohlcv = []
        for i, p in enumerate(prices):
            item = {
                "time": p["date"][:10],
                "open": p["open"],
                "high": p["high"],
                "low": p["low"],
                "close": p["close"],
            }
            if sma20[i] is not None:
                item["sma20"] = round(sma20[i], 6)
            if sma50[i] is not None:
                item["sma50"] = round(sma50[i], 6)
            ohlcv.append(item)

        # RSI
        rsi = 50
        if len(closes) >= 15:
            gains, losses = [], []
            for j in range(1, 15):
                diff = closes[-j] - closes[-j - 1]
                if diff >= 0:
                    gains.append(diff)
                else:
                    losses.append(abs(diff))
            avg_gain = sum(gains) / 14
            avg_loss = sum(losses) / 14
            if avg_loss > 0:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))

        # ATR(14)
        atr = 0
        if len(prices) >= 15:
            trs = []
            for i in range(-14, 0):
                high = prices[i]["high"]
                low = prices[i]["low"]
                prev_close = prices[i - 1]["close"] if i > -len(prices) else prices[i]["close"]
                tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
                trs.append(tr)
            atr = sum(trs) / len(trs)

        latest = prices[-1]
        prev = prices[-2] if len(prices) > 1 else latest

        stats = {
            "current": latest["close"],
            "open": latest["open"],
            "high": latest["high"],
            "low": latest["low"],
            "change": round(latest["close"] - prev["close"], 6),
            "change_percent": round(((latest["close"] - prev["close"]) / prev["close"]) * 100, 3) if prev and prev["close"] else 0,
            "rsi": round(rsi, 2),
            "atr14": round(atr, 6),
        }

        return {
            "status": "success",
            "ticker": t.upper(),
            "ohlcv": ohlcv,
            "stats": stats,
            "count": len(ohlcv),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/strength")
async def get_currency_strength():
    """Calcula la fuerza relativa de cada divisa mayor basada en sus pares.
    Usa USD como pivot. Fuerza > 50 = fuerte, < 50 = débil.
    """
    client = _get_tiingo()
    try:
        quotes = await run_in_threadpool(client.get_fx_top, _MAJOR_PAIRS)

        # Inicializar fuerzas
        strength = {curr: 0.0 for curr in _MAJORS}
        counts = {curr: 0 for curr in _MAJORS}

        for q in quotes:
            pair = q["ticker"].upper()
            if len(pair) != 6:
                continue
            base = pair[:3]
            quote = pair[3:]
            mid = q.get("midPrice", 0)
            if mid == 0:
                continue

            # Para pares contra USD
            if quote == "USD":
                # Si EURUSD = 1.08, EUR está debilitado (por debajo de 1.5)
                # Normalizar: strength = (mid / 1.5) * 50  (aprox)
                strength[base] += min(mid / 1.5, 2.0) * 50
                counts[base] += 1
                strength["USD"] += (1 / mid) / 1.5 * 50
                counts["USD"] += 1
            elif base == "USD":
                # Si USDJPY = 150, JPY está débil
                # Invertir: 1/mid
                inv = 1 / mid
                strength[quote] += min(inv / 0.01, 2.0) * 50
                counts[quote] += 1
                strength["USD"] += min(mid / 100, 2.0) * 50
                counts["USD"] += 1
            else:
                # Cruces: calcular fuerza relativa indirectamente
                # EURJPY = EURUSD * USDJPY
                # La fuerza relativa del cruce refleja diferencia
                strength[base] += 50
                strength[quote] += 50
                counts[base] += 1
                counts[quote] += 1

        # Normalizar
        result = {}
        for curr in _MAJORS:
            if counts[curr] > 0:
                result[curr] = round(min(max(strength[curr] / counts[curr], 10), 90), 1)
            else:
                result[curr] = 50.0

        # Ordenar por fuerza
        sorted_result = dict(sorted(result.items(), key=lambda x: x[1], reverse=True))

        return {"status": "success", "strength": sorted_result, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions")
async def get_market_sessions():
    """Estado actual de las sesiones de mercado forex."""
    now = datetime.utcnow()
    weekday = now.weekday()

    # Horarios UTC de apertura/cierre
    sessions = {
        "Sydney": {"open": 21, "close": 6, "next_day_close": True},
        "Tokyo": {"open": 0, "close": 9, "next_day_close": False},
        "London": {"open": 7, "close": 16, "next_day_close": False},
        "New York": {"open": 12, "close": 21, "next_day_close": False},
    }

    result = {}
    for name, sched in sessions.items():
        hour = now.hour
        is_open = False
        progress = 0

        if sched["next_day_close"]:
            # Sydney: 21:00 - 06:00 (next day)
            if hour >= sched["open"] or hour < sched["close"]:
                is_open = True
                if hour >= sched["open"]:
                    elapsed = hour - sched["open"]
                else:
                    elapsed = (24 - sched["open"]) + hour
                total = (24 - sched["open"]) + sched["close"]
                progress = (elapsed / total) * 100
        else:
            if sched["open"] <= hour < sched["close"]:
                is_open = True
                elapsed = hour - sched["open"]
                total = sched["close"] - sched["open"]
                progress = (elapsed / total) * 100

        # Fin de semana = cerrado
        if weekday >= 5:
            is_open = False
            progress = 0

        result[name] = {
            "is_open": is_open,
            "progress": round(progress, 1),
            "hours_remaining": round(((100 - progress) / 100) * (sched["close"] - sched["open"] if not sched["next_day_close"] else 9), 1) if is_open else 0,
            "local_time": now.strftime("%H:%M UTC"),
        }

    return {"status": "success", "sessions": result, "is_weekend": weekday >= 5}

@router.get("/major-crosses")
async def get_major_crosses():
    """Genera una matriz de cruces de divisas principales."""
    client = _get_tiingo()
    try:
        data = await run_in_threadpool(client.get_fx_top, _MAJOR_PAIRS)
        return {"status": "success", "data": data, "majors": _MAJORS}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
