"""
Crypto Intelligence - Análisis exhaustivo de BTC, ETH y SOL.
Usa Binance API (gratuita, sin rate limits) para datos de mercado.
"""

import logging
import requests
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from typing import Dict, List, Optional
import time

log = logging.getLogger(__name__)

# Símbolos soportados
SUPPORTED_CRYPTOS = ["BTC", "ETH", "SOL"]
CRYPTO_NAMES = {
    "BTC": "Bitcoin",
    "ETH": "Ethereum", 
    "SOL": "Solana"
}

# Binance symbols
BINANCE_SYMBOLS = {
    "BTC": "BTCUSDT",
    "ETH": "ETHUSDT",
    "SOL": "SOLUSDT"
}

def analyze_crypto_market(symbol: str, llm_client=None) -> dict:
    """
    Análisis exhaustivo de una criptomoneda (BTC, ETH, SOL).
    
    Args:
        symbol: BTC, ETH o SOL
        llm_client: Cliente LLM para análisis con IA
        
    Returns:
        Dict con análisis completo
    """
    if symbol not in SUPPORTED_CRYPTOS:
        return {"error": f"Símbolo {symbol} no soportado. Use: {', '.join(SUPPORTED_CRYPTOS)}"}
    
    log.info(f"Iniciando análisis crypto exhaustivo para {symbol}")
    
    result = {
        "symbol": symbol,
        "name": CRYPTO_NAMES[symbol],
        "timestamp": datetime.now().isoformat(),
    }
    
    try:
        # 1. Datos de precio y mercado
        result["market_data"] = _fetch_market_data(symbol)
        
        # 2. Análisis técnico avanzado
        result["technical_analysis"] = _compute_technical_indicators(symbol, result["market_data"])
        
        # 3. Noticias y sentiment
        result["news_sentiment"] = _fetch_crypto_news(symbol)
        
        # 4. Métricas on-chain (si disponible)
        result["onchain_metrics"] = _fetch_onchain_metrics(symbol)
        
        # 5. Predicción de precios
        result["price_prediction"] = _predict_crypto_price(symbol, result["market_data"])
        
        # 6. Análisis de volatilidad y riesgo
        result["risk_analysis"] = _compute_crypto_risk(symbol, result["market_data"])
        
        # 7. Correlaciones con otros activos
        result["correlations"] = _compute_correlations(symbol)
        
        # 8. Análisis con IA (si LLM disponible)
        if llm_client:
            result["ai_analysis"] = _generate_ai_analysis(symbol, result, llm_client)
        
        log.info(f"Análisis crypto completado para {symbol}")
        
    except Exception as e:
        log.error(f"Error en análisis crypto de {symbol}: {e}", exc_info=True)
        result["error"] = str(e)
    
    return result


def analyze_crypto_market(symbol: str, llm_client=None) -> dict:
    """
    Análisis exhaustivo de una criptomoneda (BTC, ETH, SOL).
    
    Args:
        symbol: BTC, ETH o SOL
        llm_client: Cliente LLM para análisis con IA
        
    Returns:
        Dict con análisis completo
    """
    if symbol not in SUPPORTED_CRYPTOS:
        return {"error": f"Símbolo {symbol} no soportado. Use: {', '.join(SUPPORTED_CRYPTOS)}"}
    
    log.info(f"Iniciando análisis crypto exhaustivo para {symbol}")
    
    result = {
        "symbol": symbol,
        "name": CRYPTO_NAMES[symbol],
        "timestamp": datetime.now().isoformat(),
    }
    
    try:
        # 1. Datos de precio y mercado (Binance)
        result["market_data"] = _fetch_market_data_binance(symbol)
        
        # 2. Análisis técnico avanzado
        result["technical_analysis"] = _compute_technical_indicators(symbol, result["market_data"])
        
        # 3. Noticias y sentiment
        result["news_sentiment"] = _fetch_crypto_news(symbol)
        
        # 4. Métricas básicas (sin on-chain por rate limits)
        result["onchain_metrics"] = {"info": "On-chain metrics disabled to avoid rate limits"}
        
        # 5. Predicción de precios
        result["price_prediction"] = _predict_crypto_price(symbol, result["market_data"])
        
        # 6. Análisis de volatilidad y riesgo
        result["risk_analysis"] = _compute_crypto_risk(symbol, result["market_data"])
        
        # 7. Correlaciones (calculadas localmente, sin APIs)
        result["correlations"] = {"info": "Correlations calculated in comparative analysis"}
        
        # 8. Análisis con IA (si LLM disponible)
        if llm_client:
            result["ai_analysis"] = _generate_ai_analysis(symbol, result, llm_client)
        
        log.info(f"Análisis crypto completado para {symbol}")
        
    except Exception as e:
        log.error(f"Error en análisis crypto de {symbol}: {e}", exc_info=True)
        result["error"] = str(e)
    
    return result


def _fetch_market_data_binance(symbol: str) -> dict:
    """Obtiene datos de mercado de Binance API (gratuita, sin rate limits)."""
    try:
        binance_symbol = BINANCE_SYMBOLS[symbol]
        base_url = "https://api.binance.com/api/v3"
        
        # 1. Precio actual y stats 24h
        ticker_url = f"{base_url}/ticker/24hr"
        params = {"symbol": binance_symbol}
        resp = requests.get(ticker_url, params=params, timeout=10)
        resp.raise_for_status()
        ticker_data = resp.json()
        
        # 2. Datos históricos (90 días, 1 día interval)
        klines_url = f"{base_url}/klines"
        klines_params = {
            "symbol": binance_symbol,
            "interval": "1d",
            "limit": 90
        }
        klines_resp = requests.get(klines_url, params=klines_params, timeout=10)
        klines_resp.raise_for_status()
        klines_data = klines_resp.json()
        
        # Procesar klines (OHLCV data)
        historical_prices = []
        historical_volumes = []
        
        for kline in klines_data:
            timestamp = kline[0]  # Open time
            close_price = float(kline[4])  # Close price
            volume = float(kline[5])  # Volume
            
            historical_prices.append([timestamp, close_price])
            historical_volumes.append([timestamp, volume])
        
        # Calcular ATH y ATL de los datos históricos
        prices_only = [p[1] for p in historical_prices]
        ath = max(prices_only) if prices_only else 0
        atl = min(prices_only) if prices_only else 0
        
        # Calcular cambios de precio
        current_price = float(ticker_data.get("lastPrice", 0))
        price_change_24h = float(ticker_data.get("priceChangePercent", 0))
        
        # Calcular cambios 7d y 30d manualmente
        price_7d_ago = historical_prices[-7][1] if len(historical_prices) >= 7 else current_price
        price_30d_ago = historical_prices[-30][1] if len(historical_prices) >= 30 else current_price
        
        price_change_7d = ((current_price - price_7d_ago) / price_7d_ago * 100) if price_7d_ago else 0
        price_change_30d = ((current_price - price_30d_ago) / price_30d_ago * 100) if price_30d_ago else 0
        
        return {
            "price": current_price,
            "market_cap": 0,  # Binance no provee market cap
            "total_volume": float(ticker_data.get("volume", 0)),
            "circulating_supply": 0,
            "total_supply": 0,
            "max_supply": None,
            "ath": ath,
            "ath_date": "",
            "atl": atl,
            "atl_date": "",
            "price_change_24h": price_change_24h,
            "price_change_7d": price_change_7d,
            "price_change_30d": price_change_30d,
            "price_change_1y": 0,  # No disponible
            "market_cap_rank": 0,
            "historical_prices": historical_prices,
            "historical_volumes": historical_volumes,
            "historical_market_caps": [],
            "community_data": {},
            "developer_data": {},
            "high_24h": float(ticker_data.get("highPrice", 0)),
            "low_24h": float(ticker_data.get("lowPrice", 0)),
        }
        
    except Exception as e:
        log.error(f"Error fetching market data from Binance for {symbol}: {e}")
        return {"error": str(e)}


def _compute_technical_indicators(symbol: str, market_data: dict) -> dict:
    """Calcula indicadores técnicos avanzados."""
    try:
        if market_data.get("error"):
            return {"error": "No market data available"}
        
        prices = market_data.get("historical_prices", [])
        if not prices or len(prices) < 20:
            return {"error": "Insufficient price data"}
        
        # Convertir a arrays
        price_values = np.array([p[1] for p in prices])
        dates = [datetime.fromtimestamp(p[0]/1000) for p in prices]
        
        current_price = price_values[-1]
        
        # Medias móviles
        sma_20 = np.mean(price_values[-20:])
        sma_50 = np.mean(price_values[-50:]) if len(price_values) >= 50 else None
        sma_200 = np.mean(price_values[-200:]) if len(price_values) >= 200 else None
        
        # EMA
        ema_12 = _calculate_ema(price_values, 12)
        ema_26 = _calculate_ema(price_values, 26)
        
        # MACD
        macd_line = ema_12 - ema_26
        signal_line = _calculate_ema(np.array([macd_line]), 9) if len(price_values) >= 26 else 0
        macd_histogram = macd_line - signal_line
        
        # RSI
        rsi = _calculate_rsi(price_values, 14)
        
        # Bollinger Bands
        bb_middle = sma_20
        bb_std = np.std(price_values[-20:])
        bb_upper = bb_middle + (2 * bb_std)
        bb_lower = bb_middle - (2 * bb_std)
        
        # Soporte y resistencia
        support = np.min(price_values[-30:])
        resistance = np.max(price_values[-30:])
        
        # Volatilidad
        returns = np.diff(price_values) / price_values[:-1]
        volatility_30d = np.std(returns[-30:]) * np.sqrt(365) * 100  # Anualizada
        
        # Tendencia
        trend = "ALCISTA" if current_price > sma_20 else "BAJISTA"
        if sma_50:
            if current_price > sma_50 > sma_20:
                trend = "ALCISTA FUERTE"
            elif current_price < sma_50 < sma_20:
                trend = "BAJISTA FUERTE"
        
        # Señales
        signals = []
        if rsi > 70:
            signals.append("RSI SOBRECOMPRA")
        elif rsi < 30:
            signals.append("RSI SOBREVENTA")
        
        if macd_line > signal_line:
            signals.append("MACD ALCISTA")
        else:
            signals.append("MACD BAJISTA")
        
        if current_price > bb_upper:
            signals.append("PRECIO SOBRE BANDA SUPERIOR")
        elif current_price < bb_lower:
            signals.append("PRECIO BAJO BANDA INFERIOR")
        
        return {
            "current_price": float(current_price),
            "sma_20": float(sma_20),
            "sma_50": float(sma_50) if sma_50 else None,
            "sma_200": float(sma_200) if sma_200 else None,
            "ema_12": float(ema_12),
            "ema_26": float(ema_26),
            "macd_line": float(macd_line),
            "macd_signal": float(signal_line),
            "macd_histogram": float(macd_histogram),
            "rsi": float(rsi),
            "bollinger_upper": float(bb_upper),
            "bollinger_middle": float(bb_middle),
            "bollinger_lower": float(bb_lower),
            "support": float(support),
            "resistance": float(resistance),
            "volatility_30d": float(volatility_30d),
            "trend": trend,
            "signals": signals,
        }
        
    except Exception as e:
        log.error(f"Error computing technical indicators: {e}")
        return {"error": str(e)}


def _calculate_ema(prices: np.ndarray, period: int) -> float:
    """Calcula EMA (Exponential Moving Average)."""
    if len(prices) < period:
        return float(np.mean(prices))
    
    multiplier = 2 / (period + 1)
    ema = np.mean(prices[:period])
    
    for price in prices[period:]:
        ema = (price * multiplier) + (ema * (1 - multiplier))
    
    return float(ema)


def _calculate_rsi(prices: np.ndarray, period: int = 14) -> float:
    """Calcula RSI (Relative Strength Index)."""
    if len(prices) < period + 1:
        return 50.0
    
    deltas = np.diff(prices)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)
    
    avg_gain = np.mean(gains[-period:])
    avg_loss = np.mean(losses[-period:])
    
    if avg_loss == 0:
        return 100.0
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    return float(rsi)


def _fetch_crypto_news(symbol: str) -> dict:
    """Obtiene noticias recientes de la criptomoneda."""
    try:
        coin_ids = {"BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana"}
        coin_id = coin_ids[symbol]
        
        # Intentar obtener noticias de CryptoCompare (sin rate limits estrictos)
        url = "https://min-api.cryptocompare.com/data/v2/news/"
        params = {
            "categories": coin_id,
            "lang": "EN"
        }
        
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        
        news_items = data.get("Data", [])
        if not news_items:
            return {"error": "No news available", "news_count": 0, "news_items": [], "average_sentiment": 50, "sentiment_label": "NEUTRAL"}
        
        # Tomar solo top 10
        news_items = news_items[:10]
        
        # Analizar sentiment básico
        positive_keywords = ["bullish", "surge", "rally", "gain", "up", "high", "breakthrough", "adoption"]
        negative_keywords = ["bearish", "crash", "drop", "fall", "down", "low", "concern", "risk"]
        
        sentiment_scores = []
        processed_news = []
        
        for item in news_items:
            title = item.get("title", "").lower()
            body = item.get("body", "").lower()
            text = title + " " + body
            
            pos_count = sum(1 for kw in positive_keywords if kw in text)
            neg_count = sum(1 for kw in negative_keywords if kw in text)
            
            if pos_count > neg_count:
                sentiment = "POSITIVO"
                score = min(100, 50 + (pos_count - neg_count) * 10)
            elif neg_count > pos_count:
                sentiment = "NEGATIVO"
                score = max(0, 50 - (neg_count - pos_count) * 10)
            else:
                sentiment = "NEUTRAL"
                score = 50
            
            sentiment_scores.append(score)
            
            processed_news.append({
                "title": item.get("title", ""),
                "source": item.get("source", ""),
                "published": datetime.fromtimestamp(item.get("published_on", 0)).strftime("%Y-%m-%d %H:%M"),
                "url": item.get("url", ""),
                "sentiment": sentiment,
                "sentiment_score": score,
            })
        
        avg_sentiment = np.mean(sentiment_scores) if sentiment_scores else 50
        
        return {
            "news_count": len(processed_news),
            "news_items": processed_news,
            "average_sentiment": float(avg_sentiment),
            "sentiment_label": "POSITIVO" if avg_sentiment > 60 else ("NEGATIVO" if avg_sentiment < 40 else "NEUTRAL"),
        }
        
    except Exception as e:
        log.error(f"Error fetching crypto news: {e}")
        return {"error": str(e), "news_count": 0, "news_items": []}


def _fetch_onchain_metrics(symbol: str) -> dict:
    """Obtiene métricas on-chain (si disponible)."""
    try:
        # Para métricas on-chain detalladas se necesitaría APIs como Glassnode, IntoTheBlock, etc.
        # Aquí usamos datos básicos de CoinGecko
        
        coin_ids = {"BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana"}
        coin_id = coin_ids[symbol]
        
        _rate_limit_wait()
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
        params = {"localization": "false", "tickers": "false"}
        
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        
        community = data.get("community_data", {})
        developer = data.get("developer_data", {})
        
        return {
            "twitter_followers": community.get("twitter_followers", 0),
            "reddit_subscribers": community.get("reddit_subscribers", 0),
            "reddit_active_48h": community.get("reddit_accounts_active_48h", 0),
            "github_forks": developer.get("forks", 0),
            "github_stars": developer.get("stars", 0),
            "github_subscribers": developer.get("subscribers", 0),
            "github_commits_4w": developer.get("commit_count_4_weeks", 0),
            "developer_score": data.get("developer_score", 0),
            "community_score": data.get("community_score", 0),
            "liquidity_score": data.get("liquidity_score", 0),
            "public_interest_score": data.get("public_interest_score", 0),
        }
        
    except Exception as e:
        log.error(f"Error fetching onchain metrics: {e}")
        return {"error": str(e)}



def _predict_crypto_price(symbol: str, market_data: dict) -> dict:
    """Predice precios futuros usando múltiples modelos."""
    try:
        if market_data.get("error"):
            return {"error": "No market data available"}
        
        prices = market_data.get("historical_prices", [])
        if not prices or len(prices) < 30:
            return {"error": "Insufficient price data"}
        
        price_values = np.array([p[1] for p in prices])
        current_price = price_values[-1]
        
        # Modelo 1: Regresión lineal simple
        x = np.arange(len(price_values))
        coeffs = np.polyfit(x, price_values, 1)
        trend_slope = coeffs[0]
        
        # Predicción 7 días
        pred_7d = current_price + (trend_slope * 7)
        
        # Predicción 30 días
        pred_30d = current_price + (trend_slope * 30)
        
        # Predicción 90 días
        pred_90d = current_price + (trend_slope * 90)
        
        # Modelo 2: Media móvil con momentum
        sma_20 = np.mean(price_values[-20:])
        momentum = (current_price - sma_20) / sma_20
        
        pred_7d_momentum = current_price * (1 + momentum * 0.5)
        pred_30d_momentum = current_price * (1 + momentum * 1.5)
        pred_90d_momentum = current_price * (1 + momentum * 3.0)
        
        # Promedio de modelos
        pred_7d_avg = (pred_7d + pred_7d_momentum) / 2
        pred_30d_avg = (pred_30d + pred_30d_momentum) / 2
        pred_90d_avg = (pred_90d + pred_90d_momentum) / 2
        
        # Calcular bandas de confianza (±15%)
        confidence_band = 0.15
        
        # Escenarios
        scenarios = {
            "7_days": {
                "optimistic": float(pred_7d_avg * (1 + confidence_band)),
                "realistic": float(pred_7d_avg),
                "pessimistic": float(pred_7d_avg * (1 - confidence_band)),
                "change_pct": float((pred_7d_avg - current_price) / current_price * 100),
            },
            "30_days": {
                "optimistic": float(pred_30d_avg * (1 + confidence_band)),
                "realistic": float(pred_30d_avg),
                "pessimistic": float(pred_30d_avg * (1 - confidence_band)),
                "change_pct": float((pred_30d_avg - current_price) / current_price * 100),
            },
            "90_days": {
                "optimistic": float(pred_90d_avg * (1 + confidence_band)),
                "realistic": float(pred_90d_avg),
                "pessimistic": float(pred_90d_avg * (1 - confidence_band)),
                "change_pct": float((pred_90d_avg - current_price) / current_price * 100),
            },
        }
        
        # Determinar tendencia
        if scenarios["30_days"]["change_pct"] > 10:
            trend = "ALCISTA FUERTE"
        elif scenarios["30_days"]["change_pct"] > 0:
            trend = "ALCISTA"
        elif scenarios["30_days"]["change_pct"] > -10:
            trend = "BAJISTA"
        else:
            trend = "BAJISTA FUERTE"
        
        return {
            "current_price": float(current_price),
            "scenarios": scenarios,
            "trend": trend,
            "confidence": "MEDIA",  # Siempre media para crypto por alta volatilidad
            "model": "Ensemble (Linear Regression + Momentum)",
        }
        
    except Exception as e:
        log.error(f"Error predicting crypto price: {e}")
        return {"error": str(e)}


def _compute_crypto_risk(symbol: str, market_data: dict) -> dict:
    """Calcula métricas de riesgo y volatilidad."""
    try:
        if market_data.get("error"):
            return {"error": "No market data available"}
        
        prices = market_data.get("historical_prices", [])
        if not prices or len(prices) < 30:
            return {"error": "Insufficient price data"}
        
        price_values = np.array([p[1] for p in prices])
        returns = np.diff(price_values) / price_values[:-1]
        
        # Volatilidad
        volatility_daily = np.std(returns) * 100
        volatility_annual = volatility_daily * np.sqrt(365)
        
        # Sharpe Ratio (asumiendo risk-free rate de 4%)
        risk_free_rate = 0.04
        avg_return = np.mean(returns) * 365
        sharpe = (avg_return - risk_free_rate) / (volatility_annual / 100) if volatility_annual > 0 else 0
        
        # Max Drawdown
        cumulative = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = np.min(drawdown) * 100
        
        # VaR (Value at Risk) 95%
        var_95 = np.percentile(returns, 5) * 100
        
        # Sortino Ratio (solo downside volatility)
        downside_returns = returns[returns < 0]
        downside_std = np.std(downside_returns) * np.sqrt(365) if len(downside_returns) > 0 else 0.01
        sortino = (avg_return - risk_free_rate) / downside_std if downside_std > 0 else 0
        
        # Clasificación de riesgo
        if volatility_annual > 100:
            risk_level = "MUY ALTO"
        elif volatility_annual > 70:
            risk_level = "ALTO"
        elif volatility_annual > 40:
            risk_level = "MEDIO"
        else:
            risk_level = "BAJO"
        
        return {
            "volatility_daily": float(volatility_daily),
            "volatility_annual": float(volatility_annual),
            "sharpe_ratio": float(sharpe),
            "sortino_ratio": float(sortino),
            "max_drawdown": float(max_drawdown),
            "var_95": float(var_95),
            "risk_level": risk_level,
            "avg_return_annual": float(avg_return * 100),
        }
        
    except Exception as e:
        log.error(f"Error computing crypto risk: {e}")
        return {"error": str(e)}


def _generate_ai_analysis(symbol: str, data: dict, llm_client) -> dict:
    """Genera análisis con IA usando todos los datos recopilados."""
    try:
        # Verificar que tenemos los datos necesarios
        if not data.get("market_data") or data["market_data"].get("error"):
            return {"error": "No market data available for AI analysis"}
        
        if not data.get("price_prediction") or data["price_prediction"].get("error"):
            return {"error": "No price prediction available for AI analysis"}
        
        scenarios = data["price_prediction"].get("scenarios", {})
        if not scenarios:
            return {"error": "No price scenarios available for AI analysis"}
        
        # Construir prompt con todos los datos
        prompt = f"""Analiza exhaustivamente {CRYPTO_NAMES[symbol]} ({symbol}) con los siguientes datos:

=== DATOS DE MERCADO ===
Precio Actual: ${data['market_data'].get('price', 0):,.2f}
Market Cap: ${data['market_data'].get('market_cap', 0):,.0f}
Volumen 24h: ${data['market_data'].get('total_volume', 0):,.0f}
Cambio 24h: {data['market_data'].get('price_change_24h', 0):.2f}%
Cambio 7d: {data['market_data'].get('price_change_7d', 0):.2f}%
Cambio 30d: {data['market_data'].get('price_change_30d', 0):.2f}%
ATH: ${data['market_data'].get('ath', 0):,.2f} ({data['market_data'].get('ath_date', '')})
Rank: #{data['market_data'].get('market_cap_rank', 0)}

=== ANÁLISIS TÉCNICO ===
Tendencia: {data['technical_analysis'].get('trend', 'N/A')}
RSI: {data['technical_analysis'].get('rsi', 0):.1f}
MACD: {data['technical_analysis'].get('macd_line', 0):.2f} (Signal: {data['technical_analysis'].get('macd_signal', 0):.2f})
Soporte: ${data['technical_analysis'].get('support', 0):,.2f}
Resistencia: ${data['technical_analysis'].get('resistance', 0):,.2f}
Volatilidad 30d: {data['technical_analysis'].get('volatility_30d', 0):.1f}%
Señales: {', '.join(data['technical_analysis'].get('signals', []))}

=== PREDICCIÓN DE PRECIOS ===
7 días: ${data['price_prediction']['scenarios']['7_days']['realistic']:,.2f} ({data['price_prediction']['scenarios']['7_days']['change_pct']:+.1f}%)
30 días: ${data['price_prediction']['scenarios']['30_days']['realistic']:,.2f} ({data['price_prediction']['scenarios']['30_days']['change_pct']:+.1f}%)
90 días: ${data['price_prediction']['scenarios']['90_days']['realistic']:,.2f} ({data['price_prediction']['scenarios']['90_days']['change_pct']:+.1f}%)

=== RIESGO ===
Nivel de Riesgo: {data['risk_analysis'].get('risk_level', 'N/A')}
Volatilidad Anual: {data['risk_analysis'].get('volatility_annual', 0):.1f}%
Sharpe Ratio: {data['risk_analysis'].get('sharpe_ratio', 0):.2f}
Max Drawdown: {data['risk_analysis'].get('max_drawdown', 0):.1f}%

=== NOTICIAS Y SENTIMENT ===
Noticias Recientes: {data['news_sentiment'].get('news_count', 0)}
Sentiment Promedio: {data['news_sentiment'].get('average_sentiment', 50):.1f}/100 ({data['news_sentiment'].get('sentiment_label', 'NEUTRAL')})

Top 3 Noticias:
"""
        
        for i, news in enumerate(data['news_sentiment'].get('news_items', [])[:3], 1):
            prompt += f"\n{i}. [{news['published']}] {news['title']} (Sentiment: {news['sentiment']})"
        
        prompt += f"""

=== MÉTRICAS ON-CHAIN ===
Twitter Followers: {data['onchain_metrics'].get('twitter_followers', 0):,}
Reddit Subscribers: {data['onchain_metrics'].get('reddit_subscribers', 0):,}
GitHub Commits (4w): {data['onchain_metrics'].get('github_commits_4w', 0)}
Developer Score: {data['onchain_metrics'].get('developer_score', 0):.1f}
Community Score: {data['onchain_metrics'].get('community_score', 0):.1f}

Genera un análisis JSON con:
{{
  "recommendation": "COMPRA FUERTE / COMPRA / MANTENER / VENTA / VENTA FUERTE",
  "confidence": 0-100,
  "price_target_30d": precio objetivo en USD,
  "price_target_90d": precio objetivo en USD,
  "investment_thesis": "Tesis de inversión detallada (3-5 líneas)",
  "bull_case": "Caso alcista (3-5 puntos clave)",
  "bear_case": "Caso bajista (3-5 puntos clave)",
  "key_catalysts": ["catalizador 1", "catalizador 2", "catalizador 3"],
  "key_risks": ["riesgo 1", "riesgo 2", "riesgo 3"],
  "technical_outlook": "Perspectiva técnica (2-3 líneas)",
  "market_context": "Contexto del mercado crypto (2-3 líneas)",
  "timeframe": "CORTO PLAZO / MEDIANO PLAZO / LARGO PLAZO"
}}

IMPORTANTE REGLA DE CONSISTENCIA LÓGICA:
Asegúrate matemáticamente de que tu recomendación coincida con tus precios objetivos (price_target_30d y price_target_90d) comparados con el Precio Actual (${data['market_data'].get('price', 0):,.2f}).
Si tus precios objetivos proyectan una caída, NO DEBES recomendar "COMPRA". Recomienda "VENTA", "VENTA FUERTE" o "MANTENER". Si proyectan subida, recomienda "COMPRA".

IMPORTANTE: Responde SOLO con el JSON, sin texto adicional."""

        system_prompt = """Eres un analista experto en criptomonedas con 10+ años de experiencia.
Combinas análisis técnico, fundamental, on-chain y sentiment para dar recomendaciones precisas.
Conoces profundamente Bitcoin, Ethereum y Solana. Tu lógica de inversión debe ser IMPLACABLE y MATEMÁTICAMENTE COHERENTE con tus proyecciones.
Respondes EXCLUSIVAMENTE en ESPAÑOL y en formato JSON válido."""

        response = llm_client.generate(prompt, system=system_prompt)
        
        # Intentar parsear JSON
        import json
        import re
        
        # Limpiar response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            analysis = json.loads(json_str)
            return analysis
        else:
            return {"error": "Could not parse AI response", "raw": response[:500]}
        
    except Exception as e:
        log.error(f"Error generating AI analysis: {e}")
        return {"error": str(e)}


def analyze_all_cryptos(llm_client=None) -> dict:
    """Analiza las 3 criptomonedas principales."""
    results = {}
    
    for symbol in SUPPORTED_CRYPTOS:
        log.info(f"Analizando {symbol}...")
        results[symbol] = analyze_crypto_market(symbol, llm_client)
    
    # Calcular correlaciones localmente usando datos ya obtenidos
    correlations = _compute_correlations_local(results)
    
    # Agregar correlaciones a cada crypto
    for symbol in SUPPORTED_CRYPTOS:
        if symbol in results and not results[symbol].get("error"):
            results[symbol]["correlations"] = correlations.get(symbol, {})
    
    # Análisis comparativo
    results["comparative"] = _generate_comparative_analysis(results)
    
    return results


def _compute_correlations_local(all_data: dict) -> dict:
    """Calcula correlaciones localmente usando datos ya obtenidos."""
    try:
        symbols = ["BTC", "ETH", "SOL"]
        returns_data = {}
        
        for sym in symbols:
            if sym in all_data and not all_data[sym].get("error"):
                market_data = all_data[sym].get("market_data", {})
                prices = market_data.get("historical_prices", [])
                if prices and len(prices) > 1:
                    price_values = np.array([p[1] for p in prices])
                    returns_data[sym] = np.diff(price_values) / price_values[:-1]
        
        # Calcular correlaciones
        correlations = {}
        for sym1 in symbols:
            if sym1 in returns_data:
                correlations[sym1] = {}
                for sym2 in symbols:
                    if sym2 != sym1 and sym2 in returns_data:
                        # Asegurar misma longitud
                        min_len = min(len(returns_data[sym1]), len(returns_data[sym2]))
                        corr = np.corrcoef(returns_data[sym1][-min_len:], returns_data[sym2][-min_len:])[0, 1]
                        correlations[sym1][sym2] = float(corr)
        
        return correlations
        
    except Exception as e:
        log.error(f"Error computing correlations locally: {e}")
        return {}


def _generate_comparative_analysis(results: dict) -> dict:
    """Genera análisis comparativo entre las 3 cryptos."""
    try:
        comparison = {
            "market_caps": {},
            "price_changes_24h": {},
            "volatilities": {},
            "rsi_values": {},
            "predictions_30d": {},
            "risk_levels": {},
        }
        
        for symbol in SUPPORTED_CRYPTOS:
            if symbol in results and not results[symbol].get("error"):
                data = results[symbol]
                
                # Verificar que los datos existen antes de acceder
                if data.get("market_data") and not data["market_data"].get("error"):
                    comparison["market_caps"][symbol] = data["market_data"].get("market_cap", 0)
                    comparison["price_changes_24h"][symbol] = data["market_data"].get("price_change_24h", 0)
                
                if data.get("risk_analysis") and not data["risk_analysis"].get("error"):
                    comparison["volatilities"][symbol] = data["risk_analysis"].get("volatility_annual", 0)
                    comparison["risk_levels"][symbol] = data["risk_analysis"].get("risk_level", "N/A")
                
                if data.get("technical_analysis") and not data["technical_analysis"].get("error"):
                    comparison["rsi_values"][symbol] = data["technical_analysis"].get("rsi", 50)
                
                if data.get("price_prediction") and not data["price_prediction"].get("error"):
                    scenarios = data["price_prediction"].get("scenarios", {})
                    if "30_days" in scenarios:
                        comparison["predictions_30d"][symbol] = scenarios["30_days"].get("change_pct", 0)
        
        # Determinar mejor oportunidad (solo si hay datos)
        best_opportunity = "N/A"
        if comparison["predictions_30d"]:
            best_opportunity = max(comparison["predictions_30d"].items(), key=lambda x: x[1])[0]
        
        # Determinar más seguro (menor volatilidad)
        safest = "N/A"
        if comparison["volatilities"]:
            safest = min(comparison["volatilities"].items(), key=lambda x: x[1])[0]
        
        # Determinar más momentum (mayor cambio 24h)
        most_momentum = "N/A"
        if comparison["price_changes_24h"]:
            most_momentum = max(comparison["price_changes_24h"].items(), key=lambda x: x[1])[0]
        
        return {
            "comparison": comparison,
            "best_opportunity": best_opportunity,
            "safest": safest,
            "most_momentum": most_momentum,
        }
        
    except Exception as e:
        log.error(f"Error in comparative analysis: {e}")
        return {"error": str(e)}
