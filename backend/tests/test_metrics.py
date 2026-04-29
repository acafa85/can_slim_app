"""Unit tests for MetricsCalculator."""

import math
import os

import numpy as np
import pandas as pd
import pytest

from backend.api.services.metrics import MetricsCalculator, _TRADING_DAYS


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def calc() -> MetricsCalculator:
    return MetricsCalculator(risk_free_rate=0.04)


# ---------------------------------------------------------------------------
# Constructor / risk_free_rate
# ---------------------------------------------------------------------------

class TestConstructor:
    def test_default_risk_free_rate(self) -> None:
        calc = MetricsCalculator()
        assert calc.risk_free_rate == 0.04

    def test_custom_risk_free_rate(self) -> None:
        calc = MetricsCalculator(risk_free_rate=0.05)
        assert calc.risk_free_rate == 0.05

    def test_env_var_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RISK_FREE_RATE", "0.03")
        calc = MetricsCalculator()
        assert calc.risk_free_rate == 0.03


# ---------------------------------------------------------------------------
# Sharpe Ratio
# ---------------------------------------------------------------------------

class TestSharpeRatio:
    def test_empty_series_returns_zero(self, calc: MetricsCalculator) -> None:
        assert calc.sharpe_ratio(pd.Series([], dtype=float)) == 0.0

    def test_constant_returns_zero_vol(self, calc: MetricsCalculator) -> None:
        # All identical returns → zero std → should return 0.0
        returns = pd.Series([0.01] * 50)
        assert calc.sharpe_ratio(returns) == 0.0

    def test_known_values(self, calc: MetricsCalculator) -> None:
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0.001, 0.02, 252))
        mean_ret = returns.mean() * _TRADING_DAYS
        vol = returns.std(ddof=1) * math.sqrt(_TRADING_DAYS)
        expected = (mean_ret - 0.04) / vol
        assert abs(calc.sharpe_ratio(returns) - expected) < 1e-10

    def test_single_element_returns_zero(self, calc: MetricsCalculator) -> None:
        # std of single element is NaN → should return 0.0
        assert calc.sharpe_ratio(pd.Series([0.05])) == 0.0


# ---------------------------------------------------------------------------
# Sortino Ratio
# ---------------------------------------------------------------------------

class TestSortinoRatio:
    def test_empty_series_returns_zero(self, calc: MetricsCalculator) -> None:
        assert calc.sortino_ratio(pd.Series([], dtype=float)) == 0.0

    def test_all_positive_returns_zero(self, calc: MetricsCalculator) -> None:
        # No negative returns → downside is empty → 0.0
        returns = pd.Series([0.01, 0.02, 0.03, 0.04])
        assert calc.sortino_ratio(returns) == 0.0

    def test_known_values(self, calc: MetricsCalculator) -> None:
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0.001, 0.02, 252))
        mean_ret = returns.mean() * _TRADING_DAYS
        downside = returns[returns < 0]
        downside_dev = downside.std(ddof=1) * math.sqrt(_TRADING_DAYS)
        expected = (mean_ret - 0.04) / downside_dev
        assert abs(calc.sortino_ratio(returns) - expected) < 1e-10


# ---------------------------------------------------------------------------
# Max Drawdown
# ---------------------------------------------------------------------------

class TestMaxDrawdown:
    def test_empty_series_returns_zero(self, calc: MetricsCalculator) -> None:
        assert calc.max_drawdown(pd.Series([], dtype=float)) == 0.0

    def test_monotonically_increasing(self, calc: MetricsCalculator) -> None:
        # No drawdown at all
        equity = pd.Series([100, 110, 120, 130, 140])
        assert calc.max_drawdown(equity) == 0.0

    def test_known_drawdown(self, calc: MetricsCalculator) -> None:
        # Peak at 200, trough at 150 → 25% drawdown
        equity = pd.Series([100, 150, 200, 150, 180])
        assert abs(calc.max_drawdown(equity) - 25.0) < 1e-10

    def test_full_drawdown(self, calc: MetricsCalculator) -> None:
        # Drops to near zero
        equity = pd.Series([100, 50, 1])
        expected = (100 - 1) / 100 * 100  # 99%
        assert abs(calc.max_drawdown(equity) - expected) < 1e-10


# ---------------------------------------------------------------------------
# Win Rate
# ---------------------------------------------------------------------------

class TestWinRate:
    def test_empty_list_returns_zero(self, calc: MetricsCalculator) -> None:
        assert calc.win_rate([]) == 0.0

    def test_all_winners(self, calc: MetricsCalculator) -> None:
        assert calc.win_rate([1.0, 2.0, 3.0]) == 100.0

    def test_all_losers(self, calc: MetricsCalculator) -> None:
        assert calc.win_rate([-1.0, -2.0, -3.0]) == 0.0

    def test_mixed(self, calc: MetricsCalculator) -> None:
        # 2 out of 4 positive → 50%
        assert calc.win_rate([1.0, -1.0, 2.0, -2.0]) == 50.0

    def test_zero_is_not_a_win(self, calc: MetricsCalculator) -> None:
        # 0.0 is not strictly > 0
        assert calc.win_rate([0.0, 0.0, 1.0]) == pytest.approx(100.0 / 3.0)
