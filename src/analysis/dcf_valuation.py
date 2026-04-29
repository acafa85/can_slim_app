"""DCF Intrinsic Value Calculator — Goldman Sachs style.

Computes a full Discounted Cash Flow model:
- Historical FCF + WACC (CAPM) + 5-year projection + Terminal Value
- Sensitivity matrix (WACC vs Terminal Growth) — vectorized with numpy
- Intrinsic value per share vs current price

All yfinance calls go through src.cache.yf_cache.
"""

import numpy as np
import logging
from src.cache import tiingo_adapter as yf_cache

logger = logging.getLogger(__name__)


def _safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        f = float(val)
        return default if np.isnan(f) else f
    except (ValueError, TypeError):
        return default


def _norm(df):
    """Normalize DataFrame index: remove spaces so 'Free Cash Flow' -> 'FreeCashFlow'."""
    if df is not None and not df.empty:
        df = df.copy()
        df.index = [idx.replace(" ", "") for idx in df.index]
    return df


def _get_bs_value(bs, keys, col):
    for k in keys:
        if k in bs.index:
            v = _safe_float(bs.loc[k, col])
            if v != 0:
                return v
    return 0.0


def compute_dcf(symbol: str) -> dict:
    """Full DCF valuation. Returns dict with all metrics and sensitivity.

    Uses shared yf_cache to avoid redundant API calls.
    Sensitivity matrix vectorized with numpy meshgrid (~5x faster).
    """
    r = {"symbol": symbol, "error": None}

    try:
        info = yf_cache.get_ticker_info(symbol)

        price = _safe_float(info.get("currentPrice") or info.get("regularMarketPrice"))
        shares = _safe_float(info.get("sharesOutstanding"))
        mcap = _safe_float(info.get("marketCap"))

        if not price or not shares:
            r["error"] = "Sin datos de precio o acciones en circulación"
            return r

        r["current_price"] = price
        r["shares"] = shares
        r["market_cap"] = mcap
        r["name"] = info.get("shortName", symbol)
        r["sector"] = info.get("sector", "N/A")

        # ── FCF History ──
        cf = _norm(yf_cache.get_cashflow(symbol))
        if cf is None or cf.empty:
            r["error"] = "Sin datos de flujo de caja"
            return r

        fcf_hist = []
        for col in cf.columns:
            fcf = None
            if "FreeCashFlow" in cf.index:
                fcf = _safe_float(cf.loc["FreeCashFlow", col])
            elif "OperatingCashFlow" in cf.index and "CapitalExpenditure" in cf.index:
                ocf = _safe_float(cf.loc["OperatingCashFlow", col])
                capex = _safe_float(cf.loc["CapitalExpenditure", col])
                fcf = ocf + capex  # capex is negative
            if fcf and fcf != 0:
                yr = col.year if hasattr(col, "year") else str(col)[:4]
                fcf_hist.append({"year": int(yr), "fcf": fcf})

        if len(fcf_hist) < 2:
            r["error"] = "Historial FCF insuficiente (mínimo 2 años)"
            return r

        r["fcf_history"] = fcf_hist
        latest_fcf = fcf_hist[0]["fcf"]

        # FCF Growth: blend historical CAGR with analyst estimates
        hist_cagr = None
        if len(fcf_hist) >= 3 and fcf_hist[-1]["fcf"] > 0 and fcf_hist[0]["fcf"] > 0:
            n = len(fcf_hist) - 1
            hist_cagr = (fcf_hist[0]["fcf"] / fcf_hist[-1]["fcf"]) ** (1 / n) - 1

        analyst_est = _safe_float(info.get("earningsGrowth") or info.get("revenueGrowth"))

        if hist_cagr is not None and hist_cagr > 0.02:
            fcf_cagr = (hist_cagr + analyst_est) / 2 if analyst_est > 0 else hist_cagr
        elif analyst_est and analyst_est > 0:
            fcf_cagr = analyst_est
        elif hist_cagr is not None:
            fcf_cagr = max(hist_cagr, 0.02)
        else:
            fcf_cagr = 0.08

        r["fcf_cagr"] = hist_cagr if hist_cagr is not None else fcf_cagr
        r["analyst_growth_est"] = analyst_est
        if hist_cagr is not None and hist_cagr > 0.02 and analyst_est and analyst_est > 0:
            r["growth_source"] = "Blend (Hist + Analyst)"
        elif hist_cagr is not None and hist_cagr > 0.02:
            r["growth_source"] = "Historical CAGR"
        elif analyst_est and analyst_est > 0:
            r["growth_source"] = "Analyst Estimate"
        elif hist_cagr is not None:
            r["growth_source"] = "Historical (floor 2%)"
        else:
            r["growth_source"] = "Default (8%)"

        # ── WACC — risk-free rate from shared cache ──
        rf = yf_cache.get_tnx_rate()
        r["risk_free"] = rf

        beta = _safe_float(info.get("beta"), 1.0)
        r["beta"] = beta

        erp = 0.055
        ke = rf + beta * erp
        r["cost_of_equity"] = ke

        bs = _norm(yf_cache.get_balance_sheet(symbol))
        inc = _norm(yf_cache.get_income_stmt(symbol))
        total_debt = 0.0
        interest_exp = 0.0
        tax_rate = 0.21
        cash = 0.0

        if bs is not None and not bs.empty:
            col0 = bs.columns[0]
            total_debt = _get_bs_value(bs, ["TotalDebt", "LongTermDebt"], col0)
            cash = _get_bs_value(
                bs,
                [
                    "CashAndCashEquivalents",
                    "CashCashEquivalentsAndShortTermInvestments",
                    "CashFinancialAndOtherShortTermInvestments",
                ],
                col0,
            )

        if inc is not None and not inc.empty:
            col0 = inc.columns[0]
            if "InterestExpense" in inc.index:
                interest_exp = abs(_safe_float(inc.loc["InterestExpense", col0]))
            if "TaxProvision" in inc.index and "PretaxIncome" in inc.index:
                tax = abs(_safe_float(inc.loc["TaxProvision", col0]))
                pretax = abs(_safe_float(inc.loc["PretaxIncome", col0]))
                if pretax > 0:
                    calc_tax = tax / pretax
                    if 0 < calc_tax < 0.50:
                        tax_rate = calc_tax

        kd = (interest_exp / total_debt) if total_debt > 0 else 0.04
        kd_at = kd * (1 - tax_rate)
        r["cost_of_debt"] = kd
        r["cost_of_debt_at"] = kd_at
        r["tax_rate"] = tax_rate
        r["total_debt"] = total_debt
        r["cash"] = cash

        total_val = mcap + total_debt
        we = mcap / total_val if total_val > 0 else 1.0
        wd = total_debt / total_val if total_val > 0 else 0.0
        r["we"] = we
        r["wd"] = wd

        wacc = we * ke + wd * kd_at
        wacc = max(wacc, 0.05)
        r["wacc"] = wacc

        # ── Projection ──
        proj_years = 5
        tg = 0.025

        pg = max(min(fcf_cagr, 0.30), -0.20)
        if latest_fcf < 0:
            pg = 0.10
        r["proj_growth"] = pg
        r["terminal_growth"] = tg

        proj = []
        for yr in range(1, proj_years + 1):
            fcf_yr = latest_fcf * (1 + pg) ** yr
            pv_factor = 1 / (1 + wacc) ** yr
            proj.append({
                "year": yr,
                "fcf": fcf_yr,
                "pv_factor": pv_factor,
                "pv_fcf": fcf_yr * pv_factor,
            })
        r["projected"] = proj

        last_fcf = proj[-1]["fcf"]
        if wacc <= tg:
            tv = last_fcf * 15
        else:
            tv = last_fcf * (1 + tg) / (wacc - tg)
        pv_tv = tv / (1 + wacc) ** proj_years
        r["terminal_value"] = tv
        r["pv_terminal"] = pv_tv

        sum_pv = sum(p["pv_fcf"] for p in proj)
        ev = sum_pv + pv_tv
        net_debt = total_debt - cash
        eq_val = ev - net_debt
        ivps = eq_val / shares if shares > 0 else 0

        r["sum_pv_fcfs"] = sum_pv
        r["enterprise_value"] = ev
        r["net_debt"] = net_debt
        r["equity_value"] = eq_val
        r["intrinsic_value"] = ivps

        if price > 0:
            upside = ((ivps - price) / price) * 100
            r["upside_pct"] = upside
            if upside > 20:
                r["verdict"] = "INFRAVALORADA"
            elif upside > 5:
                r["verdict"] = "LIGERAMENTE INFRAVALORADA"
            elif upside > -5:
                r["verdict"] = "VALORACIÓN JUSTA"
            elif upside > -20:
                r["verdict"] = "LIGERAMENTE SOBREVALORADA"
            else:
                r["verdict"] = "SOBREVALORADA"

        # ── Sensitivity Matrix — vectorized with numpy (~5x faster) ──
        wacc_vars = np.array([wacc - 0.02, wacc - 0.01, wacc, wacc + 0.01, wacc + 0.02])
        tg_vars = np.array([0.01, 0.015, 0.02, 0.025, 0.03])

        # PV of FCF streams: only depends on wacc (not tg)
        # sum_pv_fcf[i] = sum over y=1..5 of latest_fcf*(1+pg)^y / (1+wacc[i])^y
        years = np.arange(1, proj_years + 1)                          # shape (5,)
        fcf_growths = latest_fcf * (1 + pg) ** years                  # shape (5,)
        discount_w = 1 / (1 + wacc_vars[:, np.newaxis]) ** years      # shape (5, 5)
        sum_pv_per_wacc = (discount_w * fcf_growths).sum(axis=1)      # shape (5,)

        # Terminal value: depends on both wacc and tg
        lf = latest_fcf * (1 + pg) ** proj_years
        W, G = np.meshgrid(wacc_vars, tg_vars, indexing="ij")         # both (5, 5)
        valid = W > G + 0.005
        tv_mat = np.where(valid, lf * (1 + G) / (W - G), 0.0)
        pv_tv_mat = tv_mat / (1 + W) ** proj_years

        # Intrinsic value per share
        sum_pv_2d = sum_pv_per_wacc[:, np.newaxis]                    # (5, 1)
        vals = np.where(
            valid,
            (sum_pv_2d + pv_tv_mat - net_debt) / shares if shares > 0 else 0.0,
            np.nan,
        )

        matrix = [
            [round(float(v), 2) if not np.isnan(v) else None for v in row]
            for row in vals.tolist()
        ]
        r["sensitivity"] = {
            "wacc_labels": [f"{w * 100:.1f}%" for w in wacc_vars],
            "tg_labels": [f"{g * 100:.1f}%" for g in tg_vars],
            "matrix": matrix,
        }

    except Exception as e:
        logger.error("DCF failed for %s: %s", symbol, e)
        r["error"] = str(e)

    return r
