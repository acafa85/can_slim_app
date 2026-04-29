"""
Alpha Momentum Scanner — Motor Cuantitativo Multi-Factor (VERSIÓN TIINGO PRO)
=========================================================

Factores analizados:
  1. Price Momentum   — retornos 1M/3M/6M/12M
  2. Quality Score    — ROE, márgenes (Vía Tiingo Fundamentals)
  3. Volatility Regime — Bollinger Band Width + ATR
  4. Mean-Reversion Z-Score — desviación vs SMA20/SMA50
  5. Technical Convergence  — RSI + MACD

Alpha Score final: 0-100 ponderado.
"""

import logging
import time
import os
import numpy as np
import pandas as pd
from typing import List, Optional, Dict, Any
from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)

# --- HELPERS ---

def _safe(val, default=0):
    return val if val is not None and not (isinstance(val, float) and np.isnan(val)) else default

def _pct_change(series: pd.Series, periods: int) -> float:
    if series is None or len(series) < periods + 1:
        return 0.0
    try:
        old = series.iloc[-(periods + 1)]
        new = series.iloc[-1]
        if old and old != 0:
            return (new - old) / abs(old) * 100
    except Exception:
        pass
    return 0.0

# --- CORE COMPUTATION ---

def compute_alpha_momentum(ticker: str, tiingo: Optional[TiingoClient] = None) -> dict:
    """Calcula los 5 factores cuantitativos usando Tiingo."""
    if not tiingo:
        tiingo = TiingoClient(os.getenv("TIINGO_API", ""))

    try:
        # 1. Obtener Historial (15 meses para 12M lookback)
        prices_raw = tiingo.get_eod_prices(ticker)
        if not prices_raw or len(prices_raw) < 30:
            return {"error": f"Datos insuficientes para {ticker}"}
        
        df = pd.DataFrame(prices_raw)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        
        close = df["close"]
        high  = df["high"]
        low   = df["low"]
        volume = df["volume"]

        # 2. FACTOR 1: Price Momentum
        trading_days = {1: 21, 3: 63, 6: 126, 12: 252}
        momentum_metrics = {}
        for months, days in trading_days.items():
            momentum_metrics[f"ret_{months}m"] = _pct_change(close, days)

        m_score = 0
        for key, pts in [("ret_1m", 5), ("ret_3m", 10), ("ret_6m", 12), ("ret_12m", 13)]:
            val = momentum_metrics[key]
            if val > 20: m_score += pts
            elif val > 10: m_score += pts * 0.7
            elif val > 5:  m_score += pts * 0.4
            elif val > 0:  m_score += pts * 0.2
            elif val < -20: m_score -= pts * 0.5

        # 3. FACTOR 2: Quality Score (Tiingo Fundamentals Daily)
        daily = tiingo.get_fundamentals_daily_latest(ticker)
        meta = tiingo.get_metadata(ticker)

        roe          = _safe(daily.get("roe"), 0)
        gross_margin = _safe(daily.get("grossMargin"), 0)
        net_margin   = _safe(daily.get("netMargin"), 0)
        avg_vol      = volume.rolling(20).mean().iloc[-1]
        cur_vol      = volume.iloc[-1]
        rel_vol      = cur_vol / max(avg_vol, 1)

        q_score = 0
        if roe > 0.20:  q_score += 7
        elif roe > 0.12: q_score += 4
        if gross_margin > 0.50:  q_score += 5
        elif gross_margin > 0.30: q_score += 3
        if net_margin > 0.15: q_score += 5
        elif net_margin > 0.05: q_score += 3
        if rel_vol > 1.5: q_score += 3

        quality = {
            "roe": round(roe * 100, 2),
            "gross_margin": round(gross_margin * 100, 2),
            "net_margin": round(net_margin * 100, 2),
            "relative_volume": round(rel_vol, 2),
            "score": q_score,
        }

        # 4. FACTOR 3: Volatility Regime
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        bb_width = ((4 * std20) / sma20 * 100).dropna()
        bb_width_now = float(bb_width.iloc[-1]) if not bb_width.empty else 0
        bb_width_1m  = float(bb_width.iloc[-21]) if len(bb_width) >= 21 else bb_width_now

        tr = pd.concat([high - low, (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1).max(axis=1)
        atr14 = float(tr.rolling(14).mean().iloc[-1]) if len(tr) >= 14 else 0
        atr_pct = (atr14 / close.iloc[-1] * 100) if close.iloc[-1] else 0

        if bb_width_now < 8 and bb_width_now < bb_width_1m:
            regime = "SQUEEZE"; emoji = "🔵"
        elif bb_width_now > 20:
            regime = "EXPANSION"; emoji = "🔴"
        elif bb_width_now > bb_width_1m * 1.3:
            regime = "BREAKOUT"; emoji = "🟢"
        else:
            regime = "NORMAL"; emoji = "🟡"

        v_score = {"SQUEEZE": 18, "BREAKOUT": 15, "NORMAL": 10, "EXPANSION": 5}.get(regime, 10)

        vol_regime = {
            "regime": regime,
            "regime_emoji": emoji,
            "bb_width_now": round(bb_width_now, 2),
            "atr_pct": round(atr_pct, 2),
            "score": v_score,
        }

        # 5. FACTOR 4: Mean-Reversion
        sma50 = close.rolling(50).mean()
        z20_now = (close.iloc[-1] - sma20.iloc[-1]) / std20.iloc[-1] if std20.iloc[-1] else 0
        
        z_score_pts = 0
        if -0.5 <= z20_now <= 1.0: z_score_pts = 10
        elif abs(z20_now) > 2.5: z_score_pts = 0
        else: z_score_pts = 5

        # 6. FACTOR 5: Technical Convergence
        # RSI Simple
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, 1)
        rsi_now = 100 - (100 / (1 + rs)).iloc[-1]

        t_score = 0
        if 40 <= rsi_now <= 60: t_score = 10
        elif rsi_now > 70 or rsi_now < 30: t_score = 2
        else: t_score = 6

        # Alpha Score Final
        alpha_score = max(0, min(100, m_score + q_score + v_score + z_score_pts + t_score))
        
        grade = "D"
        if alpha_score >= 80: grade = "A+"
        elif alpha_score >= 70: grade = "A"
        elif alpha_score >= 60: grade = "B"
        elif alpha_score >= 50: grade = "C"

        return {
            "symbol": ticker,
            "company_name": meta.get("name", ticker),
            "price": round(float(close.iloc[-1]), 2),
            "alpha_score": alpha_score,
            "grade": grade,
            "momentum": momentum_metrics,
            "quality": quality,
            "vol_regime": vol_regime,
            "regime_emoji": emoji,
            "ok": True
        }

    except Exception as e:
        logger.error(f"Error en Alpha Momentum para {ticker}: {e}")
        return {"error": str(e)}
