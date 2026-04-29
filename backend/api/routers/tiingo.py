"""Tiingo Router — Endpoints profesionales para datos primarios de Tiingo.

Incluye: Quotes EOD, Fundamentals, News, Search, Screener y Crypto.
Diseñado para ser la fuente primaria de la app Mango.io.
"""

import asyncio
import os
import logging
from typing import Any, Optional
from datetime import datetime, timedelta

import httpx
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from src.api_clients.tiingo_client import TiingoClient, TiingoWSClient
from backend.api.schemas import ScreenerItem
from backend.api.rate_limiter import tiingo_limiter
from backend.api.sanitizers import sanitize_float, sanitize_ticker
from backend.api.tiingo_executor import run_tiingo_sync, TIINGO_OP_TIMEOUT

logger = logging.getLogger(__name__)
router = APIRouter()

TIINGO_API_KEY = os.getenv("TIINGO_API", "")
USE_TIINGO_PRIMARY = os.getenv("USE_TIINGO_PRIMARY", "true").lower() == "true"

# ── Schemas adicionales ──────────────────────────────────────────────

class TiingoQuoteResponse(BaseModel):
    ticker: str
    price: float
    open: float
    high: float
    low: float
    volume: int
    change: float
    change_percent: float
    date: str
    source: str = "tiingo"

class TiingoFundamentalsResponse(BaseModel):
    ticker: str
    income_statement_annual: list[dict]
    income_statement_quarterly: list[dict]
    balance_sheet_annual: list[dict]
    balance_sheet_quarterly: list[dict]
    cash_flow_annual: list[dict]
    cash_flow_quarterly: list[dict]
    daily_metrics: list[dict]

class TiingoNewsItem(BaseModel):
    title: str
    description: Optional[str] = None
    url: str
    publishedDate: str
    source: str
    tickers: list[str]
    tags: list[str]
    sentiment: Optional[dict] = None

class TiingoSearchResult(BaseModel):
    ticker: str
    name: str
    exchange: Optional[str] = None
    assetType: str
    priceCurrency: Optional[str] = None
    permaTicker: Optional[str] = None
    openFIGI: Optional[str] = None
    isActive: bool = True

class TiingoCryptoPrice(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    tradesDone: int

class TiingoCryptoResponse(BaseModel):
    ticker: str
    name: str
    baseCurrency: str
    quoteCurrency: str
    exchange: str
    prices: list[TiingoCryptoPrice]

class TiingoScreenerItem(BaseModel):
    ticker: str
    name: str
    sector: str
    price: float
    change_percent: float
    volume: int
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None


# ── Helper para obtener cliente ──────────────────────────────────────

_TIINGO_TIMEOUT = 30  # seconds (Requirement 10.2)


def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)


async def _tiingo_call(func, *args, **kwargs):
    """Acquire rate limiter, run *func* in bounded executor with 30s timeout.

    Raises ``HTTPException(504)`` on timeout.
    """
    await tiingo_limiter.acquire()
    return await run_tiingo_sync(func, *args, **kwargs)


# ── Quotes ───────────────────────────────────────────────────────────

@router.get("/quote/{ticker}", response_model=TiingoQuoteResponse)
async def tiingo_quote(ticker: str):
    """Última cotización EOD desde Tiingo."""
    ticker = sanitize_ticker(ticker)

    try:
        client = _get_tiingo()
        latest = await _tiingo_call(client.get_latest_price, ticker)
        if latest:
            price = latest.get("close", 0)
            open_p = latest.get("open", price)
            change = price - open_p
            change_pct = (change / open_p * 100) if open_p else 0
            return TiingoQuoteResponse(
                ticker=ticker,
                price=sanitize_float(round(price, 2)) or 0,
                open=sanitize_float(round(open_p, 2)) or 0,
                high=sanitize_float(round(latest.get("high", price), 2)) or 0,
                low=sanitize_float(round(latest.get("low", price), 2)) or 0,
                volume=int(latest.get("volume", 0)),
                change=sanitize_float(round(change, 2)) or 0,
                change_percent=sanitize_float(round(change_pct, 2)) or 0,
                date=latest.get("date", ""),
                source="tiingo",
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("Tiingo quote failed for %s: %s", ticker, e)
        raise HTTPException(status_code=500, detail="No se pudo obtener cotización")


@router.get("/history/{ticker}")
async def tiingo_history(
    ticker: str,
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    period: str = Query("2y", description="1y,2y,5y (solo si no se pasan fechas)"),
):
    """Historial de precios EOD."""
    ticker = sanitize_ticker(ticker)

    if not start_date or not end_date:
        end = datetime.now()
        if period == "1y":
            start = end - timedelta(days=365)
        elif period == "5y":
            start = end - timedelta(days=1825)
        else:
            start = end - timedelta(days=730)
        start_date = start.strftime("%Y-%m-%d")
        end_date = end.strftime("%Y-%m-%d")

    try:
        client = _get_tiingo()
        prices = await _tiingo_call(client.get_eod_prices, ticker, start_date, end_date)
        return {"ticker": ticker, "prices": prices, "count": len(prices), "source": "tiingo"}
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("Tiingo history failed for %s: %s", ticker, e)
        raise HTTPException(status_code=500, detail=f"Historial no disponible: {e}")


# ── Fundamentals ─────────────────────────────────────────────────────

@router.get("/fundamentals/{ticker}", response_model=TiingoFundamentalsResponse)
async def tiingo_fundamentals(ticker: str):
    """Bundle completo de fundamentales desde Tiingo."""
    ticker = sanitize_ticker(ticker)

    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            bundle = await _tiingo_call(client.get_fundamentals_bundle, ticker)
            return TiingoFundamentalsResponse(
                ticker=ticker,
                income_statement_annual=bundle.get("income_statement_annual", []),
                income_statement_quarterly=bundle.get("income_statement_quarterly", []),
                balance_sheet_annual=bundle.get("balance_sheet_annual", []),
                balance_sheet_quarterly=bundle.get("balance_sheet_quarterly", []),
                cash_flow_annual=bundle.get("cash_flow_annual", []),
                cash_flow_quarterly=bundle.get("cash_flow_quarterly", []),
                daily_metrics=bundle.get("daily_metrics", []),
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo fundamentals failed for %s: %s", ticker, e)

    raise HTTPException(status_code=503, detail="Tiingo no disponible y no hay fallback para fundamentales completos")


@router.get("/fundamentals/{ticker}/daily")
async def tiingo_fundamentals_daily(ticker: str):
    """Métricas diarias (marketCap, PE, etc.)."""
    ticker = sanitize_ticker(ticker)
    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            metrics = await _tiingo_call(client.get_fundamentals_daily, ticker)
            return {"ticker": ticker, "metrics": metrics, "source": "tiingo"}
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo daily metrics failed for %s: %s", ticker, e)
    raise HTTPException(status_code=503, detail="Tiingo no disponible")


# ── News ─────────────────────────────────────────────────────────────

@router.get("/news", response_model=list[TiingoNewsItem])
async def tiingo_news(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
    limit: int = Query(20, ge=1, le=100),
):
    """Noticias desde Tiingo. Filtrables por tickers."""
    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            ticker_list = [sanitize_ticker(t) for t in tickers.split(",") if t.strip()] if tickers else None
            news = await _tiingo_call(client.get_news, tickers=ticker_list, limit=limit)
            return [TiingoNewsItem(**n) for n in news]
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo news failed: %s", e)

    raise HTTPException(status_code=503, detail="Tiingo news no disponible")


# ── Search ───────────────────────────────────────────────────────────

@router.get("/search", response_model=list[TiingoSearchResult])
async def tiingo_search(
    query: str = Query(..., min_length=1, max_length=50),
    limit: int = Query(10, ge=1, le=50),
    exact: bool = Query(False, description="Búsqueda exacta por ticker"),
    include_delisted: bool = Query(False, description="Incluir activos delistados"),
):
    """Búsqueda avanzada de tickers, ETFs y cryptos con metadata profunda (FIGI, PermaTicker)."""
    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            results = await _tiingo_call(
                client.search_tickers, 
                query, 
                limit=limit, 
                exact_ticker_match=exact,
                include_delisted=include_delisted
            )
            return [TiingoSearchResult(**r) for r in results]
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo search failed: %s", e)
            raise HTTPException(status_code=500, detail=str(e))

    raise HTTPException(status_code=503, detail="Tiingo search no disponible")


@router.get("/search/identify/{ticker}")
async def tiingo_identify(ticker: str):
    """Identificación institucional de un activo: Ticker -> PermaTicker & FIGI.
    Extremadamente útil para asegurar consistencia de datos histórica.
    """
    ticker = sanitize_ticker(ticker)
    try:
        client = _get_tiingo()
        results = await _tiingo_call(client.search_tickers, ticker, limit=1, exact_ticker_match=True)
        if not results:
            # Reintentar sin match exacto por si acaso
            results = await _tiingo_call(client.search_tickers, ticker, limit=1)
        
        if not results:
            raise HTTPException(status_code=404, detail="Activo no identificado")
            
        return {
            "query": ticker,
            "identity": results[0],
            "timestamp": datetime.now().isoformat(),
            "source": "tiingo_utilities_search"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Identify error for %s: %s", ticker, e)
        raise HTTPException(status_code=500, detail=str(e))


# ── Screener ─────────────────────────────────────────────────────────

_SCREENER_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "NFLX", "AMD",
    "BRK.B", "JPM", "V", "MA", "BAC", "WFC",
    "JNJ", "UNH", "PG", "XOM", "WMT", "COST",
    "AVGO", "ORCL", "CRM", "CRWD", "PLTR",
    "MELI", "YPF", "GGAL", "BMA", "CEPU", "PAM", "TGS",
    "COIN", "MSTR", "UBER"
]

@router.get("/screener")
async def tiingo_screener(
    tickers: Optional[str] = Query(None, description="Override default tickers (comma-separated)"),
    max_tickers: int = Query(20, ge=1, le=50),
):
    """Screener profesional usando Tiingo como fuente primaria.
    Free tier safety: max 20 tickers por defecto.
    """
    ticker_list = [sanitize_ticker(t) for t in tickers.split(",") if t.strip()] if tickers else _SCREENER_TICKERS[:max_tickers]
    ticker_list = ticker_list[:max_tickers]

    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            bulk = await _tiingo_call(client.get_bulk_quotes, ticker_list)
            results = []
            for t in ticker_list:
                data = bulk.get(t)
                if not data:
                    continue
                results.append(TiingoScreenerItem(
                    ticker=t,
                    name=data.get("name", t),
                    sector=data.get("sector", ""),
                    price=sanitize_float(round(data.get("price", 0), 2)) or 0,
                    change_percent=sanitize_float(round(data.get("change_percent", 0), 2)) or 0,
                    volume=int(data.get("volume", 0)),
                ))
            return {"tickers": ticker_list, "data": results, "source": "tiingo", "count": len(results)}
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo screener failed: %s", e)
            raise HTTPException(status_code=500, detail=f"Screener error: {e}")


# ── Crypto ───────────────────────────────────────────────────────────

_CRYPTO_TICKERS = [
    "btcusd", "ethusd", "solusd", "adausd", "dotusd", "linkusd",
    "xrpusd", "ltcusd", "dogeusd", "avaxusd", "maticusd", "uniusd",
]

@router.get("/crypto/prices")
async def tiingo_crypto_prices(
    ticker: str = Query(..., description="Ej: btcusd, ethusd"),
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    period: str = Query("1y", description="1y,2y,5y"),
):
    """Precios EOD de crypto desde Tiingo."""
    ticker = sanitize_ticker(ticker).lower()
    if not start_date or not end_date:
        end = datetime.now()
        if period == "1y":
            start = end - timedelta(days=365)
        elif period == "2y":
            start = end - timedelta(days=730)
        else:
            start = end - timedelta(days=365)
        start_date = start.strftime("%Y-%m-%d")
        end_date = end.strftime("%Y-%m-%d")

    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            prices = await _tiingo_call(client.get_crypto_prices, ticker, start_date, end_date)
            meta = await _tiingo_call(client.get_crypto_metadata, ticker)
            return {
                "ticker": ticker,
                "name": meta.get("name", ticker.upper()),
                "baseCurrency": meta.get("baseCurrency", ""),
                "quoteCurrency": meta.get("quoteCurrency", "USD"),
                "prices": prices,
                "count": len(prices),
                "source": "tiingo",
            }
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo crypto failed for %s: %s", ticker, e)

    raise HTTPException(status_code=503, detail="Tiingo crypto no disponible")


@router.get("/crypto/list")
async def tiingo_crypto_list():
    """Lista de cryptos soportadas."""
    return {
        "cryptos": [
            {"ticker": c, "name": c.replace("usd", "").upper() + " / USD"}
            for c in _CRYPTO_TICKERS
        ],
        "source": "tiingo",
    }


@router.get("/crypto/{ticker}")
async def tiingo_crypto_detail(ticker: str):
    """Bundle completo de crypto: metadata + últimos precios."""
    ticker = sanitize_ticker(ticker).lower()
    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            end = datetime.now()
            start = end - timedelta(days=730)
            prices = await _tiingo_call(
                client.get_crypto_prices, ticker, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
            )
            meta = await _tiingo_call(client.get_crypto_metadata, ticker)
            latest = prices[-1] if prices else {}
            prev = prices[-2] if len(prices) > 1 else latest
            change = latest.get("close", 0) - prev.get("close", 0) if prev else 0
            change_pct = (change / prev.get("close", 1) * 100) if prev and prev.get("close") else 0
            return {
                "ticker": ticker,
                "name": meta.get("name", ticker.upper()),
                "baseCurrency": meta.get("baseCurrency", ""),
                "quoteCurrency": meta.get("quoteCurrency", "USD"),
                "exchange": meta.get("exchange", ""),
                "latest": {
                    "price": sanitize_float(latest.get("close", 0)) or 0,
                    "open": sanitize_float(latest.get("open", 0)) or 0,
                    "high": sanitize_float(latest.get("high", 0)) or 0,
                    "low": sanitize_float(latest.get("low", 0)) or 0,
                    "volume": sanitize_float(latest.get("volume", 0)) or 0,
                    "change": sanitize_float(round(change, 2)) or 0,
                    "change_percent": sanitize_float(round(change_pct, 2)) or 0,
                    "date": latest.get("date", ""),
                },
                "history": prices,
                "source": "tiingo",
            }
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo crypto detail failed for %s: %s", ticker, e)

    raise HTTPException(status_code=503, detail="Tiingo crypto no disponible")


@router.get("/crypto/{ticker}/signals")
async def tiingo_crypto_signals(ticker: str):
    """Calcula señales técnicas y predicción simple para crypto."""
    ticker = sanitize_ticker(ticker).lower()
    try:
        client = _get_tiingo()
        # 1. Obtener historial (90 días para indicadores)
        end = datetime.now()
        start = end - timedelta(days=90)
        prices = await _tiingo_call(
            client.get_crypto_prices, ticker, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        )
        
        if not prices:
            raise HTTPException(status_code=404, detail="No hay datos para señales")

        closes = [p["close"] for p in prices]
        
        # 2. Indicadores simples
        def sma(data, n): return sum(data[-n:]) / n if len(data) >= n else data[-1]
        
        sma_20 = sma(closes, 20)
        sma_50 = sma(closes, 50)
        current = closes[-1]
        
        # 3. RSI Simple
        def calculate_rsi(data, n=14):
            if len(data) < n + 1: return 50
            gains, losses = [], []
            for i in range(1, n + 1):
                diff = data[-i] - data[-i-1]
                if diff >= 0: gains.append(diff)
                else: losses.append(abs(diff))
            avg_gain = sum(gains) / n
            avg_loss = sum(losses) / n
            if avg_loss == 0: return 100
            rs = avg_gain / avg_loss
            return 100 - (100 / (1+rs))

        rsi = calculate_rsi(closes)
        
        # 4. Predicción lineal simple (basada en momentum)
        n = 10
        x = list(range(n))
        y = closes[-n:]
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xx = sum(i*i for i in x)
        sum_xy = sum(i*j for i, j in zip(x, y))
        
        m = (n * sum_xy - sum_x * sum_y) / (n * sum_xx - sum_x**2) if (n * sum_xx - sum_x**2) != 0 else 0
        b = (sum_y - m * sum_x) / n
        
        forecast = []
        for i in range(n, n + 7):
            forecast_val = m * i + b
            if rsi > 70: forecast_val *= 0.995
            elif rsi < 30: forecast_val *= 1.005
            forecast.append({
                "day": i - n + 1,
                "price": sanitize_float(round(forecast_val, 2)) or 0
            })

        # 5. Sentimiento desde noticias
        news = await _tiingo_call(client.get_news, tickers=[ticker], limit=10)
        sentiment_score = 0
        sentiment_label = "Neutral"
        
        if news:
            scores = []
            for n_item in news:
                s = n_item.get("sentiment", {})
                score = s.get("sentimentScore", 0)
                scores.append(score)
            
            avg_sentiment = sum(scores) / len(scores) if scores else 0
            sentiment_score = sanitize_float(round(avg_sentiment, 2)) or 0
            if avg_sentiment > 0.2: sentiment_label = "Bullish"
            elif avg_sentiment < -0.2: sentiment_label = "Bearish"

        return {
            "ticker": ticker,
            "indicators": {
                "sma_20": sanitize_float(round(sma_20, 2)) or 0,
                "sma_50": sanitize_float(round(sma_50, 2)) or 0,
                "rsi": sanitize_float(round(rsi, 2)) or 0,
                "trend": "Up" if current > sma_20 else "Down"
            },
            "sentiment": {
                "score": sentiment_score,
                "label": sentiment_label,
                "news_count": len(news)
            },
            "forecast": forecast,
            "recommendation": "BUY" if (current > sma_20 and rsi < 60) else "SELL" if (current < sma_20 and rsi > 40) else "HOLD"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Signals error for %s: %s", ticker, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/crypto/fng")
async def tiingo_crypto_fng():
    """Obtiene el Fear & Greed Index desde Alternative.me."""
    try:
        async with httpx.AsyncClient() as client:
            r = await asyncio.wait_for(
                client.get("https://api.alternative.me/fng/", timeout=10.0),
                timeout=_TIINGO_TIMEOUT,
            )
            data = r.json()
            return data["data"][0]
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="External API timeout")
    except Exception as e:
        logger.error("F&G Index error: %s", e)
        return {"value": "50", "value_classification": "Neutral", "timestamp": str(int(datetime.now().timestamp()))}


@router.get("/crypto/rainbow/{ticker}")
async def tiingo_crypto_rainbow(ticker: str):
    """Genera las bandas del Rainbow Chart para Bitcoin (simplificado)."""
    if sanitize_ticker(ticker).lower() != "btcusd":
        return {"error": "Rainbow chart solo disponible para BTC"}
        
    try:
        client = _get_tiingo()
        # Necesitamos historial largo
        end = datetime.now()
        start = datetime(2010, 7, 1) # Inicio de datos BTC
        prices = await _tiingo_call(
            client.get_crypto_prices, "btcusd", start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        )
        
        if not prices:
            return {"error": "No hay datos suficientes"}

        import math
        
        base_date = datetime(2009, 1, 3)
        
        results = []
        for p in prices[::30]:
            d = datetime.strptime(p["date"][:10], "%Y-%m-%d")
            days = (d - base_date).days
            if days <= 0: continue
            
            log_days = math.log10(days)
            base_price = 10**(2.9 * log_days - 4.8) 
            
            results.append({
                "date": p["date"][:10],
                "price": sanitize_float(p["close"]) or 0,
                "b1": sanitize_float(base_price * 0.2) or 0,
                "b2": sanitize_float(base_price * 0.4) or 0,
                "b3": sanitize_float(base_price * 0.7) or 0,
                "b4": sanitize_float(base_price * 1.0) or 0,
                "b5": sanitize_float(base_price * 1.5) or 0,
                "b6": sanitize_float(base_price * 2.5) or 0,
                "b7": sanitize_float(base_price * 5.0) or 0,
            })
            
        return {"ticker": "btcusd", "data": results}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Rainbow chart error: %s", e)
        return {"error": str(e)}


# ── Full Bundle (compatibilidad CAN SLIM) ────────────────────────────

@router.get("/bundle/{ticker}")
async def tiingo_bundle(ticker: str):
    """Bundle completo de un ticker compatible con el pipeline CAN SLIM.
    Usa Tiingo primario; si falla, retorna error (el frontend puede llamar a /analysis/full que tiene fallback).
    """
    ticker = sanitize_ticker(ticker)
    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            bundle = await _tiingo_call(client.get_full_bundle, ticker)
            return {"ticker": ticker, "data": bundle, "source": "tiingo"}
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Tiingo bundle failed for %s: %s", ticker, e)
            raise HTTPException(status_code=500, detail=f"Error obteniendo bundle: {e}")

    raise HTTPException(status_code=503, detail="Tiingo no configurado")


# ── Logo Endpoint ────────────────────────────────────────────────────

@router.get("/logo/{ticker}")
async def tiingo_logo(ticker: str):
    """Obtiene la URL del logo de una empresa vía AllInvestView CDN."""
    ticker = sanitize_ticker(ticker)
    try:
        client = _get_tiingo()
        logo_url = await _tiingo_call(client.get_logo_url, ticker)
        if not logo_url:
            raise HTTPException(status_code=404, detail=f"Logo no encontrado para {ticker}")
        return {"ticker": ticker, "url": logo_url}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Logo fetch failed for %s: %s", ticker, e)
        raise HTTPException(status_code=500, detail=str(e))


# ── Crypto Screener ──────────────────────────────────────────────────

@router.get("/crypto/screener")
async def tiingo_crypto_screener(
    max_tickers: int = Query(15, ge=1, le=50),
):
    """Screener de crypto usando Tiingo."""
    if USE_TIINGO_PRIMARY and TIINGO_API_KEY:
        try:
            client = _get_tiingo()
            ticker_list = client.get_top_crypto_tickers()[:max_tickers]
            bulk = await _tiingo_call(client.get_bulk_crypto_quotes, ticker_list)
            
            results = []
            for t in ticker_list:
                data = bulk.get(t.lower())
                if not data:
                    continue
                meta = await _tiingo_call(client.get_crypto_metadata, t)
                results.append({
                    "ticker": t,
                    "name": meta.get("name", t),
                    "price": sanitize_float(data.get("price", 0)) or 0,
                    "volume": sanitize_float(data.get("volume", 0)) or 0,
                    "source": "tiingo_crypto"
                })
            return {"tickers": ticker_list, "data": results, "source": "tiingo", "count": len(results)}
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("Tiingo crypto screener failed: %s", e)
            raise HTTPException(status_code=500, detail=f"Screener error: {e}")

    raise HTTPException(status_code=503, detail="Tiingo no disponible")


# ── WebSocket Quotes ─────────────────────────────────────────────────

@router.websocket("/ws/quotes")
async def tiingo_ws_quotes(websocket: WebSocket, tickers: str = Query(..., description="Comma-separated tickers")):
    """Proxy WebSocket para Tiingo Real-time Quotes.
    
    Sends an initial snapshot with prevClose/change_percent from IEX REST,
    then streams live price updates from the IEX WebSocket.
    """
    await websocket.accept()
    ticker_list = [sanitize_ticker(t) for t in tickers.split(",") if t.strip()]
    if not ticker_list:
        await websocket.close(code=1003)
        return

    # Send initial snapshot with prevClose so frontend can compute daily change
    if TIINGO_API_KEY:
        try:
            rest_client = TiingoClient(TIINGO_API_KEY)
            bulk = rest_client.get_bulk_iex_quotes(ticker_list)
            rest_client.close()
            for t, data in bulk.items():
                await websocket.send_json({
                    "type": "snapshot",
                    "ticker": t,
                    "price": data.get("price", 0),
                    "prevClose": data.get("prevClose", 0),
                    "change_percent": data.get("change_percent", 0),
                    "open": data.get("open", 0),
                    "high": data.get("high", 0),
                    "low": data.get("low", 0),
                    "volume": data.get("volume", 0),
                })
        except Exception as e:
            logger.warning("WS initial snapshot failed: %s", e)

    client = TiingoWSClient(TIINGO_API_KEY)

    # Monitor frontend disconnection in parallel with the upstream stream
    async def _watch_frontend():
        """Wait for the frontend to disconnect, then stop the upstream client."""
        try:
            while True:
                msg = await websocket.receive()
                if msg.get("type") in ("websocket.disconnect",):
                    break
        except (WebSocketDisconnect, RuntimeError, Exception):
            pass
        finally:
            client.stop()

    async def callback(data: dict):
        try:
            await websocket.send_json(data)
        except Exception:
            client.stop()

    watcher = asyncio.create_task(_watch_frontend())
    try:
        is_crypto = any(t.lower().endswith("usd") for t in ticker_list)
        if is_crypto:
            await client.stream_crypto(ticker_list, callback)
        else:
            await client.stream_iex(ticker_list, callback)
    except WebSocketDisconnect:
        client.stop()
    except Exception as e:
        logger.error("WS Proxy error: %s", e)
        client.stop()
    finally:
        watcher.cancel()
        try:
            await watcher
        except (asyncio.CancelledError, Exception):
            pass
        try:
            await websocket.close()
        except Exception:
            pass
