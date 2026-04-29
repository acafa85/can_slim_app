"""
Metals Intelligence - Análisis EXHAUSTIVO de Oro, Plata y Cobre.
Incluye: Análisis técnico, geopolítico, relación oro/plata, noticias de conflictos,
predicciones con escenarios probabilísticos, análisis de demanda/oferta.
"""

import logging
import requests
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from typing import Dict, List, Optional
import time

log = logging.getLogger(__name__)

# Metales soportados
SUPPORTED_METALS = ["GOLD", "SILVER", "COPPER"]
METAL_NAMES = {
    "GOLD": "Oro",
    "SILVER": "Plata",
    "COPPER": "Cobre"
}

# Símbolos para diferentes APIs
YAHOO_SYMBOLS = {
    "GOLD": "GC=F",      # Gold Futures
    "SILVER": "SI=F",    # Silver Futures
    "COPPER": "HG=F"     # Copper Futures
}

# ETFs alternativos
ETF_SYMBOLS = {
    "GOLD": "GLD",       # SPDR Gold Trust
    "SILVER": "SLV",     # iShares Silver Trust
    "COPPER": "CPER"     # United States Copper Index Fund
}


def analyze_metals_market(llm_client=None) -> dict:
    """
    Análisis EXHAUSTIVO de Oro, Plata y Cobre.
    
    Returns:
        Dict con análisis completo de los 3 metales + análisis comparativo
    """
    log.info("Iniciando análisis exhaustivo de metales preciosos")
    
    results = {}
    
    try:
        # Analizar cada metal
        for metal in SUPPORTED_METALS:
            log.info(f"Analizando {metal}...")
            results[metal] = _analyze_single_metal(metal)
        
        # Análisis de relación Oro/Plata
        results["gold_silver_ratio"] = _analyze_gold_silver_ratio(
            results.get("GOLD", {}),
            results.get("SILVER", {})
        )
        
        # Análisis geopolítico y noticias de conflictos
        results["geopolitical"] = _analyze_geopolitical_events()
        
        # Análisis comparativo
        results["comparative"] = _generate_metals_comparative(results)
        
        # Análisis con IA (si disponible)
        if llm_client:
            results["ai_master_analysis"] = _generate_metals_ai_analysis(results, llm_client)
        
        log.info("Análisis de metales completado")
        
    except Exception as e:
        log.error(f"Error en análisis de metales: {e}", exc_info=True)
        results["error"] = str(e)
    
    return results


def _analyze_single_metal(metal: str) -> dict:
    """Análisis exhaustivo de un metal individual."""
    try:
        result = {
            "metal": metal,
            "name": METAL_NAMES[metal],
            "timestamp": datetime.now().isoformat(),
        }
        
        # 1. Datos de mercado
        result["market_data"] = _fetch_metal_market_data(metal)
        
        # 2. Análisis técnico avanzado
        result["technical_analysis"] = _compute_metal_technical_indicators(metal, result["market_data"])
        
        # 3. Análisis fundamental (demanda/oferta)
        result["fundamental_analysis"] = _analyze_metal_fundamentals(metal)
        
        # 4. Noticias específicas del metal
        result["news_analysis"] = _fetch_metal_news(metal)
        
        # 5. Predicción de precios con escenarios
        result["price_prediction"] = _predict_metal_price_scenarios(metal, result["market_data"])
        
        # 6. Análisis de riesgo
        result["risk_analysis"] = _compute_metal_risk(metal, result["market_data"])
        
        # 7. Análisis estacional
        result["seasonal_analysis"] = _analyze_metal_seasonality(metal, result["market_data"])
        
        return result
        
    except Exception as e:
        log.error(f"Error analyzing {metal}: {e}")
        return {"error": str(e), "metal": metal}


def _fetch_metal_market_data(metal: str) -> dict:
    """Obtiene datos de mercado del metal usando Yahoo Finance."""
    try:
        from src.cache import tiingo_adapter as yf
        
        symbol = YAHOO_SYMBOLS[metal]
        
        # Obtener datos históricos (2 años para análisis estacional)
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="2y")
        
        if hist.empty:
            return {"error": f"No data available for {metal}"}
        
        # Precio actual
        current_price = hist['Close'].iloc[-1]
        
        # Calcular cambios de precio
        price_1d_ago = hist['Close'].iloc[-2] if len(hist) >= 2 else current_price
        price_7d_ago = hist['Close'].iloc[-7] if len(hist) >= 7 else current_price
        price_30d_ago = hist['Close'].iloc[-30] if len(hist) >= 30 else current_price
        price_90d_ago = hist['Close'].iloc[-90] if len(hist) >= 90 else current_price
        price_1y_ago = hist['Close'].iloc[-252] if len(hist) >= 252 else current_price
        
        price_change_1d = ((current_price - price_1d_ago) / price_1d_ago * 100) if price_1d_ago else 0
        price_change_7d = ((current_price - price_7d_ago) / price_7d_ago * 100) if price_7d_ago else 0
        price_change_30d = ((current_price - price_30d_ago) / price_30d_ago * 100) if price_30d_ago else 0
        price_change_90d = ((current_price - price_90d_ago) / price_90d_ago * 100) if price_90d_ago else 0
        price_change_1y = ((current_price - price_1y_ago) / price_1y_ago * 100) if price_1y_ago else 0
        
        # ATH y ATL
        ath = hist['High'].max()
        atl = hist['Low'].min()
        
        # Volumen promedio
        avg_volume = hist['Volume'].mean()
        
        # Preparar datos históricos para análisis técnico
        historical_prices = [[int(idx.timestamp() * 1000), float(price)] 
                            for idx, price in hist['Close'].items()]
        historical_volumes = [[int(idx.timestamp() * 1000), float(vol)] 
                             for idx, vol in hist['Volume'].items()]
        
        return {
            "price": float(current_price),
            "price_change_1d": float(price_change_1d),
            "price_change_7d": float(price_change_7d),
            "price_change_30d": float(price_change_30d),
            "price_change_90d": float(price_change_90d),
            "price_change_1y": float(price_change_1y),
            "ath": float(ath),
            "atl": float(atl),
            "avg_volume": float(avg_volume),
            "high_52w": float(hist['High'].tail(252).max()) if len(hist) >= 252 else float(ath),
            "low_52w": float(hist['Low'].tail(252).min()) if len(hist) >= 252 else float(atl),
            "historical_prices": historical_prices,
            "historical_volumes": historical_volumes,
            "symbol": symbol,
        }
        
    except Exception as e:
        log.error(f"Error fetching market data for {metal}: {e}")
        return {"error": str(e)}


def _compute_metal_technical_indicators(metal: str, market_data: dict) -> dict:
    """Calcula indicadores técnicos avanzados para metales."""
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
        
        # Soporte y resistencia (últimos 90 días)
        support = np.min(price_values[-90:]) if len(price_values) >= 90 else np.min(price_values)
        resistance = np.max(price_values[-90:]) if len(price_values) >= 90 else np.max(price_values)
        
        # Volatilidad
        returns = np.diff(price_values) / price_values[:-1]
        volatility_30d = np.std(returns[-30:]) * np.sqrt(252) * 100 if len(returns) >= 30 else 0
        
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
        
        # Golden Cross / Death Cross
        if sma_50 and sma_200:
            if sma_50 > sma_200:
                signals.append("GOLDEN CROSS (Alcista)")
            else:
                signals.append("DEATH CROSS (Bajista)")
        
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
    """Calcula EMA."""
    if len(prices) < period:
        return float(np.mean(prices))
    
    multiplier = 2 / (period + 1)
    ema = np.mean(prices[:period])
    
    for price in prices[period:]:
        ema = (price * multiplier) + (ema * (1 - multiplier))
    
    return float(ema)


def _calculate_rsi(prices: np.ndarray, period: int = 14) -> float:
    """Calcula RSI."""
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


def _analyze_metal_fundamentals(metal: str) -> dict:
    """Análisis fundamental: demanda, oferta, usos industriales."""
    try:
        # Datos fundamentales por metal
        fundamentals = {
            "GOLD": {
                "primary_use": "Reserva de valor, joyería, inversión",
                "industrial_demand_pct": 10,
                "investment_demand_pct": 40,
                "jewelry_demand_pct": 50,
                "major_producers": ["China", "Australia", "Rusia", "USA", "Canadá"],
                "major_consumers": ["India", "China", "USA", "Turquía"],
                "supply_factors": [
                    "Producción minera global",
                    "Reciclaje de oro",
                    "Ventas de bancos centrales"
                ],
                "demand_factors": [
                    "Demanda de joyería (India, China)",
                    "Inversión (ETFs, barras, monedas)",
                    "Bancos centrales (reservas)",
                    "Tecnología (electrónica)"
                ],
                "key_drivers": [
                    "Tasas de interés reales",
                    "Inflación",
                    "Fortaleza del dólar",
                    "Incertidumbre geopolítica",
                    "Demanda de refugio seguro"
                ],
            },
            "SILVER": {
                "primary_use": "Industrial, inversión, joyería",
                "industrial_demand_pct": 50,
                "investment_demand_pct": 25,
                "jewelry_demand_pct": 25,
                "major_producers": ["México", "Perú", "China", "Rusia", "Chile"],
                "major_consumers": ["USA", "India", "China", "Japón"],
                "supply_factors": [
                    "Producción minera",
                    "Reciclaje industrial",
                    "Subproducto de minería de otros metales"
                ],
                "demand_factors": [
                    "Industria (electrónica, solar, médica)",
                    "Inversión (ETFs, monedas)",
                    "Joyería y platería",
                    "Fotografía (decreciente)"
                ],
                "key_drivers": [
                    "Demanda industrial (tecnología, energía solar)",
                    "Relación oro/plata",
                    "Inflación",
                    "Fortaleza del dólar",
                    "Crecimiento económico global"
                ],
            },
            "COPPER": {
                "primary_use": "Industrial (construcción, eléctrico)",
                "industrial_demand_pct": 95,
                "investment_demand_pct": 5,
                "jewelry_demand_pct": 0,
                "major_producers": ["Chile", "Perú", "China", "USA", "Congo"],
                "major_consumers": ["China", "USA", "Alemania", "Japón", "India"],
                "supply_factors": [
                    "Producción minera",
                    "Reciclaje de chatarra",
                    "Inventarios de intercambio"
                ],
                "demand_factors": [
                    "Construcción e infraestructura",
                    "Equipos eléctricos y electrónicos",
                    "Transporte (vehículos eléctricos)",
                    "Maquinaria industrial"
                ],
                "key_drivers": [
                    "Crecimiento económico (especialmente China)",
                    "Infraestructura y construcción",
                    "Vehículos eléctricos y energías renovables",
                    "Inventarios de intercambio",
                    "Huelgas mineras y disrupciones de suministro"
                ],
            },
        }
        
        return fundamentals.get(metal, {"error": "Metal not found"})
        
    except Exception as e:
        log.error(f"Error analyzing fundamentals for {metal}: {e}")
        return {"error": str(e)}


def _fetch_metal_news(metal: str) -> dict:
    """Obtiene noticias específicas del metal."""
    try:
        # Buscar noticias relacionadas con el metal
        search_terms = {
            "GOLD": "gold price OR gold market OR gold investment",
            "SILVER": "silver price OR silver market OR silver investment",
            "COPPER": "copper price OR copper market OR copper demand"
        }
        
        query = search_terms.get(metal, metal.lower())
        
        # Usar NewsAPI o similar (aquí simulado)
        # En producción, usar una API real de noticias
        
        return {
            "news_count": 0,
            "news_items": [],
            "info": "News fetching requires NewsAPI key"
        }
        
    except Exception as e:
        log.error(f"Error fetching news for {metal}: {e}")
        return {"error": str(e)}


def _predict_metal_price_scenarios(metal: str, market_data: dict) -> dict:
    """Predice precios con múltiples escenarios y probabilidades."""
    try:
        if market_data.get("error"):
            return {"error": "No market data available"}
        
        prices = market_data.get("historical_prices", [])
        if not prices or len(prices) < 30:
            return {"error": "Insufficient price data"}
        
        price_values = np.array([p[1] for p in prices])
        current_price = price_values[-1]
        
        # Calcular volatilidad histórica
        returns = np.diff(price_values) / price_values[:-1]
        volatility_daily = np.std(returns[-90:]) if len(returns) >= 90 else np.std(returns)
        
        # Calcular tendencia
        x = np.arange(len(price_values[-90:]))
        coeffs = np.polyfit(x, price_values[-90:], 1)
        trend_slope = coeffs[0]
        
        # Escenarios con probabilidades
        scenarios = {}
        
        # Horizonte 30 días
        days_30 = 30
        drift_30 = trend_slope * days_30
        vol_30 = volatility_daily * np.sqrt(days_30)
        
        scenarios["30_days"] = {
            "bullish": {
                "price": float(current_price + drift_30 + (2 * vol_30 * current_price)),
                "change_pct": float(((drift_30 + (2 * vol_30 * current_price)) / current_price) * 100),
                "probability": 20,
                "description": "Escenario alcista fuerte: Conflictos geopolíticos intensos, alta inflación, debilidad del dólar"
            },
            "moderate_bullish": {
                "price": float(current_price + drift_30 + (vol_30 * current_price)),
                "change_pct": float(((drift_30 + (vol_30 * current_price)) / current_price) * 100),
                "probability": 30,
                "description": "Escenario alcista moderado: Tensiones geopolíticas, inflación controlada, demanda estable"
            },
            "base": {
                "price": float(current_price + drift_30),
                "change_pct": float((drift_30 / current_price) * 100),
                "probability": 30,
                "description": "Escenario base: Continuación de tendencia actual, sin cambios mayores"
            },
            "moderate_bearish": {
                "price": float(current_price + drift_30 - (vol_30 * current_price)),
                "change_pct": float(((drift_30 - (vol_30 * current_price)) / current_price) * 100),
                "probability": 15,
                "description": "Escenario bajista moderado: Fortaleza del dólar, tasas de interés altas, demanda débil"
            },
            "bearish": {
                "price": float(current_price + drift_30 - (2 * vol_30 * current_price)),
                "change_pct": float(((drift_30 - (2 * vol_30 * current_price)) / current_price) * 100),
                "probability": 5,
                "description": "Escenario bajista fuerte: Resolución de conflictos, deflación, dólar muy fuerte"
            },
        }
        
        # Horizonte 90 días
        days_90 = 90
        drift_90 = trend_slope * days_90
        vol_90 = volatility_daily * np.sqrt(days_90)
        
        scenarios["90_days"] = {
            "bullish": {
                "price": float(current_price + drift_90 + (2 * vol_90 * current_price)),
                "change_pct": float(((drift_90 + (2 * vol_90 * current_price)) / current_price) * 100),
                "probability": 20,
            },
            "moderate_bullish": {
                "price": float(current_price + drift_90 + (vol_90 * current_price)),
                "change_pct": float(((drift_90 + (vol_90 * current_price)) / current_price) * 100),
                "probability": 30,
            },
            "base": {
                "price": float(current_price + drift_90),
                "change_pct": float((drift_90 / current_price) * 100),
                "probability": 30,
            },
            "moderate_bearish": {
                "price": float(current_price + drift_90 - (vol_90 * current_price)),
                "change_pct": float(((drift_90 - (vol_90 * current_price)) / current_price) * 100),
                "probability": 15,
            },
            "bearish": {
                "price": float(current_price + drift_90 - (2 * vol_90 * current_price)),
                "change_pct": float(((drift_90 - (2 * vol_90 * current_price)) / current_price) * 100),
                "probability": 5,
            },
        }
        
        # Horizonte 1 año
        days_365 = 365
        drift_365 = trend_slope * days_365
        vol_365 = volatility_daily * np.sqrt(days_365)
        
        scenarios["1_year"] = {
            "bullish": {
                "price": float(current_price + drift_365 + (2 * vol_365 * current_price)),
                "change_pct": float(((drift_365 + (2 * vol_365 * current_price)) / current_price) * 100),
                "probability": 20,
            },
            "moderate_bullish": {
                "price": float(current_price + drift_365 + (vol_365 * current_price)),
                "change_pct": float(((drift_365 + (vol_365 * current_price)) / current_price) * 100),
                "probability": 30,
            },
            "base": {
                "price": float(current_price + drift_365),
                "change_pct": float((drift_365 / current_price) * 100),
                "probability": 30,
            },
            "moderate_bearish": {
                "price": float(current_price + drift_365 - (vol_365 * current_price)),
                "change_pct": float(((drift_365 - (vol_365 * current_price)) / current_price) * 100),
                "probability": 15,
            },
            "bearish": {
                "price": float(current_price + drift_365 - (2 * vol_365 * current_price)),
                "change_pct": float(((drift_365 - (2 * vol_365 * current_price)) / current_price) * 100),
                "probability": 5,
            },
        }
        
        return {
            "current_price": float(current_price),
            "scenarios": scenarios,
            "volatility_daily": float(volatility_daily * 100),
            "trend_direction": "ALCISTA" if trend_slope > 0 else "BAJISTA",
        }
        
    except Exception as e:
        log.error(f"Error predicting price scenarios: {e}")
        return {"error": str(e)}



def _compute_metal_risk(metal: str, market_data: dict) -> dict:
    """Calcula métricas de riesgo."""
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
        volatility_annual = volatility_daily * np.sqrt(252)
        
        # Sharpe Ratio (asumiendo risk-free rate de 4%)
        risk_free_rate = 0.04
        avg_return = np.mean(returns) * 252
        sharpe = (avg_return - risk_free_rate) / (volatility_annual / 100) if volatility_annual > 0 else 0
        
        # Max Drawdown
        cumulative = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = np.min(drawdown) * 100
        
        # VaR 95%
        var_95 = np.percentile(returns, 5) * 100
        
        # Sortino Ratio
        downside_returns = returns[returns < 0]
        downside_std = np.std(downside_returns) * np.sqrt(252) if len(downside_returns) > 0 else 0.01
        sortino = (avg_return - risk_free_rate) / downside_std if downside_std > 0 else 0
        
        # Clasificación de riesgo
        if volatility_annual > 30:
            risk_level = "ALTO"
        elif volatility_annual > 20:
            risk_level = "MEDIO-ALTO"
        elif volatility_annual > 15:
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
        log.error(f"Error computing risk: {e}")
        return {"error": str(e)}


def _analyze_metal_seasonality(metal: str, market_data: dict) -> dict:
    """Analiza patrones estacionales del metal."""
    try:
        if market_data.get("error"):
            return {"error": "No market data available"}
        
        prices = market_data.get("historical_prices", [])
        if not prices or len(prices) < 365:
            return {"info": "Insufficient data for seasonal analysis (need 1+ years)"}
        
        # Convertir a DataFrame para análisis estacional
        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['month'] = df['date'].dt.month
        df['returns'] = df['price'].pct_change()
        
        # Retornos promedio por mes
        monthly_returns = df.groupby('month')['returns'].mean() * 100
        
        # Identificar mejores y peores meses
        best_months = monthly_returns.nlargest(3)
        worst_months = monthly_returns.nsmallest(3)
        
        month_names = {
            1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
            5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
            9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
        }
        
        return {
            "best_months": [{"month": month_names[m], "avg_return": f"{r:.2f}%"} 
                           for m, r in best_months.items()],
            "worst_months": [{"month": month_names[m], "avg_return": f"{r:.2f}%"} 
                            for m, r in worst_months.items()],
            "monthly_returns": {month_names[m]: f"{r:.2f}%" 
                               for m, r in monthly_returns.items()},
        }
        
    except Exception as e:
        log.error(f"Error analyzing seasonality: {e}")
        return {"error": str(e)}


def _analyze_gold_silver_ratio(gold_data: dict, silver_data: dict) -> dict:
    """Analiza la relación oro/plata y oportunidades de trading."""
    try:
        if gold_data.get("error") or silver_data.get("error"):
            return {"error": "Missing data for gold or silver"}
        
        gold_market = gold_data.get("market_data", {})
        silver_market = silver_data.get("market_data", {})
        
        gold_price = gold_market.get("price", 0)
        silver_price = silver_market.get("price", 0)
        
        if not gold_price or not silver_price:
            return {"error": "Missing price data"}
        
        # Calcular ratio actual
        current_ratio = gold_price / silver_price
        
        # Ratios históricos (promedios conocidos)
        historical_avg = 70  # Promedio histórico aproximado
        historical_low = 40  # Mínimo histórico reciente
        historical_high = 100  # Máximo histórico reciente
        
        # Análisis del ratio
        if current_ratio > 80:
            analysis = "PLATA SUBVALUADA"
            recommendation = "COMPRAR PLATA / VENDER ORO"
            explanation = f"Ratio {current_ratio:.1f} está muy alto. Históricamente, cuando el ratio supera 80, la plata tiende a superar al oro en rendimiento."
        elif current_ratio < 60:
            analysis = "ORO SUBVALUADO"
            recommendation = "COMPRAR ORO / VENDER PLATA"
            explanation = f"Ratio {current_ratio:.1f} está bajo. Históricamente, cuando el ratio cae por debajo de 60, el oro tiende a superar a la plata."
        else:
            analysis = "RATIO NEUTRAL"
            recommendation = "MANTENER AMBOS"
            explanation = f"Ratio {current_ratio:.1f} está en rango normal. No hay señal clara de sobre/subvaluación."
        
        # Calcular histórico del ratio si tenemos datos
        gold_prices = gold_market.get("historical_prices", [])
        silver_prices = silver_market.get("historical_prices", [])
        
        historical_ratios = []
        if gold_prices and silver_prices:
            min_len = min(len(gold_prices), len(silver_prices))
            for i in range(min_len):
                g_price = gold_prices[i][1]
                s_price = silver_prices[i][1]
                if s_price > 0:
                    historical_ratios.append(g_price / s_price)
        
        ratio_avg_90d = np.mean(historical_ratios[-90:]) if len(historical_ratios) >= 90 else current_ratio
        ratio_max_90d = np.max(historical_ratios[-90:]) if len(historical_ratios) >= 90 else current_ratio
        ratio_min_90d = np.min(historical_ratios[-90:]) if len(historical_ratios) >= 90 else current_ratio
        
        return {
            "current_ratio": float(current_ratio),
            "historical_avg": historical_avg,
            "historical_low": historical_low,
            "historical_high": historical_high,
            "ratio_avg_90d": float(ratio_avg_90d),
            "ratio_max_90d": float(ratio_max_90d),
            "ratio_min_90d": float(ratio_min_90d),
            "analysis": analysis,
            "recommendation": recommendation,
            "explanation": explanation,
            "gold_price": float(gold_price),
            "silver_price": float(silver_price),
        }
        
    except Exception as e:
        log.error(f"Error analyzing gold/silver ratio: {e}")
        return {"error": str(e)}


def _analyze_geopolitical_events() -> dict:
    """Analiza eventos geopolíticos y su impacto en metales preciosos."""
    try:
        # Buscar noticias de conflictos, guerras, tensiones
        geopolitical_keywords = [
            "war", "conflict", "iran", "israel", "russia", "ukraine",
            "china", "taiwan", "north korea", "middle east", "sanctions",
            "military", "tension", "crisis", "nuclear"
        ]
        
        # Usar NewsAPI o similar para buscar noticias
        # Aquí simulamos el análisis
        
        # Eventos actuales conocidos (actualizar manualmente o con API)
        current_events = [
            {
                "event": "Tensiones Irán-Israel",
                "severity": "ALTA",
                "impact_on_gold": "ALCISTA",
                "impact_on_silver": "ALCISTA",
                "impact_on_copper": "NEUTRAL",
                "description": "Conflicto en Medio Oriente aumenta demanda de refugio seguro",
                "probability": 80,
            },
            {
                "event": "Guerra Rusia-Ucrania",
                "severity": "ALTA",
                "impact_on_gold": "ALCISTA",
                "impact_on_silver": "ALCISTA",
                "impact_on_copper": "BAJISTA",
                "description": "Conflicto prolongado mantiene incertidumbre geopolítica alta",
                "probability": 90,
            },
            {
                "event": "Tensiones China-Taiwan",
                "severity": "MEDIA",
                "impact_on_gold": "ALCISTA",
                "impact_on_silver": "NEUTRAL",
                "impact_on_copper": "BAJISTA",
                "description": "Riesgo de escalada afecta comercio global y demanda industrial",
                "probability": 40,
            },
        ]
        
        # Análisis agregado
        gold_bullish_count = sum(1 for e in current_events if e["impact_on_gold"] == "ALCISTA")
        silver_bullish_count = sum(1 for e in current_events if e["impact_on_silver"] == "ALCISTA")
        copper_bearish_count = sum(1 for e in current_events if e["impact_on_copper"] == "BAJISTA")
        
        overall_sentiment = {
            "gold": "ALCISTA FUERTE" if gold_bullish_count >= 2 else "ALCISTA",
            "silver": "ALCISTA" if silver_bullish_count >= 2 else "NEUTRAL",
            "copper": "BAJISTA" if copper_bearish_count >= 2 else "NEUTRAL",
        }
        
        return {
            "current_events": current_events,
            "overall_sentiment": overall_sentiment,
            "risk_level": "ALTO",
            "recommendation": "Aumentar exposición a metales preciosos (oro y plata) como refugio seguro",
            "timestamp": datetime.now().isoformat(),
        }
        
    except Exception as e:
        log.error(f"Error analyzing geopolitical events: {e}")
        return {"error": str(e)}


def _generate_metals_comparative(results: dict) -> dict:
    """Genera análisis comparativo entre los 3 metales."""
    try:
        comparison = {
            "prices": {},
            "price_changes_30d": {},
            "volatilities": {},
            "rsi_values": {},
            "trends": {},
            "risk_levels": {},
        }
        
        for metal in SUPPORTED_METALS:
            if metal in results and not results[metal].get("error"):
                data = results[metal]
                
                if data.get("market_data") and not data["market_data"].get("error"):
                    comparison["prices"][metal] = data["market_data"].get("price", 0)
                    comparison["price_changes_30d"][metal] = data["market_data"].get("price_change_30d", 0)
                
                if data.get("technical_analysis") and not data["technical_analysis"].get("error"):
                    comparison["rsi_values"][metal] = data["technical_analysis"].get("rsi", 50)
                    comparison["trends"][metal] = data["technical_analysis"].get("trend", "N/A")
                
                if data.get("risk_analysis") and not data["risk_analysis"].get("error"):
                    comparison["volatilities"][metal] = data["risk_analysis"].get("volatility_annual", 0)
                    comparison["risk_levels"][metal] = data["risk_analysis"].get("risk_level", "N/A")
        
        # Determinar mejor oportunidad
        best_opportunity = "N/A"
        if comparison["price_changes_30d"]:
            # Considerar tanto cambio de precio como RSI
            scores = {}
            for metal in SUPPORTED_METALS:
                if metal in comparison["price_changes_30d"] and metal in comparison["rsi_values"]:
                    # Score: cambio positivo + RSI bajo (sobreventa) = oportunidad
                    change = comparison["price_changes_30d"][metal]
                    rsi = comparison["rsi_values"][metal]
                    score = change + (50 - rsi) * 0.5  # Bonus si RSI bajo
                    scores[metal] = score
            
            if scores:
                best_opportunity = max(scores.items(), key=lambda x: x[1])[0]
        
        # Determinar más seguro (menor volatilidad)
        safest = "N/A"
        if comparison["volatilities"]:
            safest = min(comparison["volatilities"].items(), key=lambda x: x[1])[0]
        
        # Determinar más momentum
        most_momentum = "N/A"
        if comparison["price_changes_30d"]:
            most_momentum = max(comparison["price_changes_30d"].items(), key=lambda x: x[1])[0]
        
        return {
            "comparison": comparison,
            "best_opportunity": best_opportunity,
            "safest": safest,
            "most_momentum": most_momentum,
        }
        
    except Exception as e:
        log.error(f"Error in comparative analysis: {e}")
        return {"error": str(e)}


def _generate_metals_ai_analysis(results: dict, llm_client) -> dict:
    """Genera análisis maestro con IA integrando todos los datos."""
    try:
        # Construir prompt exhaustivo
        prompt = """Analiza EXHAUSTIVAMENTE el mercado de metales preciosos (Oro, Plata, Cobre) como el MEJOR TRADER PROFESIONAL DEL PLANETA.

=== CONTEXTO GEOPOLÍTICO ===
"""
        
        geopolitical = results.get("geopolitical", {})
        if geopolitical and not geopolitical.get("error"):
            prompt += f"Nivel de Riesgo: {geopolitical.get('risk_level', 'N/A')}\n"
            prompt += f"Recomendación Geopolítica: {geopolitical.get('recommendation', 'N/A')}\n\n"
            
            events = geopolitical.get("current_events", [])
            if events:
                prompt += "Eventos Actuales:\n"
                for event in events:
                    prompt += f"- {event['event']} (Severidad: {event['severity']}, Probabilidad: {event['probability']}%)\n"
                    prompt += f"  Impacto Oro: {event['impact_on_gold']}, Plata: {event['impact_on_silver']}, Cobre: {event['impact_on_copper']}\n"
        
        # Datos de cada metal
        for metal in SUPPORTED_METALS:
            if metal in results and not results[metal].get("error"):
                data = results[metal]
                name = METAL_NAMES[metal]
                
                prompt += f"\n=== {name.upper()} ({metal}) ===\n"
                
                market = data.get("market_data", {})
                if market and not market.get("error"):
                    prompt += f"Precio: ${market.get('price', 0):,.2f}\n"
                    prompt += f"Cambio 30d: {market.get('price_change_30d', 0):+.2f}%\n"
                    prompt += f"Cambio 1y: {market.get('price_change_1y', 0):+.2f}%\n"
                
                technical = data.get("technical_analysis", {})
                if technical and not technical.get("error"):
                    prompt += f"Tendencia: {technical.get('trend', 'N/A')}\n"
                    prompt += f"RSI: {technical.get('rsi', 50):.1f}\n"
                    prompt += f"Señales: {', '.join(technical.get('signals', []))}\n"
                
                prediction = data.get("price_prediction", {})
                if prediction and not prediction.get("error"):
                    scenarios_30d = prediction.get("scenarios", {}).get("30_days", {})
                    if scenarios_30d:
                        prompt += f"\nPredicciones 30 días:\n"
                        for scenario_name, scenario_data in scenarios_30d.items():
                            if isinstance(scenario_data, dict):
                                prompt += f"- {scenario_name}: ${scenario_data.get('price', 0):,.2f} ({scenario_data.get('change_pct', 0):+.1f}%) [Prob: {scenario_data.get('probability', 0)}%]\n"
        
        # Relación Oro/Plata
        gs_ratio = results.get("gold_silver_ratio", {})
        if gs_ratio and not gs_ratio.get("error"):
            prompt += f"\n=== RELACIÓN ORO/PLATA ===\n"
            prompt += f"Ratio Actual: {gs_ratio.get('current_ratio', 0):.1f}\n"
            prompt += f"Análisis: {gs_ratio.get('analysis', 'N/A')}\n"
            prompt += f"Recomendación: {gs_ratio.get('recommendation', 'N/A')}\n"
            prompt += f"Explicación: {gs_ratio.get('explanation', 'N/A')}\n"
        
        prompt += """

GENERA UN ANÁLISIS JSON EXHAUSTIVO con:
{
  "market_outlook": "Perspectiva general del mercado de metales (1-2 frases, una sola linea)",
  "geopolitical_impact": "Impacto de eventos geopolíticos actuales (1-2 frases, una sola linea)",
  "recommendations": {
    "gold": {
      "action": "COMPRA FUERTE / COMPRA / MANTENER / VENTA / VENTA FUERTE",
      "confidence": 0-100,
      "price_target_30d": precio en USD (numero),
      "price_target_1y": precio en USD (numero),
      "reasoning": "Razones detalladas (1-2 frases, una sola linea)"
    },
    "silver": { ... mismo formato ... },
    "copper": { ... mismo formato ... }
  },
  "portfolio_allocation": {
    "gold_pct": porcentaje recomendado (numero),
    "silver_pct": porcentaje recomendado (numero),
    "copper_pct": porcentaje recomendado (numero),
    "cash_pct": porcentaje en efectivo (numero),
    "reasoning": "Explicacion de la asignacion en 1 frase"
  },
  "key_catalysts": ["catalizador 1", "catalizador 2", "catalizador 3"],
  "key_risks": ["riesgo 1", "riesgo 2", "riesgo 3"],
  "trading_strategy": "Estrategia de trading en 1 frase",
  "best_entry_points": {
    "gold": "Punto de entrada optimo en 1 frase",
    "silver": "Punto de entrada optimo en 1 frase",
    "copper": "Punto de entrada optimo en 1 frase"
  },
  "stop_loss_levels": {
    "gold": precio de stop loss en USD (NUMERO, ej: 2450.50),
    "silver": precio de stop loss en USD (NUMERO, ej: 28.75),
    "copper": precio de stop loss en USD (NUMERO, ej: 4.25)
  }
}

CRITICO: 
- Cada valor de tipo string debe estar en UNA SOLA LINEA, sin saltos de linea dentro de comillas.
- Los precios (price_target_30d, price_target_1y, stop_loss_levels) deben ser NUMEROS, no strings.
- Calcula stop_loss_levels basandote en el precio actual menos 5-8% (soporte tecnico).
IMPORTANTE: Responde SOLO con el JSON, sin texto adicional. Analisis en ESPANOL."""

        system_prompt = """Eres el MEJOR TRADER PROFESIONAL DE METALES PRECIOSOS del planeta.
Tienes 30+ años de experiencia en oro, plata y cobre.
Combinas análisis técnico, fundamental, geopolítico y macroeconómico.
Tus predicciones son precisas y tus recomendaciones son accionables.
Respondes EXCLUSIVAMENTE en ESPAÑOL y en formato JSON válido."""

        response = llm_client.generate(prompt, system=system_prompt)
        
        # Parsear JSON con parser robusto
        from src.analysis.master_report import _parse_json
        analysis = _parse_json(response)
        
        if analysis:
            # Asegurar que stop_loss_levels tenga valores numéricos
            if "stop_loss_levels" not in analysis or not isinstance(analysis.get("stop_loss_levels"), dict):
                analysis["stop_loss_levels"] = {}
            
            stop_loss = analysis["stop_loss_levels"]
            
            # Calcular stop loss por defecto si no existen (precio actual - 7%)
            for metal in SUPPORTED_METALS:
                if metal in results and not results[metal].get("error"):
                    market = results[metal].get("market_data", {})
                    current_price = market.get("price", 0)
                    
                    if current_price and (not stop_loss.get(metal) or not isinstance(stop_loss.get(metal), (int, float))):
                        # Stop loss = precio actual - 7%
                        stop_loss[metal] = round(current_price * 0.93, 2)
            
            return analysis
        
        return {"error": "Could not parse AI response", "raw": response[:500]}
        
    except Exception as e:
        log.error(f"Error generating AI analysis: {e}")
        return {"error": str(e)}
