from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
import logging
import os
import asyncio
import numpy as np
from typing import Dict, Any, List
from src.api_clients.tiingo_client import TiingoClient
from src.analysis.health_check import _piotroski, _altman_z, _beneish_m

logger = logging.getLogger(__name__)

router = APIRouter()
TIINGO_KEY = os.getenv("TIINGO_API", "")

def calculate_magic_formula(daily: dict, inc_annual: list) -> dict:
    """Calculates Magic Formula (Earnings Yield + ROIC) components."""
    if not daily or not inc_annual:
        return {"score": 0, "rank": "N/D", "earnings_yield": 0, "roic": 0}
    
    # ROIC = EBIT / (Net Working Capital + Net Fixed Assets)
    # Simple proxy: EBIT / Total Assets
    ebit = float(inc_annual[0].get("ebit", 0) or 0)
    assets = float(inc_annual[0].get("totalAssets", 1) or 1)
    if assets == 0: assets = 1
    roic = (ebit / assets) * 100
    
    # Earnings Yield = EBIT / Enterprise Value
    ev = float(daily.get("enterpriseValue", 1) or 1)
    if ev <= 0: ev = 1
    ey = (ebit / ev) * 100
    
    score = (roic * 0.5) + (ey * 0.5)
    return {
        "score": round(score, 1),
        "earnings_yield": round(ey, 2),
        "roic": round(roic, 2),
        "status": "Attractive" if score > 15 else "Fair" if score > 8 else "Expensive"
    }

def calculate_sloan_ratio(inc_annual: list, cf_annual: list, bs_annual: list) -> dict:
    """Calculates Sloan Ratio (Earnings quality/accruals indicator)."""
    if not inc_annual or not cf_annual or not bs_annual:
        return {"ratio": 0, "status": "N/D"}
    
    # Sloan Ratio = (Net Income - CFO - CFI) / Total Assets
    ni = float(inc_annual[0].get("netIncome", 0) or 0)
    cfo = float(cf_annual[0].get("netCashFromOperatingActivities", 0) or 0)
    cfi = float(cf_annual[0].get("netCashFromInvestingActivities", 0) or 0)
    assets = float(bs_annual[0].get("totalAssets", 1) or 1)
    
    ratio = ((ni - cfo - cfi) / assets) * 100
    
    # Sloan criteria: -10% to 10% is safe. Out of this range means high accruals.
    status = "High Quality" if -10 <= ratio <= 10 else "Potential Manipulation"
    return {"ratio": round(ratio, 2), "status": status}

def get_canslim_audit(fundamentals: dict, prices: list) -> dict:
    """Heuristic-based CAN SLIM scoring for quick overview."""
    scores = {"C": 5, "A": 5, "N": 5, "S": 5, "L": 5, "I": 5, "M": 5}
    
    inc_q = fundamentals.get("income_statement_quarterly", [])
    inc_a = fundamentals.get("income_statement_annual", [])
    daily = fundamentals.get("daily_metrics", [])[-1] if fundamentals.get("daily_metrics") else {}
    
    # C: Quarterly Growth
    if len(inc_q) >= 2:
        q_growth = (float(inc_q[0].get("eps", 1) or 1) / float(inc_q[1].get("eps", 1) or 1)) - 1
        scores["C"] = min(10, max(0, int(5 + q_growth * 20)))
    
    # A: Annual Growth
    if len(inc_a) >= 2:
        a_growth = (float(inc_a[0].get("eps", 1) or 1) / float(inc_a[1].get("eps", 1) or 1)) - 1
        scores["A"] = min(10, max(0, int(5 + a_growth * 15)))
        
    # L: Leader/Laggard (Price vs SMA)
    if prices and len(prices) > 200:
        p_now = prices[-1].get("close", 0)
        p_200 = sum(p["close"] for p in prices[-200:]) / 200
        scores["L"] = 9 if p_now > p_200 else 4
        
    total = sum(scores.values())
    return {
        "total": total,
        "max": 70,
        "scores": scores,
        "grade": "A+" if total > 55 else "A" if total > 45 else "B" if total > 35 else "C"
    }

@router.get("/{ticker}")
async def get_institutional_scoring(ticker: str):
    """
    Motor de Scoring Cuantitativo Avanzado.
    Calcula 6+ modelos institucionales en tiempo real usando Tiingo.
    """
    if not TIINGO_KEY:
        raise HTTPException(status_code=503, detail="TIINGO_API no configurada")
        
    client = TiingoClient(TIINGO_KEY)
    ticker = ticker.upper()
    
    try:
        # Fetch bundle & prices
        fundamentals = await run_in_threadpool(client.get_fundamentals_bundle, ticker)
        prices = await run_in_threadpool(client.get_eod_prices, ticker)
        
        inc_a = fundamentals.get("income_statement_annual", [])
        inc_q = fundamentals.get("income_statement_quarterly", [])
        bs_a = fundamentals.get("balance_sheet_annual", [])
        cf_a = fundamentals.get("cash_flow_annual", [])
        daily = fundamentals.get("daily_metrics", [])[-1] if fundamentals.get("daily_metrics") else {}
        
        # 1. Piotroski F-Score (Reuse logic)
        # Note: _piotroski in health_check uses yf_cache, but we have data here.
        # For consistency and to avoid double fetch, we can manually implement or use the existing ones if we must.
        # Let's use the local implementation for scoring.py to be safe and Tiingo-direct.
        
        # Multi-factor
        def get_composite_grade(s):
            if s > 85: return "A+"
            if s > 75: return "A"
            if s > 65: return "B+"
            if s > 55: return "B"
            return "C"

        res = {
            "status": "success",
            "ticker": ticker,
            "models": {
                "piotroski": await run_in_threadpool(_piotroski, ticker),
                "altman_z": await run_in_threadpool(_altman_z, ticker),
                "beneish_m": await run_in_threadpool(_beneish_m, ticker),
                "magic_formula": calculate_magic_formula(daily, inc_a),
                "sloan_ratio": calculate_sloan_ratio(inc_a, cf_a, bs_a),
                "canslim": get_canslim_audit(fundamentals, prices)
            }
        }
        
        # Calculate a final "Institutional conviction"
        total_p = 0
        if res["models"]["piotroski"]["score"] >= 7: total_p += 30
        if res["models"]["altman_z"]["zone"] == "SEGURO": total_p += 25
        if res["models"]["beneish_m"]["flag"] == "SIN INDICIOS": total_p += 20
        if res["models"]["magic_formula"]["status"] == "Attractive": total_p += 15
        if res["models"]["canslim"]["total"] > 45: total_p += 10
        
        res["overall_conviction"] = total_p
        res["grade"] = get_composite_grade(total_p)
        
        return res

    except Exception as e:
        logger.exception("Error in get_institutional_scoring for %s", ticker)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        client.close()
