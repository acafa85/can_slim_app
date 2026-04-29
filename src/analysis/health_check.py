"""Financial Health Check — Institutional quality scoring.

Computes: Piotroski F-Score (0-9), Altman Z-Score, Beneish M-Score.
All from yfinance financial statements.

All yfinance calls go through src.cache.yf_cache.
"""

import numpy as np
import logging
from src.cache import tiingo_adapter as yf_cache

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sf(val, default=0.0):
    """Safe float conversion."""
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


def _get(df, key, col, default=0.0):
    """Safely get value from DataFrame."""
    if df is None or df.empty or key not in df.index:
        return default
    return _sf(df.loc[key, col], default)


def _piotroski(symbol: str) -> dict:
    """Piotroski F-Score: 9 binary tests of financial strength."""
    result = {"score": 0, "tests": [], "error": None}

    try:
        inc = _norm(yf_cache.get_income_stmt(symbol))
        bs = _norm(yf_cache.get_balance_sheet(symbol))
        cf = _norm(yf_cache.get_cashflow(symbol))

        if inc is None or inc.empty or bs is None or bs.empty:
            result["error"] = "Datos financieros insuficientes"
            return result

        if len(inc.columns) < 2 or len(bs.columns) < 2:
            result["error"] = "Necesita >= 2 años de datos"
            return result

        cy, py = inc.columns[0], inc.columns[1]
        bcy, bpy = bs.columns[0], bs.columns[1]

        net_income = _get(inc, "NetIncome", cy)
        revenue_cy = _get(inc, "TotalRevenue", cy) or _get(inc, "OperatingRevenue", cy)
        gross_profit_cy = _get(inc, "GrossProfit", cy)
        total_assets_cy = _get(bs, "TotalAssets", bcy)
        total_assets_py = _get(bs, "TotalAssets", bpy)
        current_assets_cy = _get(bs, "CurrentAssets", bcy)
        current_liab_cy = _get(bs, "CurrentLiabilities", bcy)
        current_assets_py = _get(bs, "CurrentAssets", bpy)
        current_liab_py = _get(bs, "CurrentLiabilities", bpy)
        lt_debt_cy = _get(bs, "LongTermDebt", bcy)
        lt_debt_py = _get(bs, "LongTermDebt", bpy)
        shares_cy = _get(bs, "OrdinarySharesNumber", bcy) or _get(bs, "ShareIssued", bcy)
        shares_py = _get(bs, "OrdinarySharesNumber", bpy) or _get(bs, "ShareIssued", bpy)

        net_income_py = _get(inc, "NetIncome", py)
        revenue_py = _get(inc, "TotalRevenue", py) or _get(inc, "OperatingRevenue", py)
        gross_profit_py = _get(inc, "GrossProfit", py)

        ocf = 0.0
        if cf is not None and not cf.empty:
            ocf = _get(cf, "OperatingCashFlow", cf.columns[0])

        tests = []

        passed = net_income > 0
        tests.append({"name": "Net Income > 0", "passed": passed, "value": f"${net_income / 1e6:,.0f}M"})

        passed = ocf > 0
        tests.append({"name": "Operating Cash Flow > 0", "passed": passed, "value": f"${ocf / 1e6:,.0f}M"})

        roa_cy = net_income / total_assets_cy if total_assets_cy else 0
        roa_py = net_income_py / total_assets_py if total_assets_py else 0
        passed = roa_cy > roa_py
        tests.append({"name": "ROA creciente", "passed": passed, "value": f"{roa_cy:.3f} vs {roa_py:.3f}"})

        passed = ocf > net_income
        tests.append({"name": "Cash Flow > Net Income", "passed": passed, "value": f"OCF ${ocf / 1e6:,.0f}M vs NI ${net_income / 1e6:,.0f}M"})

        dr_cy = lt_debt_cy / total_assets_cy if total_assets_cy else 0
        dr_py = lt_debt_py / total_assets_py if total_assets_py else 0
        passed = dr_cy <= dr_py
        tests.append({"name": "Deuda L/P decreciente", "passed": passed, "value": f"{dr_cy:.3f} vs {dr_py:.3f}"})

        cr_cy = current_assets_cy / current_liab_cy if current_liab_cy else 0
        cr_py = current_assets_py / current_liab_py if current_liab_py else 0
        passed = cr_cy > cr_py
        tests.append({"name": "Current Ratio creciente", "passed": passed, "value": f"{cr_cy:.2f} vs {cr_py:.2f}"})

        passed = shares_cy <= shares_py * 1.01 if shares_py > 0 else True
        tests.append({"name": "Sin dilución de acciones", "passed": passed, "value": f"{shares_cy / 1e6:,.0f}M vs {shares_py / 1e6:,.0f}M"})

        gm_cy = gross_profit_cy / revenue_cy if revenue_cy else 0
        gm_py = gross_profit_py / revenue_py if revenue_py else 0
        passed = gm_cy > gm_py
        tests.append({"name": "Margen bruto creciente", "passed": passed, "value": f"{gm_cy:.1%} vs {gm_py:.1%}"})

        at_cy = revenue_cy / total_assets_cy if total_assets_cy else 0
        at_py = revenue_py / total_assets_py if total_assets_py else 0
        passed = at_cy > at_py
        tests.append({"name": "Asset Turnover creciente", "passed": passed, "value": f"{at_cy:.3f} vs {at_py:.3f}"})

        score = sum(1 for t in tests if t["passed"])
        result["score"] = score
        result["tests"] = tests

    except Exception as e:
        result["error"] = str(e)

    return result


def _altman_z(symbol: str) -> dict:
    """Altman Z-Score: Bankruptcy risk indicator."""
    result = {"score": 0.0, "zone": "N/A", "components": [], "error": None}

    try:
        info = yf_cache.get_ticker_info(symbol)
        bs = _norm(yf_cache.get_balance_sheet(symbol))
        inc = _norm(yf_cache.get_income_stmt(symbol))

        if bs is None or bs.empty or inc is None or inc.empty:
            result["error"] = "Datos insuficientes"
            return result

        bc = bs.columns[0]
        ic = inc.columns[0]

        total_assets = _get(bs, "TotalAssets", bc)
        if total_assets <= 0:
            result["error"] = "Total Assets = 0"
            return result

        current_assets = _get(bs, "CurrentAssets", bc)
        current_liab = _get(bs, "CurrentLiabilities", bc)
        retained_earnings = _get(bs, "RetainedEarnings", bc)
        ebit = _get(inc, "EBIT", ic) or _get(inc, "OperatingIncome", ic)
        revenue = _get(inc, "TotalRevenue", ic) or _get(inc, "OperatingRevenue", ic)
        mcap = _sf(info.get("marketCap"))
        total_liab = (
            _get(bs, "TotalLiabilitiesNetMinorityInterest", bc)
            or _get(bs, "TotalLiabilities", bc)
            or (total_assets - _get(bs, "StockholdersEquity", bc))
        )

        wc = current_assets - current_liab

        x1 = wc / total_assets
        x2 = retained_earnings / total_assets
        x3 = ebit / total_assets
        x4 = mcap / total_liab if total_liab > 0 else 0
        x5 = revenue / total_assets

        z = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5

        if z > 2.99:
            zone = "SEGURO"
        elif z > 1.81:
            zone = "ZONA GRIS"
        else:
            zone = "PELIGRO"

        result["score"] = round(z, 2)
        result["zone"] = zone
        result["components"] = [
            {"name": "X1: Working Capital / Total Assets", "value": round(x1, 4), "weighted": round(1.2 * x1, 4)},
            {"name": "X2: Retained Earnings / Total Assets", "value": round(x2, 4), "weighted": round(1.4 * x2, 4)},
            {"name": "X3: EBIT / Total Assets", "value": round(x3, 4), "weighted": round(3.3 * x3, 4)},
            {"name": "X4: Market Cap / Total Liabilities", "value": round(x4, 4), "weighted": round(0.6 * x4, 4)},
            {"name": "X5: Revenue / Total Assets", "value": round(x5, 4), "weighted": round(1.0 * x5, 4)},
        ]

    except Exception as e:
        result["error"] = str(e)

    return result


def _beneish_m(symbol: str) -> dict:
    """Beneish M-Score: Earnings manipulation detection."""
    result = {"score": 0.0, "flag": "N/A", "variables": [], "error": None}

    try:
        inc = _norm(yf_cache.get_income_stmt(symbol))
        bs = _norm(yf_cache.get_balance_sheet(symbol))
        cf = _norm(yf_cache.get_cashflow(symbol))

        if inc is None or bs is None or len(inc.columns) < 2 or len(bs.columns) < 2:
            result["error"] = "Necesita >= 2 años de datos"
            return result

        ic0, ic1 = inc.columns[0], inc.columns[1]
        bc0, bc1 = bs.columns[0], bs.columns[1]

        rev_c = _get(inc, "TotalRevenue", ic0) or _get(inc, "OperatingRevenue", ic0)
        rev_p = _get(inc, "TotalRevenue", ic1) or _get(inc, "OperatingRevenue", ic1)
        cogs_c = abs(_get(inc, "CostOfRevenue", ic0))
        cogs_p = abs(_get(inc, "CostOfRevenue", ic1))
        ni_c = _get(inc, "NetIncome", ic0)
        sga_c = abs(_get(inc, "SellingGeneralAndAdministration", ic0))
        sga_p = abs(_get(inc, "SellingGeneralAndAdministration", ic1))
        dep_c = abs(
            _get(inc, "DepreciationAndAmortizationInIncomeStatement", ic0)
            or _get(inc, "Depreciation", ic0)
            or _get(inc, "ReconciledDepreciation", ic0)
        )
        dep_p = abs(
            _get(inc, "DepreciationAndAmortizationInIncomeStatement", ic1)
            or _get(inc, "Depreciation", ic1)
            or _get(inc, "ReconciledDepreciation", ic1)
        )

        receivables_c = (
            _get(bs, "Receivables", bc0)
            or _get(bs, "AccountsReceivable", bc0)
            or _get(bs, "NetReceivables", bc0)
        )
        receivables_p = (
            _get(bs, "Receivables", bc1)
            or _get(bs, "AccountsReceivable", bc1)
            or _get(bs, "NetReceivables", bc1)
        )
        total_assets_c = _get(bs, "TotalAssets", bc0)
        total_assets_p = _get(bs, "TotalAssets", bc1)
        ppe_c = _get(bs, "NetPPE", bc0) or _get(bs, "PropertyPlantEquipmentNet", bc0)
        ppe_p = _get(bs, "NetPPE", bc1) or _get(bs, "PropertyPlantEquipmentNet", bc1)
        current_liab_c = _get(bs, "CurrentLiabilities", bc0)
        current_liab_p = _get(bs, "CurrentLiabilities", bc1)
        lt_debt_c = _get(bs, "LongTermDebt", bc0)
        lt_debt_p = _get(bs, "LongTermDebt", bc1)

        ocf = 0.0
        if cf is not None and not cf.empty:
            ocf = _get(cf, "OperatingCashFlow", cf.columns[0])

        if not rev_p or not total_assets_p or not total_assets_c:
            result["error"] = "Datos financieros clave = 0"
            return result

        dsr_c = receivables_c / rev_c if rev_c else 0
        dsr_p = receivables_p / rev_p if rev_p else 0
        dsri = dsr_c / dsr_p if dsr_p else 1.0

        gm_c = (rev_c - cogs_c) / rev_c if rev_c else 0
        gm_p = (rev_p - cogs_p) / rev_p if rev_p else 0
        gmi = gm_p / gm_c if gm_c else 1.0

        hard_assets_c = (ppe_c + _get(bs, "CurrentAssets", bc0)) / total_assets_c if total_assets_c else 0
        hard_assets_p = (ppe_p + _get(bs, "CurrentAssets", bc1)) / total_assets_p if total_assets_p else 0
        aq_c = 1 - hard_assets_c
        aq_p = 1 - hard_assets_p
        aqi = aq_c / aq_p if aq_p else 1.0

        sgi = rev_c / rev_p if rev_p else 1.0

        dep_rate_c = dep_c / (dep_c + ppe_c) if (dep_c + ppe_c) else 0
        dep_rate_p = dep_p / (dep_p + ppe_p) if (dep_p + ppe_p) else 0
        depi = dep_rate_p / dep_rate_c if dep_rate_c else 1.0

        sga_ratio_c = sga_c / rev_c if rev_c else 0
        sga_ratio_p = sga_p / rev_p if rev_p else 0
        sgai = sga_ratio_c / sga_ratio_p if sga_ratio_p else 1.0

        tata = (ni_c - ocf) / total_assets_c if total_assets_c else 0

        lev_c = (current_liab_c + lt_debt_c) / total_assets_c if total_assets_c else 0
        lev_p = (current_liab_p + lt_debt_p) / total_assets_p if total_assets_p else 0
        lvgi = lev_c / lev_p if lev_p else 1.0

        m = (
            -4.84
            + 0.920 * dsri
            + 0.528 * gmi
            + 0.404 * aqi
            + 0.892 * sgi
            + 0.115 * depi
            - 0.172 * sgai
            + 4.679 * tata
            - 0.327 * lvgi
        )

        flag = "PROBABLE MANIPULACIÓN" if m > -1.78 else "SIN INDICIOS"

        result["score"] = round(m, 2)
        result["flag"] = flag
        result["variables"] = [
            {"name": "DSRI (Receivables Index)", "value": round(dsri, 3)},
            {"name": "GMI (Gross Margin Index)", "value": round(gmi, 3)},
            {"name": "AQI (Asset Quality Index)", "value": round(aqi, 3)},
            {"name": "SGI (Sales Growth Index)", "value": round(sgi, 3)},
            {"name": "DEPI (Depreciation Index)", "value": round(depi, 3)},
            {"name": "SGAI (SG&A Index)", "value": round(sgai, 3)},
            {"name": "TATA (Accruals / Assets)", "value": round(tata, 3)},
            {"name": "LVGI (Leverage Index)", "value": round(lvgi, 3)},
        ]

    except Exception as e:
        result["error"] = str(e)

    return result


def compute_health_scores(symbol: str) -> dict:
    """Run all 3 health scoring models. Returns combined dict."""
    r = {"symbol": symbol, "error": None}

    try:
        info = yf_cache.get_ticker_info(symbol)
        r["name"] = info.get("shortName", symbol)
        r["sector"] = info.get("sector", "N/A")
        r["current_price"] = _sf(info.get("currentPrice") or info.get("regularMarketPrice"))

        r["piotroski"] = _piotroski(symbol)
        r["altman_z"] = _altman_z(symbol)
        r["beneish_m"] = _beneish_m(symbol)

        p_score = r["piotroski"].get("score", 0)
        z_zone = r["altman_z"].get("zone", "N/A")
        m_flag = r["beneish_m"].get("flag", "N/A")

        health_points = 0
        if p_score >= 7:
            health_points += 3
        elif p_score >= 5:
            health_points += 2
        elif p_score >= 3:
            health_points += 1

        if z_zone == "SEGURO":
            health_points += 3
        elif z_zone == "ZONA GRIS":
            health_points += 1

        if m_flag == "SIN INDICIOS":
            health_points += 3
        elif m_flag == "PROBABLE MANIPULACIÓN":
            health_points -= 2

        if health_points >= 7:
            r["overall"] = "EXCELENTE SALUD FINANCIERA"
        elif health_points >= 5:
            r["overall"] = "BUENA SALUD FINANCIERA"
        elif health_points >= 3:
            r["overall"] = "SALUD FINANCIERA ACEPTABLE"
        else:
            r["overall"] = "ALERTA: DEBILIDAD FINANCIERA"
        r["health_points"] = health_points

    except Exception as e:
        logger.error("Health check failed for %s: %s", symbol, e)
        r["error"] = str(e)

    return r
