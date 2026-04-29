"""
Prediccion de precios usando Simulacion de Monte Carlo (GBM - Geometric Brownian Motion).

Reemplaza la regresion polinomial anterior que sufria de overfitting y proyecciones
catastroficas cuando una accion caia recientemente.

Monte Carlo genera un 'cono de probabilidad' realista:
  - 1,000 simulaciones de caminos de precios (Random Walk con Drift)
  - Percentil 90 = Escenario Optimista (upper bound)
  - Percentil 50 = Escenario Base / Mediana
  - Percentil 10 = Escenario Pesimista (lower bound)

Los precios nunca se proyectan a cero porque GBM usa retornos logaritmicos
(el precio es siempre exp(x) > 0).
"""

import numpy as np
import pandas as pd
from datetime import timedelta


class PricePredictor:
    """Predice precios usando Simulacion de Monte Carlo (GBM)."""

    def __init__(self, n_simulations: int = 1000, degree: int = 3):
        # degree se acepta por compatibilidad pero ya no se usa
        self.n_simulations = n_simulations

    # ──────────────────────────────────────────────────────────────
    #  CORE: Monte Carlo GBM
    # ──────────────────────────────────────────────────────────────

    def _run_monte_carlo(self, prices: np.ndarray, forecast_days: int) -> dict:
        """
        Ejecuta simulacion Monte Carlo con Geometric Brownian Motion.

        S(t+1) = S(t) * exp((mu - 0.5*sigma^2)*dt + sigma*sqrt(dt)*Z)
        donde Z ~ N(0,1)

        Returns:
            dict con p10, p50, p90 arrays y all_final_prices para stats
        """
        # Retornos logaritmicos diarios
        log_returns = np.diff(np.log(prices))

        # Parametros del modelo
        mu = np.mean(log_returns)       # drift diario promedio
        sigma = np.std(log_returns)     # volatilidad diaria
        sigma = max(sigma, 0.001)       # floor para evitar div/0

        last_price = prices[-1]
        dt = 1  # 1 dia

        # Drift ajustado (formula de Ito)
        drift = (mu - 0.5 * sigma ** 2) * dt

        # Generar todas las simulaciones de una vez (vectorizado)
        # Shape: (n_simulations, forecast_days)
        rng = np.random.default_rng(seed=42)
        Z = rng.standard_normal((self.n_simulations, forecast_days))
        daily_returns = np.exp(drift + sigma * np.sqrt(dt) * Z)

        # Construir caminos de precio
        # price_paths[i, t] = precio de la simulacion i en el dia t
        price_paths = np.zeros((self.n_simulations, forecast_days))
        price_paths[:, 0] = last_price * daily_returns[:, 0]
        for t in range(1, forecast_days):
            price_paths[:, t] = price_paths[:, t - 1] * daily_returns[:, t]

        # Calcular percentiles en cada dia
        p10 = np.percentile(price_paths, 10, axis=0)
        p50 = np.percentile(price_paths, 50, axis=0)
        p90 = np.percentile(price_paths, 90, axis=0)

        # Precios finales para estadisticas
        final_prices = price_paths[:, -1]

        return {
            "p10": p10,
            "p50": p50,
            "p90": p90,
            "final_prices": final_prices,
            "mu": mu,
            "sigma": sigma,
            "last_price": last_price,
        }

    # ──────────────────────────────────────────────────────────────
    #  predict() — Prediccion a 30 dias (interfaz compatible)
    # ──────────────────────────────────────────────────────────────

    def predict(self, price_history: list[dict], forecast_days: int = 30) -> dict:
        """Genera prediccion Monte Carlo.

        Args:
            price_history: lista de dicts con 'date' y 'close'.
            forecast_days: dias a predecir hacia adelante.

        Returns:
            dict con dates, predicted_prices (P50), upper_band (P90),
            lower_band (P10), trend, predicted_pct_change, confidence, signals.
        """
        df = pd.DataFrame(price_history)
        if "date" not in df.columns or "close" not in df.columns or len(df) < 20:
            return self._empty_prediction()

        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)
        prices = df["close"].values.astype(float)

        # Necesitamos al menos 20 precios para estadisticas confiables
        if len(prices) < 20:
            return self._empty_prediction()

        # Ejecutar Monte Carlo
        mc = self._run_monte_carlo(prices, forecast_days)

        # Fechas futuras
        last_date = df["date"].iloc[-1]
        future_dates = [last_date + timedelta(days=d + 1) for d in range(forecast_days)]

        last_price = mc["last_price"]
        p50 = mc["p50"]
        p90 = mc["p90"]
        p10 = mc["p10"]

        # Tendencia basada en la mediana
        pct_change = ((p50[-1] - last_price) / last_price) * 100
        if pct_change > 3:
            trend = "Alcista"
        elif pct_change < -3:
            trend = "Bajista"
        else:
            trend = "Lateral"

        # Confianza basada en el ancho del cono
        # Si el rango P10-P90 al final es < 30% del precio = alta confianza
        cone_width = (p90[-1] - p10[-1]) / last_price * 100
        if cone_width < 20:
            confidence = "Alta"
        elif cone_width < 40:
            confidence = "Media"
        else:
            confidence = "Baja"

        # Senales de trading
        sma_20 = pd.Series(prices).rolling(20, min_periods=1).mean().values
        sma_50 = pd.Series(prices).rolling(50, min_periods=1).mean().values
        signals = self._generate_signals(prices, p50, sma_20, sma_50, mc)

        return {
            "dates": [d.strftime("%Y-%m-%d") for d in future_dates],
            "predicted_prices": p50.tolist(),
            "upper_band": p90.tolist(),
            "lower_band": p10.tolist(),
            "trend": trend,
            "predicted_pct_change": round(float(pct_change), 2),
            "confidence": confidence,
            "signals": signals,
        }

    # ──────────────────────────────────────────────────────────────
    #  predict_extended() — Prediccion a 1 ano (interfaz compatible)
    # ──────────────────────────────────────────────────────────────

    def predict_extended(self, price_history: list[dict], forecast_days: int = 365) -> dict:
        """Prediccion extendida Monte Carlo con 3 escenarios.

        Returns:
            dict con dates, avg_prices (P50), min_prices (P10), max_prices (P90),
            trend, predicted_pct_change, confidence, scenarios, signals.
        """
        df = pd.DataFrame(price_history)
        if "date" not in df.columns or "close" not in df.columns or len(df) < 20:
            return self._empty_extended_prediction()

        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)
        prices = df["close"].values.astype(float)

        if len(prices) < 20:
            return self._empty_extended_prediction()

        # Ejecutar Monte Carlo
        mc = self._run_monte_carlo(prices, forecast_days)

        last_date = df["date"].iloc[-1]
        future_dates = [last_date + timedelta(days=d + 1) for d in range(forecast_days)]

        last_price = mc["last_price"]
        p50 = mc["p50"]
        p90 = mc["p90"]
        p10 = mc["p10"]

        # Tendencia
        pct_change = ((p50[-1] - last_price) / last_price) * 100
        if pct_change > 3:
            trend = "Alcista"
        elif pct_change < -3:
            trend = "Bajista"
        else:
            trend = "Lateral"

        # Confianza
        cone_width = (p90[-1] - p10[-1]) / last_price * 100
        if cone_width < 30:
            confidence = "Alta"
        elif cone_width < 60:
            confidence = "Media"
        else:
            confidence = "Baja"

        # Escenarios finales
        scenarios = {
            "pessimistic": {
                "pct_change": round(float((p10[-1] - last_price) / last_price * 100), 2),
                "final_price": round(float(p10[-1]), 2),
            },
            "expected": {
                "pct_change": round(float(pct_change), 2),
                "final_price": round(float(p50[-1]), 2),
            },
            "optimistic": {
                "pct_change": round(float((p90[-1] - last_price) / last_price * 100), 2),
                "final_price": round(float(p90[-1]), 2),
            },
        }

        # Senales
        sma_20 = pd.Series(prices).rolling(20, min_periods=1).mean().values
        sma_50 = pd.Series(prices).rolling(50, min_periods=1).mean().values
        signals = self._generate_signals(prices, p50, sma_20, sma_50, mc)

        return {
            "dates": [d.strftime("%Y-%m-%d") for d in future_dates],
            "avg_prices": p50.tolist(),
            "min_prices": p10.tolist(),
            "max_prices": p90.tolist(),
            "trend": trend,
            "predicted_pct_change": round(float(pct_change), 2),
            "confidence": confidence,
            "scenarios": scenarios,
            "signals": signals,
        }

    # ──────────────────────────────────────────────────────────────
    #  Senales de trading
    # ──────────────────────────────────────────────────────────────

    def _generate_signals(self, hist_prices, median_prices, sma_20, sma_50, mc) -> list[str]:
        """Genera senales basadas en datos historicos y resultados Monte Carlo."""
        signals = []
        last_price = hist_prices[-1]

        # SMA crossover
        if sma_20[-1] > sma_50[-1]:
            signals.append("SMA 20 por encima de SMA 50 (senal alcista)")
        else:
            signals.append("SMA 20 por debajo de SMA 50 (senal bajista)")

        # Precio vs SMA
        if last_price > sma_20[-1]:
            signals.append("Precio por encima de SMA 20 (momentum positivo)")
        else:
            signals.append("Precio por debajo de SMA 20 (momentum negativo)")

        # Monte Carlo probability analysis
        final_prices = mc["final_prices"]
        prob_up = np.mean(final_prices > last_price) * 100
        prob_up_10 = np.mean(final_prices > last_price * 1.10) * 100
        prob_down_10 = np.mean(final_prices < last_price * 0.90) * 100

        signals.append(f"Monte Carlo: {prob_up:.0f}% probabilidad de subir vs precio actual")

        if prob_up_10 > 30:
            signals.append(f"Monte Carlo: {prob_up_10:.0f}% probabilidad de subir >10% (senal alcista)")
        if prob_down_10 > 30:
            signals.append(f"Monte Carlo: {prob_down_10:.0f}% probabilidad de caer >10% (senal bajista)")

        # Volatilidad
        annual_vol = mc["sigma"] * np.sqrt(252) * 100
        if annual_vol > 50:
            signals.append(f"Volatilidad anualizada alta: {annual_vol:.0f}% (mayor incertidumbre)")
        elif annual_vol < 20:
            signals.append(f"Volatilidad anualizada baja: {annual_vol:.0f}% (mayor previsibilidad)")

        return signals

    # ──────────────────────────────────────────────────────────────
    #  Empty results (interfaz compatible)
    # ──────────────────────────────────────────────────────────────

    def _empty_prediction(self) -> dict:
        return {
            "dates": [],
            "predicted_prices": [],
            "upper_band": [],
            "lower_band": [],
            "trend": "N/A",
            "predicted_pct_change": 0,
            "confidence": "N/A",
            "signals": ["Datos insuficientes para generar prediccion"],
        }

    def _empty_extended_prediction(self) -> dict:
        return {
            "dates": [],
            "avg_prices": [],
            "min_prices": [],
            "max_prices": [],
            "trend": "N/A",
            "predicted_pct_change": 0,
            "confidence": "N/A",
            "scenarios": {
                "pessimistic": {"pct_change": 0, "final_price": 0},
                "expected": {"pct_change": 0, "final_price": 0},
                "optimistic": {"pct_change": 0, "final_price": 0},
            },
            "signals": ["Datos insuficientes para prediccion extendida"],
        }
