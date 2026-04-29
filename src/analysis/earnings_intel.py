"""Earnings Intelligence — Institutional earnings analysis.

Computes: Surprise history, SUE score, beat rate, revision momentum,
PEAD signal, accruals quality.

All yfinance calls go through src.cache.yf_cache.
The earnings bundle (7 properties) is fetched with ONE yf.Ticker call
instead of 7–10 separate calls.
"""

import numpy as np
import pandas as pd
import logging
from src.cache import tiingo_adapter as yf_cache

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sf(val, default=0.0):
    if val is None:
        return default
    try:
        f = float(val)
        return default if np.isnan(f) else f
    except (ValueError, TypeError):
        return default


def _norm(df):
    """Normalize DataFrame index: remove spaces."""
    if df is not None and not df.empty:
        df = df.copy()
        df.index = [idx.replace(" ", "") for idx in df.index]
    return df


def compute_earnings_intel(symbol: str) -> dict:
    """Comprehensive earnings intelligence analysis.

    Uses get_earnings_bundle() to fetch all 7 earnings properties with
    a single yf.Ticker call instead of 10 separate cached calls.
    """
    r = {"symbol": symbol, "error": None}

    try:
        info = yf_cache.get_ticker_info(symbol)
        r["name"] = info.get("shortName", symbol)
        r["sector"] = info.get("sector", "N/A")
        r["current_price"] = _sf(info.get("currentPrice") or info.get("regularMarketPrice"))

        # Fetch all earnings data in ONE call (replaces 7 separate cached functions)
        bundle = yf_cache.get_earnings_bundle(symbol)

        # ── Earnings Surprise History ──
        surprises = []
        try:
            eh = bundle.get("earnings_history", pd.DataFrame())
            if eh is not None and not eh.empty:
                for _, row in eh.iterrows():
                    actual = _sf(row.get("epsActual"))
                    estimate = _sf(row.get("epsEstimate"))
                    surprise_pct = (
                        _sf(row.get("surprisePercent")) * 100
                        if row.get("surprisePercent") is not None
                        else None
                    )
                    if surprise_pct is None and estimate != 0:
                        surprise_pct = ((actual - estimate) / abs(estimate)) * 100

                    quarter = str(row.get("quarter", ""))
                    date = (
                        str(row.name.date()) if hasattr(row.name, "date") else str(row.name)
                    )

                    surprises.append({
                        "date": date,
                        "quarter": quarter,
                        "actual": actual,
                        "estimate": estimate,
                        "surprise_pct": round(surprise_pct, 1) if surprise_pct is not None else None,
                        "beat": actual > estimate if estimate != 0 else None,
                    })
        except Exception as e:
            logger.debug("earnings_history failed for %s: %s", symbol, e)

        r["surprises"] = surprises

        beats = [s for s in surprises if s.get("beat") is True]
        valid = [s for s in surprises if s.get("beat") is not None]
        r["beat_rate"] = len(beats) / len(valid) if valid else None
        r["beat_count"] = len(beats)
        r["total_quarters"] = len(valid)

        valid_pcts = [s["surprise_pct"] for s in surprises if s.get("surprise_pct") is not None]
        r["avg_surprise_pct"] = np.mean(valid_pcts) if valid_pcts else None

        if len(valid_pcts) >= 4:
            std_surprise = np.std(valid_pcts)
            if std_surprise > 0 and valid_pcts:
                r["sue_score"] = round(valid_pcts[0] / std_surprise, 2)
            else:
                r["sue_score"] = None
        else:
            r["sue_score"] = None

        # ── EPS Trend ──
        eps_trend = {}
        try:
            trend = bundle.get("eps_trend", pd.DataFrame())
            if trend is not None and not trend.empty:
                for period in trend.columns:
                    col_data = {}
                    for idx in trend.index:
                        val = _sf(trend.loc[idx, period])
                        col_data[str(idx)] = val
                    eps_trend[str(period)] = col_data
        except Exception as e:
            logger.debug("eps_trend failed for %s: %s", symbol, e)

        r["eps_trend"] = eps_trend

        # ── EPS Revisions ──
        revisions = {}
        try:
            rev = bundle.get("eps_revisions", pd.DataFrame())
            if rev is not None and not rev.empty:
                for period in rev.columns:
                    col_data = {}
                    for idx in rev.index:
                        val = _sf(rev.loc[idx, period])
                        col_data[str(idx)] = int(val)
                    revisions[str(period)] = col_data
        except Exception as e:
            logger.debug("eps_revisions failed for %s: %s", symbol, e)

        r["revisions"] = revisions

        total_up = 0
        total_down = 0
        for period_data in revisions.values():
            for key, val in period_data.items():
                if "up" in key.lower():
                    total_up += val
                elif "down" in key.lower():
                    total_down += val

        if total_up + total_down > 0:
            if total_up > total_down * 1.5:
                r["revision_direction"] = "ALCISTA"
            elif total_down > total_up * 1.5:
                r["revision_direction"] = "BAJISTA"
            else:
                r["revision_direction"] = "MIXTA"
        else:
            r["revision_direction"] = "N/A"
        r["revisions_up"] = total_up
        r["revisions_down"] = total_down

        # ── Earnings Estimates ──
        estimates = {}
        try:
            est = bundle.get("earnings_estimate", pd.DataFrame())
            if est is not None and not est.empty:
                for period in est.columns:
                    col_data = {}
                    for idx in est.index:
                        val = est.loc[idx, period]
                        try:
                            col_data[str(idx)] = round(float(val), 2) if pd.notna(val) else None
                        except (ValueError, TypeError):
                            col_data[str(idx)] = None
                    estimates[str(period)] = col_data
        except Exception as e:
            logger.debug("earnings_estimate failed for %s: %s", symbol, e)

        r["estimates"] = estimates

        # ── Revenue Estimates ──
        rev_estimates = {}
        try:
            rev_est = bundle.get("revenue_estimate", pd.DataFrame())
            if rev_est is not None and not rev_est.empty:
                for period in rev_est.columns:
                    col_data = {}
                    for idx in rev_est.index:
                        val = rev_est.loc[idx, period]
                        try:
                            col_data[str(idx)] = round(float(val), 2) if pd.notna(val) else None
                        except (ValueError, TypeError):
                            col_data[str(idx)] = None
                    rev_estimates[str(period)] = col_data
        except Exception as e:
            logger.debug("revenue_estimate failed for %s: %s", symbol, e)

        r["revenue_estimates"] = rev_estimates

        # ── Growth Estimates ──
        growth = {}
        try:
            ge = bundle.get("growth_estimates", pd.DataFrame())
            if ge is not None and not ge.empty:
                for col in ge.columns:
                    col_data = {}
                    for idx in ge.index:
                        val = ge.loc[idx, col]
                        try:
                            col_data[str(idx)] = round(float(val) * 100, 1) if pd.notna(val) else None
                        except (ValueError, TypeError):
                            col_data[str(idx)] = None
                    growth[str(col)] = col_data
        except Exception as e:
            logger.debug("growth_estimates failed for %s: %s", symbol, e)

        r["growth_estimates"] = growth

        # ── Accruals Quality ──
        try:
            inc_stmt = _norm(yf_cache.get_income_stmt(symbol))
            cf_stmt = _norm(yf_cache.get_cashflow(symbol))
            bal = _norm(yf_cache.get_balance_sheet(symbol))
            if (
                inc_stmt is not None and not inc_stmt.empty
                and cf_stmt is not None and not cf_stmt.empty
                and bal is not None and not bal.empty
            ):
                ic = inc_stmt.columns[0]
                cc = cf_stmt.columns[0]
                bc = bal.columns[0]

                ni = _sf(inc_stmt.loc["NetIncome", ic]) if "NetIncome" in inc_stmt.index else 0
                ocf = _sf(cf_stmt.loc["OperatingCashFlow", cc]) if "OperatingCashFlow" in cf_stmt.index else 0
                ta = _sf(bal.loc["TotalAssets", bc]) if "TotalAssets" in bal.index else 0

                accruals = ni - ocf
                accruals_ratio = accruals / ta if ta > 0 else 0

                r["accruals"] = {
                    "net_income": ni,
                    "operating_cf": ocf,
                    "accruals": accruals,
                    "accruals_ratio": round(accruals_ratio, 4),
                    "quality": "ALTA (Cash > Earnings)" if ocf > ni else "BAJA (Earnings > Cash)",
                }
            else:
                r["accruals"] = None
        except Exception:
            r["accruals"] = None

        # ── Next Earnings Date ──
        try:
            dates = bundle.get("earnings_dates", pd.DataFrame())
            if dates is not None and not dates.empty:
                future = dates[dates.index >= pd.Timestamp.now()]
                if not future.empty:
                    r["next_earnings"] = str(future.index[0].date())
                else:
                    r["next_earnings"] = str(dates.index[0].date()) + " (pasado)"
            else:
                r["next_earnings"] = "N/A"
        except Exception:
            r["next_earnings"] = "N/A"

        # ── PEAD Signal ──
        if surprises and surprises[0].get("beat"):
            sp = surprises[0].get("surprise_pct", 0) or 0
            if sp > 5:
                r["pead_signal"] = "FUERTE ALCISTA"
            elif sp > 0:
                r["pead_signal"] = "ALCISTA"
            else:
                r["pead_signal"] = "NEUTRAL"
        elif surprises and surprises[0].get("beat") is False:
            sp = surprises[0].get("surprise_pct", 0) or 0
            if sp < -5:
                r["pead_signal"] = "FUERTE BAJISTA"
            elif sp < 0:
                r["pead_signal"] = "BAJISTA"
            else:
                r["pead_signal"] = "NEUTRAL"
        else:
            r["pead_signal"] = "N/A"

    except Exception as e:
        logger.error("Earnings intel failed for %s: %s", symbol, e)
        r["error"] = str(e)

    return r
