"""Metrics calculator for backtesting results.

Provides quantitative metrics: Sharpe Ratio, Sortino Ratio, Max Drawdown, Win Rate.
"""

import math
import os

import numpy as np
import pandas as pd


# Annualization factor: 252 trading days per year
_TRADING_DAYS: int = 252


class MetricsCalculator:
    """Calculates quantitative performance metrics for backtesting results."""

    def __init__(self, risk_free_rate: float | None = None) -> None:
        if risk_free_rate is not None:
            self._risk_free_rate = risk_free_rate
        else:
            self._risk_free_rate = float(
                os.environ.get("RISK_FREE_RATE", "0.04")
            )

    @property
    def risk_free_rate(self) -> float:
        return self._risk_free_rate

    def sharpe_ratio(self, returns: pd.Series) -> float:
        """Compute annualised Sharpe Ratio.

        Formula: (annualised_return - risk_free_rate) / annualised_volatility
        Returns 0.0 for empty series or zero volatility.
        """
        if returns.empty or len(returns) == 0:
            return 0.0

        annualised_return: float = float(returns.mean()) * _TRADING_DAYS
        annualised_vol: float = float(returns.std(ddof=1)) * math.sqrt(_TRADING_DAYS)

        if annualised_vol == 0.0 or math.isnan(annualised_vol):
            return 0.0

        return (annualised_return - self._risk_free_rate) / annualised_vol

    def sortino_ratio(self, returns: pd.Series) -> float:
        """Compute annualised Sortino Ratio.

        Same numerator as Sharpe but denominator uses only downside deviation
        (std of negative returns) * sqrt(252).
        Returns 0.0 for empty series or zero downside deviation.
        """
        if returns.empty or len(returns) == 0:
            return 0.0

        annualised_return: float = float(returns.mean()) * _TRADING_DAYS

        downside: pd.Series = returns[returns < 0]
        if downside.empty or len(downside) == 0:
            return 0.0

        downside_dev: float = float(downside.std(ddof=1)) * math.sqrt(_TRADING_DAYS)

        if downside_dev == 0.0 or math.isnan(downside_dev):
            return 0.0

        return (annualised_return - self._risk_free_rate) / downside_dev

    def max_drawdown(self, equity_curve: pd.Series) -> float:
        """Compute maximum drawdown as a percentage (peak-to-trough).

        Returns 0.0 for empty series or series with no drawdown.
        """
        if equity_curve.empty or len(equity_curve) == 0:
            return 0.0

        cumulative_max: pd.Series = equity_curve.cummax()
        drawdowns: pd.Series = (equity_curve - cumulative_max) / cumulative_max

        # Replace any NaN/inf that might arise from a zero peak
        drawdowns = drawdowns.replace([np.inf, -np.inf], 0.0).fillna(0.0)

        min_dd: float = float(drawdowns.min())
        # Return as a positive percentage
        return abs(min_dd) * 100.0

    def win_rate(self, trades: list[float]) -> float:
        """Compute win rate as percentage of profitable trades.

        A trade is considered a win if its return is strictly > 0.
        Returns 0.0 for an empty trade list.
        """
        if not trades:
            return 0.0

        winning: int = sum(1 for t in trades if t > 0)
        return (winning / len(trades)) * 100.0
