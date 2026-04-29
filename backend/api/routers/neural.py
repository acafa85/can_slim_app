from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
import asyncio
import time
from datetime import datetime, timedelta

from backend.api.services.neural_engine import NeuralEngine
from src.api_clients.tiingo_client import TiingoClient
import os

router = APIRouter(tags=["Neural Intelligence"])

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

# ── Simple In-Memory Cache ───────────────────────────────────────────────────
_NEURAL_CACHE: Dict[str, Dict[str, Any]] = {}
CACHE_TTL = 300 # 5 minutes

def get_cached(key: str) -> Optional[Any]:
    entry = _NEURAL_CACHE.get(key)
    if entry and (time.time() - entry["timestamp"]) < CACHE_TTL:
        return entry["data"]
    return None

def set_cached(key: str, data: Any):
    _NEURAL_CACHE[key] = {"data": data, "timestamp": time.time()}

# ─────────────────────────────────────────────────────────────────────────────

def get_engine():
    client = TiingoClient(TIINGO_API_KEY) if TIINGO_API_KEY else None
    return NeuralEngine(tiingo_client=client)

def get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API no configurada")
    return TiingoClient(TIINGO_API_KEY)

@router.get("/analyze/{ticker}")
async def analyze_ticker(ticker: str, engine: NeuralEngine = Depends(get_engine)):
    """
    Realiza un análisis profundo usando el motor Neural Quantum.
    Combina predicción ML, detección de anomalías y factores alfa.
    """
    ticker = ticker.upper().strip()
    cache_key = f"analyze_{ticker}"
    
    cached = get_cached(cache_key)
    if cached:
        return cached

    if not engine.tiingo:
        raise HTTPException(status_code=503, detail="Tiingo API no configurada")

    try:
        # 1. Obtener historial
        end = datetime.now()
        start = end - timedelta(days=730)
        history = await asyncio.to_thread(
            engine.tiingo.get_eod_prices, ticker, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        )
        
        if not history:
            raise HTTPException(status_code=404, detail="No se encontró historial para el activo")

        # 2. Predicción ML
        prediction = await engine.predict_price_movement(ticker, history)
        
        # 3. Anomalías
        anomalies = engine.detect_anomalies(history)
        
        # 4. Factores Alfa
        df = pd.DataFrame(history)
        df = engine.generate_alpha_factors(df)
        latest_factors = df.iloc[-1].to_dict()
        
        # 5. Sentimiento (desde Tiingo News)
        news = await asyncio.to_thread(engine.tiingo.get_news, tickers=[ticker], limit=10)
        avg_sentiment = 0
        if news:
            scores = [n.get("sentiment", {}).get("sentimentScore", 0) for n in news]
            avg_sentiment = sum(scores) / len(scores)

        res = {
            "ticker": ticker,
            "neural_prediction": prediction,
            "anomalies": anomalies,
            "alpha_factors": {
                "momentum": round(latest_factors.get("alpha_momentum", 0), 4),
                "pressure": round(latest_factors.get("alpha_pressure", 0), 4),
                "reversion": round(latest_factors.get("alpha_reversion", 0), 4),
                "rsi": round(latest_factors.get("rsi", 0), 2)
            },
            "sentiment_score": round(avg_sentiment, 4),
            "timestamp": datetime.now().isoformat()
        }
        set_cached(cache_key, res)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/chart-data/{ticker}")
async def neural_chart_data(
    ticker: str,
    period: str = Query("1y", description="1m, 3m, 6m, 1y, 2y"),
    engine: NeuralEngine = Depends(get_engine),
):
    """Datos de chart reales con overlay de predicción neural.
    Devuelve histórico EOD + línea de predicción de 5 días.
    """
    ticker = ticker.upper().strip()
    cache_key = f"chart_{ticker}_{period}"
    
    cached = get_cached(cache_key)
    if cached:
        return cached

    if not engine.tiingo:
        raise HTTPException(status_code=503, detail="Tiingo API no configurada")

    try:
        end = datetime.now()
        days_map = {"1m": 30, "3m": 90, "6m": 180, "1y": 365, "2y": 730}
        start = end - timedelta(days=days_map.get(period, 365))

        history = await asyncio.to_thread(
            engine.tiingo.get_eod_prices, ticker, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        )

        if not history:
            raise HTTPException(status_code=404, detail="No hay datos de historial")

        # Generar predicción
        prediction = await engine.predict_price_movement(ticker, history)
        pred_pct = prediction.get("prediction_5d", 0) / 100

        # Formatear historial para lightweight-charts
        chart_data = []
        for h in history:
            chart_data.append({
                "time": h["date"][:10],
                "value": h["close"],
                "open": h["open"],
                "high": h["high"],
                "low": h["low"],
                "volume": h.get("volume", 0),
            })

        # Generar forecast de 5 días
        forecast = []
        last_price = history[-1]["close"]
        last_date = datetime.strptime(history[-1]["date"][:10], "%Y-%m-%d")

        for i in range(1, 6):
            next_date = last_date + timedelta(days=i)
            # Saltar fines de semana
            while next_date.weekday() >= 5:
                next_date += timedelta(days=1)

            # Interpolar progresión de la predicción
            progress = i / 5
            projected_price = last_price * (1 + pred_pct * progress)
            forecast.append({
                "time": next_date.strftime("%Y-%m-%d"),
                "value": round(projected_price, 2),
                "isForecast": True,
            })

        # Calcular estadísticas reales
        closes = [h["close"] for h in history]
        returns = pd.Series(closes).pct_change().dropna()

        stats = {
            "current": last_price,
            "change_5d": round(last_price - history[-6]["close"], 2) if len(history) >= 6 else 0,
            "change_5d_pct": round(((last_price - history[-6]["close"]) / history[-6]["close"]) * 100, 2) if len(history) >= 6 else 0,
            "volatility_annual": round(returns.std() * np.sqrt(252) * 100, 2) if len(returns) > 0 else 0,
            "sharpe": round((returns.mean() * 252) / (returns.std() * np.sqrt(252)), 2) if len(returns) > 0 and returns.std() > 0 else 0,
            "max_drawdown": round(((pd.Series(closes).cummax() - pd.Series(closes)) / pd.Series(closes).cummax()).max() * 100, 2),
            "prediction_5d": prediction,
        }

        res = {
            "status": "success",
            "ticker": ticker,
            "chart_data": chart_data,
            "forecast": forecast,
            "stats": stats,
            "count": len(chart_data),
        }
        set_cached(cache_key, res)
        return res
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/fundamentals/{ticker}")
async def neural_fundamentals(ticker: str):
    """Fundamentales reales de Tiingo para el panel de inteligencia."""
    ticker = ticker.upper().strip()
    cache_key = f"fundamentals_{ticker}"
    
    cached = get_cached(cache_key)
    if cached:
        return cached

    client = get_tiingo()

    try:
        # Obtener bundle completo
        bundle = await asyncio.to_thread(client.get_fundamentals_bundle, ticker)

        daily = bundle.get("daily_metrics", [{}])[0] if bundle.get("daily_metrics") else {}
        meta_tiingo = await asyncio.to_thread(client.get_metadata, ticker)
        
        meta = {
            "name": meta_tiingo.get("name", ticker),
            "sector": meta_tiingo.get("sector", ""),
            "industry": meta_tiingo.get("industry", ""),
            "exchange": meta_tiingo.get("exchangeCode", ""),
            "marketCap": daily.get("marketCap", 0),
            "pe": daily.get("peRatio", 0),
            "eps": daily.get("eps", 0),
            "dividendYield": daily.get("dividendYield", 0),
            "roe": daily.get("roe", 0),
            "roa": daily.get("roa", 0),
            "debtEquity": daily.get("debtToEquity", 0),
            "currentRatio": daily.get("currentRatio", 0),
            "grossMargin": daily.get("grossMargin", 0),
            "operatingMargin": daily.get("operatingMargin", 0),
            "netMargin": daily.get("netMargin", 0),
            "priceToBook": daily.get("pbRatio", 0),
        }

        # Obtener noticias con sentimiento
        news = await asyncio.to_thread(client.get_news, tickers=[ticker], limit=15)
        news_formatted = []
        for n in news:
            news_formatted.append({
                "title": n.get("title", ""),
                "source": n.get("source", ""),
                "publishedDate": n.get("publishedDate", ""),
                "url": n.get("url", ""),
                "sentimentScore": n.get("sentiment", {}).get("sentimentScore", 0),
            })

        res = {
            "status": "success",
            "ticker": ticker,
            "meta": meta,
            "news": news_formatted,
            "count": len(news_formatted),
        }
        set_cached(cache_key, res)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/portfolio/optimize")
async def optimize_portfolio(tickers: str = Query(..., description="Tickers separados por coma"), engine: NeuralEngine = Depends(get_engine)):
    """
    Optimización de portafolio inspirada en FinRL usando Markowitz Modern Portfolio Theory.
    """
    ticker_list = [t.strip().upper() for t in tickers.split(",")]
    if len(ticker_list) < 2:
        raise HTTPException(status_code=400, detail="Se necesitan al menos 2 activos para optimizar")

    if not engine.tiingo:
        raise HTTPException(status_code=503, detail="Tiingo API no configurada")

    try:
        end = datetime.now()
        start = end - timedelta(days=365)
        
        all_returns = {}
        for ticker in ticker_list:
            history = await asyncio.to_thread(
                engine.tiingo.get_eod_prices, ticker, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
            )
            if history:
                prices = pd.Series([h["close"] for h in history])
                all_returns[ticker] = prices.pct_change().dropna()
        
        returns_df = pd.DataFrame(all_returns).dropna()
        
        if returns_df.empty:
            raise HTTPException(status_code=404, detail="No hay datos suficientes para los activos seleccionados")

        optimization = engine.optimize_portfolio(list(returns_df.columns), returns_df)
        
        return {
            "optimized_weights": optimization["weights"],
            "metrics": {
                "annual_return": optimization["expected_annual_return"],
                "annual_volatility": optimization["expected_volatility"],
                "sharpe_ratio": round(optimization["expected_annual_return"] / optimization["expected_volatility"], 2) if optimization["expected_volatility"] != 0 else 0
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/signals/global")
async def global_signals(engine: NeuralEngine = Depends(get_engine)):
    """
    Escaneo global de señales de alta convicción.
    """
    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "TSLA", "META", "AMD", "COIN", "BTCUSD"]
    
    tasks = [analyze_ticker(t, engine) for t in tickers]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    valid_results = [r for r in results if not isinstance(r, Exception)]
    
    hot_signals = [r for r in valid_results if abs(r["neural_prediction"].get("prediction_5d", 0)) > 3]
    
    return {
        "hot_signals": hot_signals,
        "scanned_count": len(tickers),
        "timestamp": datetime.now().isoformat()
    }

