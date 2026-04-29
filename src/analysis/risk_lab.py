"""Quantitative Risk Lab — Bridgewater / Citadel style risk metrics.

Computes: Sharpe, Sortino, VaR, CVaR, Max Drawdown, Calmar, Beta, Alpha.
All from price history — no paid data needed.

All yfinance calls go through src.cache.yf_cache so SPY and ^TNX are fetched
only ONCE per session regardless of how many tickers are analyzed.
"""

import numpy as np
import logging
from src.cache import tiingo_adapter as yf_cache

logger = logging.getLogger(__name__)


def compute_risk_metrics(symbol: str, period: str = "2y") -> dict:
    """Compute comprehensive risk metrics for a ticker.

    Uses shared yf_cache for price history, SPY benchmark, and risk-free rate.
    SPY and ^TNX are fetched only once per session across all tickers.
    """
    r = {"symbol": symbol, "error": None}

    try:
        hist = yf_cache.get_price_history(symbol, period)

        if hist is None or len(hist) < 60:
            r["error"] = "Historial de precios insuficiente (mínimo 60 días)"
            return r

        info = yf_cache.get_ticker_info(symbol)
        r["name"] = info.get("shortName", symbol)
        r["sector"] = info.get("sector", "N/A")
        r["current_price"] = info.get("currentPrice") or info.get("regularMarketPrice", 0)

        close = hist["Close"]
        returns = close.pct_change().dropna()

        if len(returns) < 30:
            r["error"] = "Datos insuficientes para calcular métricas de riesgo"
            return r

        # ── Risk-Free Rate — shared cache, fetched once ──
        rf_annual = yf_cache.get_tnx_rate()
        rf_daily = rf_annual / 252
        r["risk_free"] = rf_annual

        # ── Basic Return Stats ──
        ann_return = returns.mean() * 252
        ann_vol = returns.std() * np.sqrt(252)
        r["annualized_return"] = ann_return
        r["annualized_volatility"] = ann_vol
        r["total_return"] = close.iloc[-1] / close.iloc[0] - 1
        r["trading_days"] = len(returns)

        # ── Sharpe Ratio ──
        sharpe = (ann_return - rf_annual) / ann_vol if ann_vol > 0 else 0
        r["sharpe"] = sharpe

        # ── Sortino Ratio ──
        downside = returns[returns < 0]
        downside_std = downside.std() * np.sqrt(252) if len(downside) > 0 else ann_vol
        sortino = (ann_return - rf_annual) / downside_std if downside_std > 0 else 0
        r["sortino"] = sortino

        # ── Value at Risk ──
        var_95 = np.percentile(returns, 5)
        var_99 = np.percentile(returns, 1)
        r["var_95"] = var_95
        r["var_99"] = var_99

        # ── Conditional VaR (Expected Shortfall) ──
        tail_95 = returns[returns <= var_95]
        cvar_95 = tail_95.mean() if len(tail_95) > 0 else var_95
        r["cvar_95"] = cvar_95

        # ── Max Drawdown ──
        cumulative = (1 + returns).cumprod()
        rolling_max = cumulative.cummax()
        drawdown_series = cumulative / rolling_max - 1
        max_dd = drawdown_series.min()
        r["max_drawdown"] = max_dd

        dd_end_idx = drawdown_series.idxmin()
        dd_peak_idx = cumulative[:dd_end_idx].idxmax() if dd_end_idx is not None else None
        r["dd_peak_date"] = str(dd_peak_idx.date()) if dd_peak_idx is not None else "N/A"
        r["dd_trough_date"] = str(dd_end_idx.date()) if dd_end_idx is not None else "N/A"

        r["drawdown_series"] = drawdown_series.reset_index()
        r["drawdown_series"].columns = ["Date", "Drawdown"]

        # ── Calmar Ratio ──
        calmar = ann_return / abs(max_dd) if max_dd != 0 else 0
        r["calmar"] = calmar

        # ── Beta & Alpha vs SPY — shared cache, ONE fetch for all tickers ──
        beta_spy = 1.0
        alpha_spy = 0
        try:
            spy_hist = yf_cache.get_spy_history(period)

            if spy_hist is not None and not spy_hist.empty and "Close" in spy_hist.columns:
                spy_ret = spy_hist["Close"].pct_change().dropna()

                common = returns.index.intersection(spy_ret.index)
                if len(common) > 30:
                    s_ret = returns.loc[common].values
                    m_ret = spy_ret.loc[common].values
                    cov_matrix = np.cov(s_ret, m_ret)
                    if cov_matrix[1, 1] != 0:
                        beta_spy = cov_matrix[0, 1] / cov_matrix[1, 1]
                    alpha_spy = ann_return - (
                        rf_annual + beta_spy * (m_ret.mean() * 252 - rf_annual)
                    )
                    corr = np.corrcoef(s_ret, m_ret)[0, 1]
                    r["correlation_spy"] = corr
                else:
                    beta_spy = info.get("beta", 1.0) or 1.0
            else:
                beta_spy = info.get("beta", 1.0) or 1.0
        except Exception as e:
            logger.warning("Beta calculation failed for %s: %s. Using fallback.", symbol, e)
            beta_spy = info.get("beta", 1.0) or 1.0

        r["beta"] = beta_spy
        r["alpha"] = alpha_spy

        # ── Distribution Stats ──
        r["skewness"] = float(returns.skew())
        r["kurtosis"] = float(returns.kurtosis())

        # ── Win Rate ──
        r["win_rate"] = (returns > 0).mean()
        r["best_day"] = returns.max()
        r["worst_day"] = returns.min()

        # ── Risk Assessment ──
        if ann_vol < 0.15 and abs(max_dd) < 0.15:
            r["risk_profile"] = "CONSERVADOR"
        elif ann_vol < 0.30 and abs(max_dd) < 0.30:
            r["risk_profile"] = "MODERADO"
        elif ann_vol < 0.50 and abs(max_dd) < 0.50:
            r["risk_profile"] = "AGRESIVO"
        else:
            r["risk_profile"] = "MUY AGRESIVO"

        r["thresholds"] = {
            "sharpe": "Excelente" if sharpe > 1.5 else "Bueno" if sharpe > 1.0 else "Aceptable" if sharpe > 0.5 else "Pobre",
            "sortino": "Excelente" if sortino > 2.0 else "Bueno" if sortino > 1.5 else "Aceptable" if sortino > 0.7 else "Pobre",
            "max_dd": "Bajo" if abs(max_dd) < 0.10 else "Moderado" if abs(max_dd) < 0.25 else "Alto" if abs(max_dd) < 0.40 else "Extremo",
            "var": "Bajo" if abs(var_95) < 0.02 else "Moderado" if abs(var_95) < 0.04 else "Alto",
        }

    except Exception as e:
        logger.error("Risk metrics failed for %s: %s", symbol, e)
        r["error"] = str(e)

    return r
