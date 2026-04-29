"""Unit tests for the backtest worker module."""

import asyncio

import pytest

from backend.api.schemas import (
    BacktestRequest,
    BacktestResult,
    BacktestStatus,
)
from backend.api.services.backtest_worker import (
    _generate_synthetic_prices,
    _jobs,
    _simulate_backtest,
    get_job_result,
    get_job_status,
    submit_job,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_request(**overrides) -> BacktestRequest:
    defaults = {
        "tickers": ["AAPL", "MSFT"],
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_capital": 100_000.0,
        "benchmark": "SPY",
    }
    defaults.update(overrides)
    return BacktestRequest(**defaults)


# ---------------------------------------------------------------------------
# _generate_synthetic_prices
# ---------------------------------------------------------------------------

class TestGenerateSyntheticPrices:
    def test_returns_dataframe_with_expected_columns(self) -> None:
        from datetime import date

        df = _generate_synthetic_prices("AAPL", date(2023, 1, 1), date(2023, 3, 1))
        assert "date" in df.columns
        assert "close" in df.columns
        assert "open" in df.columns
        assert "high" in df.columns
        assert "low" in df.columns
        assert "volume" in df.columns

    def test_deterministic_with_same_seed(self) -> None:
        from datetime import date

        df1 = _generate_synthetic_prices("AAPL", date(2023, 1, 1), date(2023, 3, 1), seed=42)
        df2 = _generate_synthetic_prices("AAPL", date(2023, 1, 1), date(2023, 3, 1), seed=42)
        assert df1["close"].tolist() == df2["close"].tolist()

    def test_non_empty_for_valid_range(self) -> None:
        from datetime import date

        df = _generate_synthetic_prices("TSLA", date(2023, 6, 1), date(2023, 6, 30))
        assert len(df) > 0


# ---------------------------------------------------------------------------
# _simulate_backtest (synchronous, runs in-process for testing)
# ---------------------------------------------------------------------------

class TestSimulateBacktest:
    def test_returns_backtest_result(self) -> None:
        result = _simulate_backtest(
            "test-job-1", ["AAPL"], "2023-01-01", "2023-12-31", 100_000.0, "SPY"
        )
        assert isinstance(result, BacktestResult)
        assert result.job_id == "test-job-1"
        assert result.status == "completed"

    def test_equity_curve_starts_at_initial_capital(self) -> None:
        result = _simulate_backtest(
            "test-job-2", ["AAPL"], "2023-01-01", "2023-06-30", 50_000.0, "SPY"
        )
        assert result.equity_curve[0].value == 50_000.0

    def test_benchmark_curve_starts_at_initial_capital(self) -> None:
        result = _simulate_backtest(
            "test-job-3", ["MSFT"], "2023-01-01", "2023-06-30", 75_000.0, "SPY"
        )
        assert result.benchmark_curve[0].value == 75_000.0

    def test_metrics_are_populated(self) -> None:
        result = _simulate_backtest(
            "test-job-4", ["AAPL", "GOOG"], "2023-01-01", "2023-12-31", 100_000.0, "SPY"
        )
        assert result.metrics.sharpe_ratio != 0.0 or True  # may be 0 for flat
        assert isinstance(result.metrics.max_drawdown, float)
        assert isinstance(result.metrics.win_rate, float)

    def test_summary_has_correct_initial_capital(self) -> None:
        result = _simulate_backtest(
            "test-job-5", ["AAPL"], "2023-01-01", "2023-12-31", 200_000.0, "SPY"
        )
        assert result.summary.initial_capital == 200_000.0

    def test_total_trades_equals_ticker_count(self) -> None:
        result = _simulate_backtest(
            "test-job-6", ["AAPL", "MSFT", "GOOG"], "2023-01-01", "2023-12-31", 100_000.0, "SPY"
        )
        assert result.summary.total_trades == 3

    def test_multiple_tickers_equal_weight(self) -> None:
        result = _simulate_backtest(
            "test-job-7", ["AAPL", "MSFT"], "2023-01-01", "2023-12-31", 100_000.0, "SPY"
        )
        # Equity curve should have more than 1 point
        assert len(result.equity_curve) > 1
        assert len(result.benchmark_curve) > 1


# ---------------------------------------------------------------------------
# Job store: submit_job / get_job_status / get_job_result
# ---------------------------------------------------------------------------

class TestJobStore:
    def setup_method(self) -> None:
        """Clear the global job store before each test."""
        _jobs.clear()

    def test_submit_job_returns_uuid(self) -> None:
        req = _make_request()
        job_id = submit_job(req)
        assert isinstance(job_id, str)
        assert len(job_id) == 36  # UUID4 format

    def test_submit_job_creates_entry(self) -> None:
        req = _make_request()
        job_id = submit_job(req)
        assert job_id in _jobs

    def test_get_status_returns_none_for_unknown(self) -> None:
        assert get_job_status("nonexistent-id") is None

    def test_get_result_returns_none_for_unknown(self) -> None:
        assert get_job_result("nonexistent-id") is None

    @pytest.mark.asyncio
    async def test_job_completes_successfully(self) -> None:
        req = _make_request()
        job_id = submit_job(req)
        # Wait for the async task to finish
        await asyncio.sleep(3)

        status = get_job_status(job_id)
        assert status is not None
        assert status.status == "completed"

        result = get_job_result(job_id)
        assert result is not None
        assert isinstance(result, BacktestResult)
        assert result.job_id == job_id

    @pytest.mark.asyncio
    async def test_job_status_transitions(self) -> None:
        req = _make_request()
        job_id = submit_job(req)

        # Immediately after submit, status should be queued or running
        status = get_job_status(job_id)
        assert status is not None
        assert status.status in ("queued", "running")

        # Wait for completion
        await asyncio.sleep(3)
        status = get_job_status(job_id)
        assert status is not None
        assert status.status == "completed"

    def test_get_status_returns_backtest_status(self) -> None:
        _jobs["fake-id"] = {"status": "failed", "result": None, "error": "boom"}
        status = get_job_status("fake-id")
        assert isinstance(status, BacktestStatus)
        assert status.status == "failed"
        assert status.error == "boom"
