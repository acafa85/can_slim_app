"""Tests for the backtesting router — POST /run, GET /status, GET /results."""

import os
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.routers.backtesting import router
from backend.api.schemas import (
    BacktestMetrics,
    BacktestResult,
    BacktestStatus,
    BacktestSummary,
    EquityCurvePoint,
)

# Minimal app with just the backtesting router
_test_app = FastAPI()
_test_app.include_router(router, prefix="/api/v1/backtesting")


@pytest.fixture
def client():
    return TestClient(_test_app)


def _valid_request() -> dict:
    return {
        "tickers": ["AAPL", "MSFT"],
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_capital": 100000,
        "benchmark": "SPY",
    }


def _make_result(job_id: str = "abc-123", status: str = "completed") -> BacktestResult:
    return BacktestResult(
        job_id=job_id,
        status=status,
        equity_curve=[EquityCurvePoint(date="2023-01-02", value=100000)],
        benchmark_curve=[EquityCurvePoint(date="2023-01-02", value=100000)],
        metrics=BacktestMetrics(
            sharpe_ratio=1.2, sortino_ratio=1.5, max_drawdown=0.08, win_rate=0.6
        ),
        summary=BacktestSummary(
            initial_capital=100000, final_value=112000, total_return=12.0, total_trades=2
        ),
    )


# ── POST /run ──────────────────────────────────────────────────────────

class TestRunBacktest:

    @patch("backend.api.routers.backtesting.submit_job", return_value="job-uuid-1")
    def test_valid_request_returns_202(self, mock_submit, client):
        resp = client.post("/api/v1/backtesting/run", json=_valid_request())
        assert resp.status_code == 202
        body = resp.json()
        assert body["job_id"] == "job-uuid-1"
        assert body["status"] == "queued"

    def test_initial_capital_zero_returns_422(self, client):
        payload = _valid_request()
        payload["initial_capital"] = 0
        resp = client.post("/api/v1/backtesting/run", json=payload)
        assert resp.status_code == 422

    def test_initial_capital_negative_returns_422(self, client):
        payload = _valid_request()
        payload["initial_capital"] = -5000
        resp = client.post("/api/v1/backtesting/run", json=payload)
        assert resp.status_code == 422

    def test_empty_tickers_returns_422(self, client):
        payload = _valid_request()
        payload["tickers"] = []
        resp = client.post("/api/v1/backtesting/run", json=payload)
        assert resp.status_code == 422

    def test_more_than_10_tickers_returns_422(self, client):
        """Pydantic max_length=10 catches this with 422."""
        payload = _valid_request()
        payload["tickers"] = [f"T{i}" for i in range(11)]
        resp = client.post("/api/v1/backtesting/run", json=payload)
        assert resp.status_code == 422


# ── GET /status/{job_id} ──────────────────────────────────────────────

class TestGetStatus:

    @patch("backend.api.routers.backtesting.get_job_status")
    def test_existing_job_returns_status(self, mock_status, client):
        mock_status.return_value = BacktestStatus(
            job_id="abc-123", status="running", error=None
        )
        resp = client.get("/api/v1/backtesting/status/abc-123")
        assert resp.status_code == 200
        body = resp.json()
        assert body["job_id"] == "abc-123"
        assert body["status"] == "running"

    @patch("backend.api.routers.backtesting.get_job_status", return_value=None)
    def test_unknown_job_returns_404(self, mock_status, client):
        resp = client.get("/api/v1/backtesting/status/nonexistent")
        assert resp.status_code == 404


# ── GET /results/{job_id} ─────────────────────────────────────────────

class TestGetResults:

    @patch("backend.api.routers.backtesting.get_job_result")
    def test_completed_job_returns_result(self, mock_result, client):
        mock_result.return_value = _make_result()
        resp = client.get("/api/v1/backtesting/results/abc-123")
        assert resp.status_code == 200
        body = resp.json()
        assert body["job_id"] == "abc-123"
        assert body["status"] == "completed"
        assert "equity_curve" in body
        assert "metrics" in body
        assert "summary" in body

    @patch("backend.api.routers.backtesting.get_job_status", return_value=None)
    @patch("backend.api.routers.backtesting.get_job_result", return_value=None)
    def test_unknown_job_returns_404(self, mock_result, mock_status, client):
        resp = client.get("/api/v1/backtesting/results/nonexistent")
        assert resp.status_code == 404

    @patch("backend.api.routers.backtesting.get_job_status")
    @patch("backend.api.routers.backtesting.get_job_result", return_value=None)
    def test_failed_job_returns_200_with_error(self, mock_result, mock_status, client):
        mock_status.return_value = BacktestStatus(
            job_id="fail-1", status="failed", error="Simulation timed out"
        )
        resp = client.get("/api/v1/backtesting/results/fail-1")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "failed"
        assert "error" in body
        assert body["error"] == "Simulation timed out"

    @patch("backend.api.routers.backtesting.get_job_status")
    @patch("backend.api.routers.backtesting.get_job_result", return_value=None)
    def test_queued_job_returns_404(self, mock_result, mock_status, client):
        mock_status.return_value = BacktestStatus(
            job_id="q-1", status="queued", error=None
        )
        resp = client.get("/api/v1/backtesting/results/q-1")
        assert resp.status_code == 404
