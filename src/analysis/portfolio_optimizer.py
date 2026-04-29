"""
Portfolio Optimization - Basado en Capítulo 7 de "Investing for Programmers"
Implementa optimización de Markowitz (Modern Portfolio Theory)
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from src.cache import tiingo_adapter as yf
from datetime import datetime, timedelta
import logging

log = logging.getLogger(__name__)


def get_portfolio_data(tickers: list, period: str = "1y"):
    """Descarga datos históricos para un portfolio de tickers."""
    try:
        raw = yf.download(tickers, period=period, progress=False)
        data = raw['Close'] if 'Close' in raw.columns else raw['Adj Close']
        if isinstance(data, pd.Series):
            data = data.to_frame()
        return data.dropna()
    except Exception as e:
        log.error(f"Error descargando datos de portfolio: {e}")
        return pd.DataFrame()


def calculate_returns(prices: pd.DataFrame):
    """Calcula retornos diarios."""
    return prices.pct_change().dropna()


def portfolio_stats(weights, mean_returns, cov_matrix, risk_free_rate=0.02):
    """
    Calcula estadísticas del portfolio.
    
    Returns:
        tuple: (expected_return, volatility, sharpe_ratio)
    """
    # Retorno esperado anualizado
    portfolio_return = np.sum(mean_returns * weights) * 252
    
    # Volatilidad anualizada
    portfolio_std = np.sqrt(np.dot(weights.T, np.dot(cov_matrix * 252, weights)))
    
    # Sharpe Ratio
    sharpe_ratio = (portfolio_return - risk_free_rate) / portfolio_std
    
    return portfolio_return, portfolio_std, sharpe_ratio


def negative_sharpe(weights, mean_returns, cov_matrix, risk_free_rate=0.02):
    """Función objetivo para maximizar Sharpe Ratio (minimizamos el negativo)."""
    return -portfolio_stats(weights, mean_returns, cov_matrix, risk_free_rate)[2]


def portfolio_volatility(weights, mean_returns, cov_matrix):
    """Calcula volatilidad del portfolio."""
    return portfolio_stats(weights, mean_returns, cov_matrix)[1]


def optimize_portfolio(tickers: list, objective: str = "max_sharpe", 
                      target_return: float = None, risk_free_rate: float = 0.02):
    """
    Optimiza portfolio usando Modern Portfolio Theory.
    
    Args:
        tickers: Lista de tickers
        objective: "max_sharpe", "min_volatility", "efficient_return"
        target_return: Retorno objetivo (solo para efficient_return)
        risk_free_rate: Tasa libre de riesgo (default 2%)
    
    Returns:
        dict con pesos óptimos y estadísticas
    """
    try:
        # Descargar datos
        prices = get_portfolio_data(tickers)
        if prices.empty:
            return {"error": "No se pudieron descargar datos"}
        
        # Calcular retornos
        returns = calculate_returns(prices)
        mean_returns = returns.mean()
        cov_matrix = returns.cov()
        
        # Número de activos
        num_assets = len(tickers)
        
        # Restricciones: suma de pesos = 1
        constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
        
        # Bounds: cada peso entre 0 y 1 (no short selling)
        bounds = tuple((0, 1) for _ in range(num_assets))
        
        # Pesos iniciales (equiponderado)
        init_weights = np.array([1/num_assets] * num_assets)
        
        # Optimizar según objetivo
        if objective == "max_sharpe":
            # Maximizar Sharpe Ratio
            result = minimize(
                negative_sharpe,
                init_weights,
                args=(mean_returns, cov_matrix, risk_free_rate),
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
        
        elif objective == "min_volatility":
            # Minimizar volatilidad
            result = minimize(
                portfolio_volatility,
                init_weights,
                args=(mean_returns, cov_matrix),
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
        
        elif objective == "efficient_return" and target_return is not None:
            # Portfolio eficiente para un retorno objetivo
            constraints = (
                {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
                {'type': 'eq', 'fun': lambda x: np.sum(mean_returns * x) * 252 - target_return}
            )
            result = minimize(
                portfolio_volatility,
                init_weights,
                args=(mean_returns, cov_matrix),
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
        else:
            return {"error": "Objetivo no válido"}
        
        if not result.success:
            return {"error": f"Optimización falló: {result.message}"}
        
        # Pesos óptimos
        optimal_weights = result.x
        
        # Estadísticas del portfolio óptimo
        opt_return, opt_volatility, opt_sharpe = portfolio_stats(
            optimal_weights, mean_returns, cov_matrix, risk_free_rate
        )
        
        # Portfolio equiponderado para comparación
        equal_weights = np.array([1/num_assets] * num_assets)
        eq_return, eq_volatility, eq_sharpe = portfolio_stats(
            equal_weights, mean_returns, cov_matrix, risk_free_rate
        )
        
        # Construir resultado
        allocation = {
            ticker: float(weight) 
            for ticker, weight in zip(tickers, optimal_weights)
            if weight > 0.01  # Solo mostrar pesos > 1%
        }
        
        return {
            "tickers": tickers,
            "objective": objective,
            "optimal_weights": allocation,
            "optimal_stats": {
                "expected_return": float(opt_return),
                "volatility": float(opt_volatility),
                "sharpe_ratio": float(opt_sharpe)
            },
            "equal_weight_stats": {
                "expected_return": float(eq_return),
                "volatility": float(eq_volatility),
                "sharpe_ratio": float(eq_sharpe)
            },
            "improvement": {
                "return_diff": float(opt_return - eq_return),
                "volatility_diff": float(eq_volatility - opt_volatility),
                "sharpe_diff": float(opt_sharpe - eq_sharpe)
            },
            "risk_free_rate": risk_free_rate,
            "period_analyzed": "1 year"
        }
        
    except Exception as e:
        log.error(f"Error en optimización de portfolio: {e}")
        return {"error": str(e)}


def generate_efficient_frontier(tickers: list, num_portfolios: int = 100):
    """
    Genera la frontera eficiente de Markowitz.
    
    Returns:
        dict con puntos de la frontera eficiente
    """
    try:
        prices = get_portfolio_data(tickers)
        if prices.empty:
            return {"error": "No se pudieron descargar datos"}
        
        returns = calculate_returns(prices)
        mean_returns = returns.mean()
        cov_matrix = returns.cov()
        
        # Rango de retornos objetivo
        min_return = mean_returns.min() * 252
        max_return = mean_returns.max() * 252
        target_returns = np.linspace(min_return, max_return, num_portfolios)
        
        frontier_volatility = []
        frontier_returns = []
        frontier_sharpe = []
        
        for target in target_returns:
            result = optimize_portfolio(
                tickers, 
                objective="efficient_return",
                target_return=target
            )
            
            if "error" not in result:
                stats = result["optimal_stats"]
                frontier_returns.append(stats["expected_return"])
                frontier_volatility.append(stats["volatility"])
                frontier_sharpe.append(stats["sharpe_ratio"])
        
        return {
            "returns": frontier_returns,
            "volatility": frontier_volatility,
            "sharpe": frontier_sharpe,
            "tickers": tickers
        }
        
    except Exception as e:
        log.error(f"Error generando frontera eficiente: {e}")
        return {"error": str(e)}


def calculate_shiller_pe():
    """
    Calcula el Shiller P/E Ratio (CAPE - Cyclically Adjusted Price-to-Earnings).
    Usa datos del S&P 500.
    
    Basado en Capítulo 7 del libro.
    """
    try:
        # Descargar datos del S&P 500
        sp500 = yf.Ticker("^GSPC")
        
        # Obtener datos históricos (10 años para calcular earnings promedio)
        hist = sp500.history(period="10y")
        
        if hist.empty:
            return {"error": "No se pudieron obtener datos del S&P 500"}
        
        # Precio actual
        current_price = hist['Close'].iloc[-1]
        
        # Intentar obtener P/E de múltiples fuentes
        trailing_pe = None
        forward_pe = None
        
        try:
            info = sp500.info
            trailing_pe = info.get('trailingPE')
            forward_pe = info.get('forwardPE')
        except Exception as e:
            log.warning(f"No se pudo obtener info del S&P 500: {e}")
        
        # Si no hay trailing_pe, intentar calcular usando SPY (ETF del S&P 500)
        if not trailing_pe:
            try:
                spy = yf.Ticker("SPY")
                spy_info = spy.info
                trailing_pe = spy_info.get('trailingPE')
                forward_pe = spy_info.get('forwardPE')
                log.info(f"Usando P/E de SPY: trailing={trailing_pe}, forward={forward_pe}")
            except Exception as e:
                log.warning(f"No se pudo obtener info de SPY: {e}")
        
        # Si aún no hay P/E, usar aproximación histórica
        if not trailing_pe:
            # Aproximación: P/E promedio histórico del S&P 500 es ~20
            trailing_pe = 20.0
            log.warning("Usando P/E aproximado de 20 (promedio histórico)")
        
        # Interpretación del Shiller P/E
        # Históricamente:
        # < 15: Mercado infravalorado
        # 15-25: Valoración normal
        # > 25: Mercado sobrevalorado
        # > 30: Burbuja potencial
        
        interpretation = "N/A"
        if trailing_pe:
            if trailing_pe < 15:
                interpretation = "INFRAVALORADO - Oportunidad de compra"
            elif trailing_pe < 25:
                interpretation = "VALORACIÓN NORMAL"
            elif trailing_pe < 30:
                interpretation = "SOBREVALORADO - Precaución"
            else:
                interpretation = "BURBUJA POTENCIAL - Alto riesgo"
        
        return {
            "index": "S&P 500",
            "current_price": float(current_price),
            "trailing_pe": float(trailing_pe) if trailing_pe else None,
            "forward_pe": float(forward_pe) if forward_pe else None,
            "interpretation": interpretation,
            "historical_average": 16.8,  # Promedio histórico del Shiller P/E
            "note": "Shiller P/E real requiere datos de earnings ajustados por inflación de 10 años. Usando P/E trailing como aproximación."
        }
        
    except Exception as e:
        log.error(f"Error calculando Shiller P/E: {e}")
        return {"error": str(e)}


def rebalance_portfolio(current_allocation: dict, target_allocation: dict, 
                       total_value: float, threshold: float = 0.05):
    """
    Calcula trades necesarios para rebalancear portfolio.
    
    Args:
        current_allocation: {ticker: shares}
        target_allocation: {ticker: target_weight}
        total_value: Valor total del portfolio
        threshold: Umbral de desviación para rebalancear (default 5%)
    
    Returns:
        dict con trades recomendados
    """
    try:
        # Obtener precios actuales
        tickers = list(set(list(current_allocation.keys()) + list(target_allocation.keys())))
        prices_data = yf.download(tickers, period="1d", progress=False)['Close']
        
        if isinstance(prices_data, pd.Series):
            prices = {tickers[0]: float(prices_data.iloc[-1])}
        else:
            prices = {ticker: float(prices_data[ticker].iloc[-1]) 
                     for ticker in tickers if ticker in prices_data.columns}
        
        # Calcular valor actual de cada posición
        current_values = {
            ticker: shares * prices.get(ticker, 0)
            for ticker, shares in current_allocation.items()
        }
        
        current_total = sum(current_values.values())
        
        # Calcular pesos actuales
        current_weights = {
            ticker: value / current_total
            for ticker, value in current_values.items()
        }
        
        # Calcular desviaciones
        deviations = {}
        trades = {}
        
        for ticker in tickers:
            current_weight = current_weights.get(ticker, 0)
            target_weight = target_allocation.get(ticker, 0)
            deviation = abs(current_weight - target_weight)
            
            if deviation > threshold:
                target_value = total_value * target_weight
                current_value = current_values.get(ticker, 0)
                value_diff = target_value - current_value
                
                if ticker in prices:
                    shares_diff = value_diff / prices[ticker]
                    
                    trades[ticker] = {
                        "action": "BUY" if shares_diff > 0 else "SELL",
                        "shares": abs(int(shares_diff)),
                        "value": abs(value_diff),
                        "current_weight": current_weight,
                        "target_weight": target_weight,
                        "deviation": deviation
                    }
                    
                    deviations[ticker] = deviation
        
        needs_rebalancing = len(trades) > 0
        
        return {
            "needs_rebalancing": needs_rebalancing,
            "threshold": threshold,
            "total_value": total_value,
            "trades": trades,
            "max_deviation": max(deviations.values()) if deviations else 0,
            "num_trades": len(trades)
        }
        
    except Exception as e:
        log.error(f"Error en rebalanceo de portfolio: {e}")
        return {"error": str(e)}
