"""
Métricas de Overview para Asset Page (Gainify-style)
Calcula growth rates, margins, ROCE, Beta, dividend stats desde Tiingo data.
"""
import logging
import numpy as np
from typing import Optional

logger = logging.getLogger(__name__)


def _safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        f = float(val)
        return default if np.isnan(f) else f
    except (ValueError, TypeError):
        return default


def calculate_cagr(values: list[float]) -> float:
    """CAGR entre el primer y último valor de una lista (ordenada cronológicamente)."""
    clean = [v for v in values if v is not None and v != 0]
    if len(clean) < 2:
        return 0.0
    start = clean[0]
    end = clean[-1]
    n = len(clean) - 1
    if start == 0 or n <= 0:
        return 0.0
    try:
        return round(((end / start) ** (1 / n) - 1) * 100, 2)
    except Exception:
        return 0.0


def compute_beta(ticker_prices: list[dict], benchmark_prices: list[dict]) -> float:
    """Calcula Beta vs benchmark (SPY) usando retornos diarios."""
    try:
        # Crear dicts de fecha -> close
        ticker_map = {p["date"][:10]: p["close"] for p in ticker_prices if p.get("close")}
        bench_map = {p["date"][:10]: p["close"] for p in benchmark_prices if p.get("close")}
        common_dates = sorted(set(ticker_map.keys()) & set(bench_map.keys()))
        if len(common_dates) < 30:
            return 0.0

        t_returns = []
        b_returns = []
        for i in range(1, len(common_dates)):
            t_prev = ticker_map[common_dates[i - 1]]
            t_curr = ticker_map[common_dates[i]]
            b_prev = bench_map[common_dates[i - 1]]
            b_curr = bench_map[common_dates[i]]
            if t_prev and b_prev and t_prev > 0 and b_prev > 0:
                t_returns.append((t_curr - t_prev) / t_prev)
                b_returns.append((b_curr - b_prev) / b_prev)

        if len(t_returns) < 20:
            return 0.0

        cov = np.cov(t_returns, b_returns)[0][1]
        var = np.var(b_returns)
        if var == 0:
            return 0.0
        beta = cov / var
        return round(beta, 2)
    except Exception as e:
        logger.warning(f"Beta calculation failed: {e}")
        return 0.0


def compute_roce(balance_sheet: list[dict], income_stmt: list[dict]) -> float:
    """ROCE = EBIT / Capital Employed.
    Capital Employed = Total Assets - Current Liabilities.
    """
    try:
        if not balance_sheet or not income_stmt:
            return 0.0
        # Tomar el período más reciente donde tengamos ambos
        bs = balance_sheet[0]
        inc = income_stmt[0]
        total_assets = _safe_float(bs.get("totalAssets"), 0)
        current_liab = _safe_float(bs.get("totalLiabilities", bs.get("currentLiabilities", 0)), 0)
        ebit = _safe_float(inc.get("ebit", inc.get("operatingIncome", 0)), 0)
        capital_employed = total_assets - current_liab
        if capital_employed <= 0:
            return 0.0
        return round((ebit / capital_employed) * 100, 2)
    except Exception as e:
        logger.warning(f"ROCE calculation failed: {e}")
        return 0.0


def extract_growth_rates(income_stmt: list[dict], cash_flow: list[dict]) -> dict:
    """Extrae CAGR 3Y para Revenue, EPS, OCF, FCF."""
    result = {"revenue": 0.0, "eps": 0.0, "ocf": 0.0, "fcf": 0.0}
    try:
        # Revenue: tomar annual income statements ordenados cronológicamente
        revenues = []
        eps_values = []
        for stmt in reversed(income_stmt):  # reversed para orden cronológico
            rev = _safe_float(stmt.get("revenue", stmt.get("totalRevenue")), None)
            if rev and rev > 0:
                revenues.append(rev)
            ep = _safe_float(stmt.get("eps", stmt.get("basicEPS")), None)
            if ep is not None:
                eps_values.append(ep)

        if len(revenues) >= 2:
            result["revenue"] = calculate_cagr(revenues)
        if len(eps_values) >= 2:
            result["eps"] = calculate_cagr(eps_values)

        # Cash flows
        ocfs = []
        fcfs = []
        for stmt in reversed(cash_flow):
            ocf = _safe_float(stmt.get("operatingCashFlow", stmt.get("ncfo")), None)
            if ocf is not None:
                ocfs.append(ocf)
            fcf = _safe_float(stmt.get("freeCashFlow"), None)
            if fcf is not None:
                fcfs.append(fcf)

        if len(ocfs) >= 2:
            result["ocf"] = calculate_cagr(ocfs)
        if len(fcfs) >= 2:
            result["fcf"] = calculate_cagr(fcfs)

    except Exception as e:
        logger.warning(f"Growth rate calculation failed: {e}")
    return result


def extract_dividend_stats(prices: list[dict], net_income: float, shares: float) -> dict:
    """Calcula DPS, payout ratio, yield, y CAGR 3Y."""
    result = {"dps": 0.0, "payoutRatio": 0.0, "divYield": 0.0, "dps3YCAGR": 0.0}
    try:
        divs = [(p["date"][:10], p["divCash"]) for p in prices if p.get("divCash", 0) > 0]
        if not divs:
            return result

        # Agrupar por año
        from collections import defaultdict
        yearly = defaultdict(float)
        for date, val in divs:
            year = date[:4]
            yearly[year] += val

        years = sorted(yearly.keys())
        if len(years) >= 1:
            latest_dps = yearly[years[-1]]
            result["dps"] = round(latest_dps, 2)
            if net_income and shares and shares > 0:
                eps = net_income / shares
                if eps > 0:
                    result["payoutRatio"] = round((latest_dps / eps) * 100, 2)
            # Yield: usar último precio
            if prices:
                last_price = prices[-1].get("close", 0)
                if last_price > 0:
                    result["divYield"] = round((latest_dps / last_price) * 100, 2)

        if len(years) >= 3:
            vals = [yearly[y] for y in years]
            result["dps3YCAGR"] = calculate_cagr(vals)

    except Exception as e:
        logger.warning(f"Dividend stats calculation failed: {e}")
    return result


def format_market_cap(value: float) -> str:
    if value >= 1e12:
        return f"${value/1e12:.2f}T"
    elif value >= 1e9:
        return f"${value/1e9:.2f}B"
    elif value >= 1e6:
        return f"${value/1e6:.2f}M"
    else:
        return f"${value:,.0f}"


def format_large_number(value: float) -> str:
    if value >= 1e12:
        return f"{value/1e12:.2f}T"
    elif value >= 1e9:
        return f"{value/1e9:.2f}B"
    elif value >= 1e6:
        return f"{value/1e6:.2f}M"
    else:
        return f"{value:,.0f}"
