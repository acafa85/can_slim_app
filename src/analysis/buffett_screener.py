"""
Buffett Quality Screener — Inspirado en claw-screener (rsoutar/claw-screener).

Escanea las acciones del S&P 500 buscando acciones de CALIDAD en sobreventa,
combinando análisis técnico (Williams %R) con 10 criterios fundamentales
inspirados en la filosofía de Warren Buffett.

Score combinado = Technical (30%) + Fundamental (70%)

No requiere LLM — 100% cómputo local con datos de yfinance.

Optimizaciones de performance:
  • S&P 500 list cacheada en disco (TTL 24h) → evita fetch de Wikipedia en cada ejecución
  • OHLCV descargado en bulk con yf.download() → 1 call por chunk en lugar de N calls
  • ticker.info obtenido del shared yf_cache → cache hits en tickers ya analizados
"""

import json
import logging
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

from src.cache import tiingo_adapter as yf_cache

log = logging.getLogger(__name__)

# ── S&P 500 Tickers with disk cache ─────────────────────────────────────────

_SP500_CACHE_PATH = os.path.join(tempfile.gettempdir(), "canslim_sp500_tickers.json")
_SP500_CACHE_TTL = 86400  # 24 hours


def get_sp500_tickers() -> list[str]:
    """Fetch current S&P 500 tickers from Wikipedia."""
    import io
    import requests as _req
    try:
        resp = _req.get(
            "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
            headers={"User-Agent": "Mozilla/5.0 (CAN SLIM Pro Stock Screener)"},
            timeout=10,
        )
        resp.raise_for_status()
        tables = pd.read_html(io.StringIO(resp.text))
        df = tables[0]
        tickers = df["Symbol"].str.strip().str.replace(".", "-", regex=False).tolist()
        return [t for t in tickers if t and isinstance(t, str)]
    except Exception as e:
        log.warning(f"Failed to fetch S&P 500 list from Wikipedia: {e}")
        return [
            "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "TSLA", "BRK-B",
            "UNH", "JNJ", "XOM", "JPM", "V", "PG", "MA", "HD", "CVX", "MRK",
            "ABBV", "LLY", "PEP", "KO", "AVGO", "COST", "WMT", "MCD", "CSCO",
            "TMO", "ACN", "ABT", "DHR", "NEE", "LIN", "PM", "TXN", "UNP",
            "RTX", "HON", "LOW", "AMGN", "IBM", "QCOM", "INTC", "CAT", "BA",
            "GE", "DE", "SBUX", "ISRG", "MDLZ", "GILD", "ADI", "BLK", "BKNG",
            "MMC", "ADP", "SYK", "VRTX", "REGN", "CB", "LRCX", "PLD", "CI",
            "NOW", "SNPS", "PANW", "CME", "MO", "ZTS", "SO", "DUK", "CL",
            "EOG", "SLB", "PNC", "USB", "TFC", "AEP", "D", "APD", "SHW",
            "FCX", "EMR", "NSC", "PSX", "MPC", "WM", "GD", "ITW", "HCA",
            "MCK", "AZO", "ORLY", "KMB", "CTAS", "PAYX", "FTNT", "MSCI",
            "AIG", "WBA",
        ]


def _get_sp500_tickers_cached() -> list[str]:
    """Get S&P 500 tickers with 24h disk cache — avoids Wikipedia fetch on every run."""
    try:
        if os.path.exists(_SP500_CACHE_PATH):
            age = time.time() - os.path.getmtime(_SP500_CACHE_PATH)
            if age < _SP500_CACHE_TTL:
                with open(_SP500_CACHE_PATH) as f:
                    tickers = json.load(f)
                    if tickers and len(tickers) > 100:
                        log.debug("S&P 500 list loaded from disk cache (%d tickers)", len(tickers))
                        return tickers
    except Exception:
        pass

    tickers = get_sp500_tickers()
    try:
        with open(_SP500_CACHE_PATH, "w") as f:
            json.dump(tickers, f)
        log.debug("S&P 500 list saved to disk cache (%d tickers)", len(tickers))
    except Exception:
        pass
    return tickers


# ── Williams %R ──────────────────────────────────────────────────────────────

def compute_williams_r(
    highs: list, lows: list, closes: list, period: int = 21
) -> float | None:
    """Calculate Williams %R. Returns value between -100 and 0."""
    if len(highs) < period or len(lows) < period or len(closes) < period:
        return None

    highest_high = max(highs[-period:])
    lowest_low = min(lows[-period:])
    current_close = closes[-1]

    if highest_high == lowest_low:
        return -50.0

    wr = ((highest_high - current_close) / (highest_high - lowest_low)) * -100
    return round(wr, 2)


# ── Bulk OHLCV download ───────────────────────────────────────────────────────

def _fetch_ohlcv_bulk(
    tickers: list[str], period: str = "3mo", chunk_size: int = 100
) -> dict[str, tuple]:
    """Download OHLCV for tickers using Tiingo adapter (secuencial con delays).
    Tiingo Free tier: limitado a 20 tickers por llamada para evitar 429s.
    Returns {ticker: (highs_list, lows_list, closes_list)}.
    """
    import time

    result: dict[str, tuple] = {}
    if len(tickers) > 20:
        log.warning("Tiingo Free: truncando escaneo de %d a 20 tickers para evitar 429", len(tickers))
        tickers = tickers[:20]

    for sym in tickers:
        try:
            df = yf_cache.get_price_history(sym, period)
            if df is not None and not df.empty and len(df) >= 21:
                result[sym] = (
                    df["High"].dropna().tolist(),
                    df["Low"].dropna().tolist(),
                    df["Close"].dropna().tolist(),
                )
            time.sleep(0.5)
        except Exception as e:
            log.debug("Bulk OHLCV failed for %s: %s", sym, e)
            time.sleep(0.5)

    log.debug("Bulk OHLCV: %d/%d tickers with data", len(result), len(tickers))
    return result


# ── 10 Buffett Criteria (Fundamental Analysis) ───────────────────────────────

def _safe_div(a, b, default=None):
    try:
        a, b = float(a), float(b)
        if b == 0:
            return default
        return a / b
    except (TypeError, ValueError):
        return default


def compute_buffett_score(info: dict, bs: dict, inc: dict, cf: dict) -> dict:
    """Evaluate 10 Buffett-inspired criteria."""
    tests = []

    def _get(d, *keys, default=0):
        for k in keys:
            v = d.get(k)
            if v is not None and v != 0:
                try:
                    return float(v)
                except (TypeError, ValueError):
                    continue
        return default

    cash = _get(bs, "CashAndCashEquivalents", "Cash And Cash Equivalents",
                "CashCashEquivalentsAndShortTermInvestments")
    if cash == 0:
        cash = _get(info, "totalCash")

    total_debt = _get(bs, "TotalDebt", "Total Debt", "LongTermDebt", "Long Term Debt")
    if total_debt == 0:
        total_debt = _get(info, "totalDebt")

    total_equity = _get(bs, "StockholdersEquity", "Stockholders Equity",
                        "TotalEquityGrossMinorityInterest")
    if total_equity == 0:
        total_equity = _get(info, "bookValue") * _get(info, "sharesOutstanding", default=1)

    total_liabilities = _get(bs, "TotalLiabilitiesNetMinorityInterest",
                             "Total Liabilities Net Minority Interest")
    current_assets = _get(bs, "CurrentAssets", "Current Assets")
    current_liabilities = _get(bs, "CurrentLiabilities", "Current Liabilities")
    total_assets = _get(bs, "TotalAssets", "Total Assets")

    net_income = _get(inc, "NetIncome", "Net Income", "NetIncomeCommonStockholders")
    if net_income == 0:
        net_income = _get(info, "netIncomeToCommon")

    total_revenue = _get(inc, "TotalRevenue", "Total Revenue")
    if total_revenue == 0:
        total_revenue = _get(info, "totalRevenue")

    operating_income = _get(inc, "OperatingIncome", "Operating Income", "EBIT")
    interest_expense = _get(inc, "InterestExpense", "Interest Expense")
    gross_profit = _get(inc, "GrossProfit", "Gross Profit")

    operating_cf = _get(cf, "OperatingCashFlow", "Operating Cash Flow",
                        "CashFlowFromContinuingOperatingActivities")
    capex = abs(_get(cf, "CapitalExpenditure", "Capital Expenditure", "CapitalExpenditures"))
    free_cf = operating_cf - capex if operating_cf else _get(cf, "FreeCashFlow", "Free Cash Flow")

    cash_to_debt = _safe_div(cash, total_debt) if total_debt > 0 else (10.0 if cash > 0 else 0)
    passed_1 = (cash_to_debt is not None and cash_to_debt > 1.0) if total_debt > 0 else (cash > 0)
    tests.append({"name": "Cash > Deuda Total", "passed": passed_1,
                  "value": f"Cash: ${cash:,.0f} vs Deuda: ${total_debt:,.0f}" if cash or total_debt else "N/A",
                  "threshold": "Cash/Deuda > 1.0x"})

    de_ratio = _safe_div(total_liabilities, total_equity) if total_equity > 0 else _safe_div(total_debt, total_equity)
    passed_2 = de_ratio is not None and de_ratio < 0.5
    tests.append({"name": "Deuda/Equity < 0.5", "passed": passed_2,
                  "value": f"D/E: {de_ratio:.2f}" if de_ratio is not None else "N/A", "threshold": "< 0.5"})

    roe = _safe_div(net_income, total_equity)
    if roe is None:
        roe = _safe_div(_get(info, "returnOnEquity"), 1)
    passed_3 = roe is not None and roe > 0.15
    tests.append({"name": "ROE > 15%", "passed": passed_3,
                  "value": f"ROE: {roe*100:.1f}%" if roe is not None else "N/A", "threshold": "> 15%"})

    current_ratio = _safe_div(current_assets, current_liabilities)
    if current_ratio is None:
        current_ratio = _safe_div(_get(info, "currentRatio"), 1)
    passed_4 = current_ratio is not None and current_ratio > 1.5
    tests.append({"name": "Current Ratio > 1.5", "passed": passed_4,
                  "value": f"CR: {current_ratio:.2f}" if current_ratio is not None else "N/A", "threshold": "> 1.5"})

    op_margin = _safe_div(operating_income, total_revenue)
    if op_margin is None:
        op_margin = _safe_div(_get(info, "operatingMargins"), 1)
    passed_5 = op_margin is not None and op_margin > 0.12
    tests.append({"name": "Margen Operativo > 12%", "passed": passed_5,
                  "value": f"OpMargin: {op_margin*100:.1f}%" if op_margin is not None else "N/A", "threshold": "> 12%"})

    asset_turnover = _safe_div(total_revenue, total_assets)
    passed_6 = asset_turnover is not None and asset_turnover > 0.5
    tests.append({"name": "Rotacion de Activos > 0.5", "passed": passed_6,
                  "value": f"AT: {asset_turnover:.2f}" if asset_turnover is not None else "N/A", "threshold": "> 0.5"})

    interest_coverage = _safe_div(operating_income, interest_expense) if interest_expense > 0 else (99.0 if operating_income > 0 else 0)
    passed_7 = interest_coverage is not None and interest_coverage > 3.0
    tests.append({"name": "Cobertura de Intereses > 3x", "passed": passed_7,
                  "value": f"IC: {interest_coverage:.1f}x" if interest_coverage is not None else "N/A", "threshold": "> 3x"})

    passed_8 = net_income > 0
    tests.append({"name": "Net Income > 0", "passed": passed_8,
                  "value": f"NI: ${net_income:,.0f}", "threshold": "> 0"})

    passed_9 = free_cf > 0
    tests.append({"name": "Free Cash Flow > 0", "passed": passed_9,
                  "value": f"FCF: ${free_cf:,.0f}", "threshold": "> 0"})

    roa = _safe_div(net_income, total_assets)
    if roa is None:
        roa = _safe_div(_get(info, "returnOnAssets"), 1)
    passed_10 = roa is not None and roa > 0.05
    tests.append({"name": "ROA > 5%", "passed": passed_10,
                  "value": f"ROA: {roa*100:.1f}%" if roa is not None else "N/A", "threshold": "> 5%"})

    score = sum(1 for t in tests if t["passed"])

    if score >= 8:
        verdict = "EXCEPCIONAL"
    elif score >= 6:
        verdict = "BUENA CALIDAD"
    elif score >= 4:
        verdict = "MODERADO"
    else:
        verdict = "DEBIL"

    return {"score": score, "max_score": 10, "verdict": verdict, "tests": tests}


# ── Single Ticker Buffett Analysis (for Master Report) ───────────────────────

def compute_buffett_single(ticker: str) -> dict:
    """Compute Buffett quality score + Williams %R for a single ticker.
    Uses shared yf_cache for all data.
    """
    try:
        info = yf_cache.get_ticker_info(ticker)
        bs_df = yf_cache.get_balance_sheet(ticker)
        inc_df = yf_cache.get_income_stmt(ticker)
        cf_df = yf_cache.get_cashflow(ticker)

        bs = bs_df.iloc[:, 0].to_dict() if bs_df is not None and not bs_df.empty else {}
        inc = inc_df.iloc[:, 0].to_dict() if inc_df is not None and not inc_df.empty else {}
        cf = cf_df.iloc[:, 0].to_dict() if cf_df is not None and not cf_df.empty else {}

        buffett = compute_buffett_score(info, bs, inc, cf)

        hist = yf_cache.get_price_history(ticker, "3mo")
        williams_r = None
        williams_signal = "N/A"
        if hist is not None and len(hist) >= 21:
            highs = hist["High"].tolist()
            lows = hist["Low"].tolist()
            closes = hist["Close"].tolist()
            williams_r = compute_williams_r(highs, lows, closes, 21)
            if williams_r is not None:
                if williams_r <= -80:
                    williams_signal = "SOBREVENTA"
                elif williams_r >= -20:
                    williams_signal = "SOBRECOMPRA"
                else:
                    williams_signal = "NEUTRAL"

        tech_score = ((williams_r + 100) / 100) if williams_r is not None else 0.5
        fundamental_pct = (buffett["score"] / 10) * 100
        combined = tech_score * 0.3 + fundamental_pct * 0.7

        return {
            "symbol": ticker,
            "buffett_score": buffett["score"],
            "buffett_max": 10,
            "buffett_verdict": buffett["verdict"],
            "buffett_tests": buffett["tests"],
            "williams_r": williams_r,
            "williams_signal": williams_signal,
            "tech_score": round(tech_score, 2),
            "combined_score": round(combined, 1),
            "price": info.get("regularMarketPrice") or info.get("currentPrice", 0),
            "name": info.get("shortName", ticker),
            "sector": info.get("sector", "N/A"),
        }
    except Exception as e:
        log.warning(f"Buffett analysis failed for {ticker}: {e}")
        return {"error": str(e), "symbol": ticker}


# ── Single ticker scan for screener ─────────────────────────────────────────

def _scan_single_ticker(ticker: str, ohlcv_data: tuple | None = None) -> dict | None:
    """Scan a single ticker for Williams %R + Buffett score.

    Args:
        ticker: Stock symbol.
        ohlcv_data: Pre-fetched (highs, lows, closes) tuple from bulk download.
                    If None, falls back to individual yf_cache fetch.
    """
    try:
        # OHLCV: use pre-fetched bulk data or fall back to cache
        if ohlcv_data is not None:
            highs, lows, closes = ohlcv_data
        else:
            hist = yf_cache.get_price_history(ticker, "3mo")
            if hist is None or len(hist) < 21:
                return None
            highs = hist["High"].dropna().tolist()
            lows = hist["Low"].dropna().tolist()
            closes = hist["Close"].dropna().tolist()

        if len(closes) < 21:
            return None

        wr = compute_williams_r(highs, lows, closes, 21)
        if wr is None:
            return None

        change_5d = 0
        if len(closes) >= 5:
            change_5d = ((closes[-1] - closes[-5]) / closes[-5]) * 100

        is_oversold = wr <= -80

        # Fundamentals from shared cache
        info = yf_cache.get_ticker_info(ticker)
        price = info.get("regularMarketPrice") or info.get("currentPrice", 0)
        if not price or price < 1:
            return None

        roe = info.get("returnOnEquity", 0) or 0
        current_ratio = info.get("currentRatio", 0) or 0
        op_margins = info.get("operatingMargins", 0) or 0
        de_ratio = info.get("debtToEquity", 0) or 0
        de_ratio = de_ratio / 100 if de_ratio > 5 else de_ratio

        quick_score = 0
        if info.get("totalCash", 0) > info.get("totalDebt", 0):
            quick_score += 1
        if de_ratio < 0.5:
            quick_score += 1
        if roe > 0.15:
            quick_score += 2
        if current_ratio > 1.5:
            quick_score += 1
        if op_margins > 0.12:
            quick_score += 1
        if info.get("freeCashflow", 0) and info.get("freeCashflow", 0) > 0:
            quick_score += 1
        if info.get("earningsGrowth", 0) and info.get("earningsGrowth", 0) > 0:
            quick_score += 1
        roa = info.get("returnOnAssets", 0) or 0
        if roa > 0.05:
            quick_score += 1
        ebitda = info.get("ebitda", 0) or 0
        interest = info.get("totalDebt", 0) * 0.04 if info.get("totalDebt", 0) else 0
        if interest > 0 and ebitda / interest > 3:
            quick_score += 1
        elif interest == 0 and ebitda > 0:
            quick_score += 1

        quick_score = min(quick_score, 10)

        tech_score = (wr + 100) / 100
        fundamental_pct = (quick_score / 10) * 100
        combined = tech_score * 0.3 + fundamental_pct * 0.7

        if wr <= -80:
            wr_signal = "SOBREVENTA"
        elif wr >= -20:
            wr_signal = "SOBRECOMPRA"
        else:
            wr_signal = "NEUTRAL"

        if quick_score >= 8:
            quality = "EXCEPCIONAL"
        elif quick_score >= 6:
            quality = "BUENA CALIDAD"
        elif quick_score >= 4:
            quality = "MODERADO"
        else:
            quality = "DEBIL"

        return {
            "symbol": ticker,
            "name": info.get("shortName", ticker),
            "price": round(price, 2),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "market_cap": info.get("marketCap", 0) or 0,
            "williams_r": round(wr, 1),
            "wr_signal": wr_signal,
            "is_oversold": is_oversold,
            "buffett_score": quick_score,
            "quality": quality,
            "combined_score": round(combined, 1),
            "tech_score": round(tech_score, 2),
            "roe": round(roe * 100, 1) if roe else 0,
            "op_margin": round(op_margins * 100, 1) if op_margins else 0,
            "current_ratio": round(current_ratio, 2) if current_ratio else 0,
            "de_ratio": round(de_ratio, 2) if de_ratio else 0,
            "change_5d": round(change_5d, 1),
            "pe": info.get("trailingPE", 0) or 0,
            "forward_pe": info.get("forwardPE", 0) or 0,
            "dividend_yield": round((info.get("dividendYield", 0) or 0) * 100, 2),
        }
    except Exception as e:
        log.debug(f"Scan failed for {ticker}: {e}")
        return None


# ── Full S&P 500 Screener ────────────────────────────────────────────────────

def run_buffett_screen(
    progress_cb=None,
    min_buffett_score: int = 5,
    oversold_only: bool = False,
    max_workers: int = 10,
    tickers_override: list | None = None,
) -> dict:
    """Run the full Buffett Quality Screener.

    Performance optimizations:
    1. S&P 500 list from disk cache (24h TTL) — skips Wikipedia fetch
    2. OHLCV downloaded in bulk with yf.download() — N calls → ceil(N/100) calls
    3. ticker.info from shared yf_cache — instant for recently analyzed tickers

    Args:
        progress_cb: callable(msg, pct) for progress updates
        min_buffett_score: minimum Buffett score to include (0-10)
        oversold_only: if True, only show oversold stocks (Williams %R < -80)
        max_workers: parallel workers for info fetching
        tickers_override: if provided, scan these tickers instead of S&P 500

    Returns:
        dict with all_results, oversold_quality, top_quality, stats
    """
    def _cb(msg, pct):
        if progress_cb:
            try:
                progress_cb(msg, pct)
            except Exception:
                pass

    if tickers_override:
        tickers = [str(t).strip().upper() for t in tickers_override if t]
        _cb(f"Preparando escaneo de {len(tickers)} acciones...", 0.01)
    else:
        _cb("Obteniendo lista del S&P 500 (cache)...", 0.01)
        tickers = _get_sp500_tickers_cached()

    total = len(tickers)
    _cb(f"Descargando datos de precio en bulk ({total} acciones)...", 0.04)

    # Phase 1: Bulk OHLCV download — replaces N individual history() calls
    ohlcv_cache = _fetch_ohlcv_bulk(tickers, period="3mo", chunk_size=100)
    _cb(
        f"Datos OHLCV listos: {len(ohlcv_cache)}/{total} tickers. "
        f"Calculando indicadores...",
        0.20,
    )

    # Phase 2: Parallel info fetch + scoring (only needs ticker.info now)
    results = []
    done = 0

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_scan_single_ticker, t, ohlcv_cache.get(t)): t
            for t in tickers
        }
        for future in as_completed(futures, timeout=300):
            done += 1
            if done % 25 == 0 or done == total:
                pct = 0.20 + (done / total) * 0.72
                _cb(f"Analizando: {done}/{total} acciones...", pct)
            try:
                result = future.result()
                if result is not None:
                    results.append(result)
            except Exception:
                continue

    _cb("Procesando resultados...", 0.94)

    results.sort(key=lambda x: x["combined_score"], reverse=True)

    oversold_quality = [
        r for r in results
        if r["is_oversold"] and r["buffett_score"] >= min_buffett_score
    ]
    oversold_quality.sort(key=lambda x: x["combined_score"], reverse=True)

    top_quality = [r for r in results if r["buffett_score"] >= min_buffett_score]

    total_scanned = len(results)
    total_oversold = sum(1 for r in results if r["is_oversold"])
    avg_buffett = np.mean([r["buffett_score"] for r in results]) if results else 0
    avg_wr = np.mean([r["williams_r"] for r in results]) if results else -50

    stats = {
        "total_sp500": total,
        "total_scanned": total_scanned,
        "total_oversold": total_oversold,
        "oversold_quality_count": len(oversold_quality),
        "top_quality_count": len(top_quality),
        "avg_buffett_score": round(avg_buffett, 1),
        "avg_williams_r": round(avg_wr, 1),
    }

    _cb("Screener completado.", 1.0)

    return {
        "all_results": results,
        "oversold_quality": oversold_quality,
        "top_quality": top_quality,
        "stats": stats,
    }
