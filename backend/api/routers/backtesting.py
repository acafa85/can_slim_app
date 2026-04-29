"""Backtesting router — endpoints for running and querying backtest simulations.

Validates: Requirements 6.2, 6.3, 6.4, 6.6, 6.7, 7.1, 7.2, 7.7, 7.8
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from backend.api.schemas import BacktestRequest, BacktestResult, BacktestStatus
from backend.api.services.backtest_worker import (
    get_job_result,
    get_job_status,
    submit_job,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/run", status_code=202)
async def run_backtest(request: BacktestRequest) -> dict:
    """Submit a new backtest simulation.

    Pydantic validates ``initial_capital > 0`` and ``1 <= len(tickers) <= 10``
    automatically (HTTP 422 on failure).  An explicit 400 is returned when
    the ticker list exceeds 10 elements (belt-and-suspenders guard).

    Returns HTTP 202 with ``{"job_id": "<uuid>", "status": "queued"}``.
    """
    # Extra guard: >10 tickers → 400 (Requirement 6.7)
    if len(request.tickers) > 10:
        raise HTTPException(
            status_code=400,
            detail="Máximo 10 tickers por simulación",
        )

    job_id: str = submit_job(request)
    return {"job_id": job_id, "status": "queued"}


@router.get("/status/{job_id}")
async def get_status(job_id: str) -> BacktestStatus:
    """Return the current status of a backtest job.

    Returns HTTP 404 if the *job_id* does not exist.
    """
    status: BacktestStatus | None = get_job_status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Simulación no encontrada")
    return status


@router.get("/results/{job_id}")
async def get_results(job_id: str) -> BacktestResult | dict:
    """Return the results of a completed backtest job.

    * 404 — *job_id* not found.
    * 200 with ``{"job_id", "status": "failed", "error": ...}`` — simulation failed.
    * 200 with full ``BacktestResult`` — simulation completed.
    """
    result: BacktestResult | None = get_job_result(job_id)
    if result is None:
        # Could be unknown job OR still running — check status first
        status = get_job_status(job_id)
        if status is None:
            raise HTTPException(status_code=404, detail="Simulación no encontrada")
        # Job exists but has no result yet (queued/running) or failed
        if status.status == "failed":
            return {
                "job_id": job_id,
                "status": "failed",
                "error": status.error or "Unknown error",
            }
        # Still queued or running — no result available yet
        raise HTTPException(status_code=404, detail="Simulación no encontrada")

    # If the result itself indicates failure, return the error payload
    if result.status == "failed":
        return {
            "job_id": result.job_id,
            "status": "failed",
            "error": "Simulation failed",
        }

    return result
