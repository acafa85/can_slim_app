"""Backtest worker — runs simulated backtests asynchronously without blocking FastAPI.

Provides an in-memory job store and a buy-and-hold simulation engine that
calculates equity curves, benchmark curves, and quantitative metrics.

Validates: Requirements 6.1, 6.3, 6.4, 6.5, 7.1, 7.2, 14.3
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd

from backend.api.schemas import (
    BacktestMetrics,
    BacktestRequest,
    BacktestResult,
    BacktestStatus,
    BacktestSummary,
    EquityCurvePoint,
)
from backend.api.services.metrics import MetricsCalculator

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory job store
# ---------------------------------------------------------------------------
# Structure: {job_id: {"status": "queued"|"running"|"completed"|"failed",
#                       "result": BacktestResult | None,
#                       "error": str | None}}
_jobs: dict[str, dict[str, Any]] = {}

# Timeout for a single backtest run (seconds)
_BACKTEST_TIMEOUT: int = 300

# Process pool shared across all backtest submissions
_executor: ProcessPoolExecutor = ProcessPoolExecutor(max_workers=2)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def submit_job(request: BacktestRequest) -> str:
    """Create a new backtest job and schedule it for async execution.

    Returns the ``job_id`` (UUID4 string).
    """
    job_id: str = str(uuid.uuid4())
    _jobs[job_id] = {"status": "queued", "result": None, "error": None}

    # Fire-and-forget: schedule the simulation on the running event loop
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
    loop.create_task(_run_job(job_id, request))

    return job_id


def get_job_status(job_id: str) -> BacktestStatus | None:
    """Return the current status of *job_id*, or ``None`` if not found."""
    entry = _jobs.get(job_id)
    if entry is None:
        return None
    return BacktestStatus(
        job_id=job_id,
        status=entry["status"],
        error=entry.get("error"),
    )


def get_job_result(job_id: str) -> BacktestResult | None:
    """Return the completed result for *job_id*, or ``None`` if not found."""
    entry = _jobs.get(job_id)
    if entry is None:
        return None
    return entry.get("result")


# ---------------------------------------------------------------------------
# Async orchestration
# ---------------------------------------------------------------------------

async def _run_job(job_id: str, request: BacktestRequest) -> None:
    """Transition job through queued → running → completed/failed."""
    _jobs[job_id]["status"] = "running"

    try:
        result: BacktestResult = await asyncio.wait_for(
            asyncio.get_event_loop().run_in_executor(
                _executor,
                _simulate_backtest,
                job_id,
                request.tickers,
                request.start_date,
                request.end_date,
                request.initial_capital,
                request.benchmark,
            ),
            timeout=_BACKTEST_TIMEOUT,
        )
        _jobs[job_id]["status"] = "completed"
        _jobs[job_id]["result"] = result
    except asyncio.TimeoutError:
        logger.error("Backtest job %s timed out after %ds", job_id, _BACKTEST_TIMEOUT)
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = f"Simulation timed out after {_BACKTEST_TIMEOUT}s"
    except Exception as exc:
        logger.error("Backtest job %s failed: %s", job_id, exc)
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = str(exc)


# ---------------------------------------------------------------------------
# Simulation logic (runs in a separate process via ProcessPoolExecutor)
# ---------------------------------------------------------------------------

def _generate_synthetic_prices(
    ticker: str,
    start: date,
    end: date,
    seed: int | None = None,
) -> pd.DataFrame:
    """Generate synthetic daily OHLCV data for *ticker* between *start* and *end*.

    Used as a fallback when DataCore / Tiingo are unavailable (MVP mode).
    Produces a random-walk price series starting at 100.
    """
    rng = np.random.default_rng(seed or hash(ticker) & 0xFFFFFFFF)
    dates = pd.bdate_range(start=start, end=end, freq="B")  # business days
    if len(dates) == 0:
        dates = pd.date_range(start=start, periods=1)

    n = len(dates)
    # Random walk: daily returns ~ N(0.0004, 0.015)  ≈ 10% annual return, 24% vol
    daily_returns = rng.normal(0.0004, 0.015, n)
    prices = 100.0 * np.cumprod(1 + daily_returns)

    df = pd.DataFrame({
        "date": dates,
        "close": prices,
    })
    # Derive OHLV from close with small noise
    noise = rng.uniform(0.995, 1.005, n)
    df["open"] = prices * noise
    df["high"] = prices * rng.uniform(1.0, 1.02, n)
    df["low"] = prices * rng.uniform(0.98, 1.0, n)
    df["volume"] = rng.integers(100_000, 5_000_000, n)
    return df


def _simulate_backtest(
    job_id: str,
    tickers: list[str],
    start_date: str,
    end_date: str,
    initial_capital: float,
    benchmark: str,
) -> BacktestResult:
    """Run a buy-and-hold simulation and return a :class:`BacktestResult`.

    This is the function executed inside the process pool.  It:
    1. Generates / fetches price data for the tickers and benchmark.
    2. Builds an equal-weight portfolio equity curve.
    3. Builds a benchmark equity curve.
    4. Calculates metrics via :class:`MetricsCalculator`.
    """
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    # ------------------------------------------------------------------
    # 1. Fetch / generate price data
    # ------------------------------------------------------------------
    ticker_frames: dict[str, pd.DataFrame] = {}
    for ticker in tickers:
        ticker_frames[ticker] = _generate_synthetic_prices(ticker, start, end)

    benchmark_df: pd.DataFrame = _generate_synthetic_prices(benchmark, start, end)

    # ------------------------------------------------------------------
    # 2. Build portfolio equity curve (equal-weight buy-and-hold)
    # ------------------------------------------------------------------
    weight: float = 1.0 / len(tickers)
    portfolio_returns_list: list[pd.Series] = []

    for ticker, df in ticker_frames.items():
        if len(df) < 2:
            continue
        daily_ret: pd.Series = df["close"].pct_change().dropna()
        portfolio_returns_list.append(daily_ret * weight)

    if portfolio_returns_list:
        # Align all return series on the same index
        combined = pd.concat(portfolio_returns_list, axis=1).fillna(0.0)
        portfolio_returns: pd.Series = combined.sum(axis=1)
    else:
        portfolio_returns = pd.Series(dtype=float)

    # Build equity curve from returns
    equity_values: list[float] = [initial_capital]
    for ret in portfolio_returns:
        equity_values.append(equity_values[-1] * (1 + ret))

    # Dates for the equity curve (first date = start, then one per return)
    first_df = next(iter(ticker_frames.values()))
    equity_dates: list[str] = [
        d.strftime("%Y-%m-%d") for d in first_df["date"].dt.date
    ][: len(equity_values)]
    # Pad if needed
    while len(equity_dates) < len(equity_values):
        equity_dates.append(equity_dates[-1] if equity_dates else start_date)

    equity_curve: list[EquityCurvePoint] = [
        EquityCurvePoint(date=d, value=round(v, 2))
        for d, v in zip(equity_dates, equity_values)
    ]

    # ------------------------------------------------------------------
    # 3. Build benchmark equity curve
    # ------------------------------------------------------------------
    if len(benchmark_df) >= 2:
        bench_returns: pd.Series = benchmark_df["close"].pct_change().dropna()
        bench_values: list[float] = [initial_capital]
        for ret in bench_returns:
            bench_values.append(bench_values[-1] * (1 + ret))
    else:
        bench_values = [initial_capital]

    bench_dates: list[str] = [
        d.strftime("%Y-%m-%d") for d in benchmark_df["date"].dt.date
    ][: len(bench_values)]
    while len(bench_dates) < len(bench_values):
        bench_dates.append(bench_dates[-1] if bench_dates else start_date)

    benchmark_curve: list[EquityCurvePoint] = [
        EquityCurvePoint(date=d, value=round(v, 2))
        for d, v in zip(bench_dates, bench_values)
    ]

    # ------------------------------------------------------------------
    # 4. Calculate metrics
    # ------------------------------------------------------------------
    calc = MetricsCalculator()

    equity_series = pd.Series(equity_values)
    sharpe: float = calc.sharpe_ratio(portfolio_returns) if len(portfolio_returns) > 0 else 0.0
    sortino: float = calc.sortino_ratio(portfolio_returns) if len(portfolio_returns) > 0 else 0.0
    mdd: float = calc.max_drawdown(equity_series) if len(equity_series) > 0 else 0.0

    # Simulate trades: each ticker contributes one "trade" (buy-and-hold return)
    trades: list[float] = []
    for ticker, df in ticker_frames.items():
        if len(df) >= 2:
            total_ret = (df["close"].iloc[-1] / df["close"].iloc[0]) - 1.0
            trades.append(float(total_ret))

    win: float = calc.win_rate(trades)

    final_value: float = equity_values[-1] if equity_values else initial_capital
    total_return: float = ((final_value - initial_capital) / initial_capital) * 100.0

    metrics = BacktestMetrics(
        sharpe_ratio=round(sharpe, 4),
        sortino_ratio=round(sortino, 4),
        max_drawdown=round(mdd, 4),
        win_rate=round(win, 4),
    )

    summary = BacktestSummary(
        initial_capital=initial_capital,
        final_value=round(final_value, 2),
        total_return=round(total_return, 4),
        total_trades=len(trades),
    )

    return BacktestResult(
        job_id=job_id,
        status="completed",
        equity_curve=equity_curve,
        benchmark_curve=benchmark_curve,
        metrics=metrics,
        summary=summary,
    )
