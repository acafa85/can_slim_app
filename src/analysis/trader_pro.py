"""
Trader Pro Analysis — metodologías directas del libro "Investing for Programmers" (Manning).

Módulos:
  • SMA Crossover Backtest — barrido de 190 combinaciones de parámetros (ch11)
  • Ichimoku Cloud         — análisis técnico japonés avanzado (ch10)
  • Analyst Breakdown      — distribución de recomendaciones + objetivos de precio (ch02)
  • Dividend Deep Dive     — CAGR, frecuencia, historial (ch05)
  • ESG Scoring            — medioambiental / social / gobernanza (ch02)
  • Key Financial Ratios   — cobertura de intereses, rotación de activos, PEG, P/B, P/S (ch02)

All yfinance calls go through src.cache.yf_cache.
"""

import logging
import numpy as np
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.cache import tiingo_adapter as yf_cache

logger = logging.getLogger(__name__)


# ─── SMA Backtesting  (ch11) ─────────────────────────────────────────────────

def _run_sma_backtest(ticker: str) -> dict:
    """Barrido de parámetros SMA Crossover (190 combinaciones, 10 años de datos).

    Uses a dedicated 10-year history fetch (not in standard 2y cache).
    """
    try:
        # 10-year history from Tiingo adapter
        df = yf_cache.get_price_history(ticker, "10y")
        if df is None or df.empty or len(df) < 100:
            return {"error": "Datos insuficientes para backtest (se requieren ≥100 días)"}

        close = df["Close"].values.astype(float)
        n = len(close)
        start_price = close[0]
        end_price = close[-1]
        shares = max(1, int(1000 / start_price))
        buy_hold_gain = round((end_price - start_price) * shares, 2)

        # Pre-calcular los 20 SMAs usando convolución numpy
        periods = list(range(10, 210, 10))
        smas: dict[int, np.ndarray] = {}
        for p in periods:
            kernel = np.ones(p) / p
            conv = np.convolve(close, kernel, mode="full")[:n]
            arr = np.where(np.arange(n) >= p - 1, conv, np.nan)
            smas[p] = arr

        results = []
        for lower in periods:
            lo = smas[lower]
            for upper in periods:
                if upper <= lower:
                    continue
                hi = smas[upper]
                valid_mask = ~(np.isnan(lo) | np.isnan(hi))
                lo_v = lo[valid_mask]
                hi_v = hi[valid_mask]
                close_v = close[valid_mask]

                signal = (lo_v > hi_v).astype(np.int8)
                changes = np.empty_like(signal)
                changes[0] = 0
                changes[1:] = np.diff(signal)

                buy_idx = np.where(changes == 1)[0]
                sell_idx = np.where(changes == -1)[0]

                cash = 0.0
                bi = si = 0
                while bi < len(buy_idx):
                    b = buy_idx[bi]
                    while si < len(sell_idx) and sell_idx[si] <= b:
                        si += 1
                    if si < len(sell_idx):
                        s = sell_idx[si]
                        cash -= close_v[b] * shares
                        cash += close_v[s] * shares
                        si += 1
                    else:
                        cash -= close_v[b] * shares
                        cash += close_v[-1] * shares
                    bi += 1

                results.append({"lower": int(lower), "upper": int(upper), "gain": round(cash, 2)})

        results.sort(key=lambda x: x["gain"], reverse=True)
        return {
            "best_params": results[:10],
            "worst_params": results[-5:],
            "buy_hold_gain": buy_hold_gain,
            "shares": shares,
            "start_price": round(start_price, 2),
            "end_price": round(end_price, 2),
            "start_date": start_dt.strftime("%Y-%m-%d"),
            "end_date": end_dt.strftime("%Y-%m-%d"),
            "total_combinations": len(results),
        }
    except Exception as e:
        logger.warning("SMA backtest failed for %s: %s", ticker, e)
        return {"error": str(e)}


# ─── Ichimoku Cloud  (ch10) ──────────────────────────────────────────────────

def _compute_ichimoku(ticker: str) -> dict:
    """Calcula las 5 líneas Ichimoku. Uses shared 2y price history cache."""
    try:
        df = yf_cache.get_price_history(ticker, "2y")
        if df is None or df.empty or len(df) < 60:
            return {"error": "Datos insuficientes para Ichimoku (se requieren ≥60 días)"}

        df = df.dropna().copy()
        df["Tenkan"] = (df["Close"].rolling(9).max() + df["Close"].rolling(9).min()) / 2
        df["Kijun"] = (df["Close"].rolling(26).max() + df["Close"].rolling(26).min()) / 2
        df["Senkou_A"] = ((df["Tenkan"] + df["Kijun"]) / 2).shift(26)
        df["Senkou_B"] = ((df["Close"].rolling(52).max() + df["Close"].rolling(52).min()) / 2).shift(26)
        df["Chikou"] = df["Close"].shift(-26)

        chart = df.tail(180).copy()
        chart.index = pd.to_datetime(chart.index)

        def _s(col):
            return [round(v, 4) if pd.notna(v) else None for v in chart[col].values]

        last = chart.iloc[-1]
        price = float(last["Close"])
        sen_a = last["Senkou_A"]
        sen_b = last["Senkou_B"]
        tenkan = last["Tenkan"]
        kijun = last["Kijun"]

        if pd.notna(sen_a) and pd.notna(sen_b):
            cloud_top = max(sen_a, sen_b)
            cloud_bot = min(sen_a, sen_b)
            if price > cloud_top:
                cloud_signal = "ALCISTA — precio sobre la nube"
            elif price < cloud_bot:
                cloud_signal = "BAJISTA — precio bajo la nube"
            else:
                cloud_signal = "NEUTRAL — precio dentro de la nube"
        else:
            cloud_signal = "Sin datos suficientes"

        tk_signal = (
            "ALCISTA" if pd.notna(tenkan) and pd.notna(kijun) and tenkan > kijun
            else "BAJISTA" if pd.notna(tenkan) and pd.notna(kijun)
            else "N/A"
        )

        cloud_color = (
            "verde (bullish)" if pd.notna(sen_a) and pd.notna(sen_b) and sen_a > sen_b
            else "rojo (bearish)"
        )

        return {
            "dates": [str(d)[:10] for d in chart.index],
            "close": _s("Close"),
            "tenkan": _s("Tenkan"),
            "kijun": _s("Kijun"),
            "senkou_a": _s("Senkou_A"),
            "senkou_b": _s("Senkou_B"),
            "chikou": _s("Chikou"),
            "cloud_signal": cloud_signal,
            "tenkan_kijun_signal": tk_signal,
            "cloud_color": cloud_color,
            "price": round(price, 4),
            "tenkan_val": round(float(tenkan), 4) if pd.notna(tenkan) else None,
            "kijun_val": round(float(kijun), 4) if pd.notna(kijun) else None,
        }
    except Exception as e:
        logger.warning("Ichimoku failed for %s: %s", ticker, e)
        return {"error": str(e)}


# ─── Analyst Breakdown  (ch02) ───────────────────────────────────────────────

def _fetch_analyst_data(ticker: str) -> dict:
    """Distribución de recomendaciones + objetivos de precio. Uses shared cache."""
    try:
        info = yf_cache.get_ticker_info(ticker)
        result = {
            "strong_buy": 0, "buy": 0, "hold": 0, "sell": 0, "strong_sell": 0,
            "total": 0,
            "consensus": (info.get("recommendationKey") or "N/A").upper(),
            "target_high": float(info.get("targetHighPrice", 0) or 0),
            "target_low": float(info.get("targetLowPrice", 0) or 0),
            "target_mean": float(info.get("targetMeanPrice", 0) or 0),
            "target_median": float(info.get("targetMedianPrice", 0) or 0),
            "current_price": float(info.get("currentPrice") or info.get("regularMarketPrice") or 0),
            "n_analysts": int(info.get("numberOfAnalystOpinions", 0) or 0),
        }
        try:
            rec_df = yf_cache.get_recommendations_summary(ticker)
            if rec_df is not None and not rec_df.empty:
                r = rec_df.iloc[0]
                result["strong_buy"] = int(r.get("strongBuy", 0) or 0)
                result["buy"] = int(r.get("buy", 0) or 0)
                result["hold"] = int(r.get("hold", 0) or 0)
                result["sell"] = int(r.get("sell", 0) or 0)
                result["strong_sell"] = int(r.get("strongSell", 0) or 0)
                result["total"] = (
                    result["strong_buy"] + result["buy"] + result["hold"]
                    + result["sell"] + result["strong_sell"]
                )
        except Exception:
            pass

        cp, tm = result["current_price"], result["target_mean"]
        result["upside_to_mean"] = round((tm - cp) / cp, 4) if cp and tm else 0.0
        return result
    except Exception as e:
        logger.warning("Analyst data failed for %s: %s", ticker, e)
        return {"error": str(e)}


# ─── Dividend Deep Dive  (ch05) ──────────────────────────────────────────────

def _fetch_dividend_data(ticker: str) -> dict:
    """Historial de dividendos, CAGR y frecuencia. Uses shared cache."""
    try:
        info = yf_cache.get_ticker_info(ticker)
        dividends = yf_cache.get_dividends(ticker)
        div_yield = float(info.get("dividendYield", 0) or 0)
        div_rate = float(info.get("dividendRate", 0) or 0)
        payout_ratio = float(info.get("payoutRatio", 0) or 0)

        if dividends is None or dividends.empty:
            return {
                "has_dividends": False, "yield": div_yield,
                "payout_ratio": payout_ratio, "dividend_rate": div_rate,
                "cagr": None, "payout_frequency": "N/A", "history": [],
            }

        by_year = dividends.resample("YE").sum()
        cagr = None
        if len(by_year) > 1:
            first_y = float(by_year.iloc[0])
            last_y = float(by_year.iloc[-1])
            n_y = by_year.index[-1].year - by_year.index[0].year
            if first_y > 0 and n_y > 0:
                cagr = round(((last_y / first_y) ** (1 / n_y)) - 1, 4)

        avg_per_year = float(dividends.resample("YE").count().mean())
        freq = (
            "Trimestral" if avg_per_year > 3.5
            else "Semi-Anual" if avg_per_year > 1.5
            else "Anual" if avg_per_year > 0.5
            else "Irregular"
        )

        history = [
            {"date": str(ts)[:10], "amount": round(float(v), 4)}
            for ts, v in dividends.tail(24).items()
        ]

        return {
            "has_dividends": True,
            "yield": div_yield,
            "payout_ratio": payout_ratio,
            "dividend_rate": div_rate,
            "cagr": cagr,
            "payout_frequency": freq,
            "history": history,
            "last_dividend": history[-1]["amount"] if history else 0,
            "last_dividend_date": history[-1]["date"] if history else "",
        }
    except Exception as e:
        logger.warning("Dividend data failed for %s: %s", ticker, e)
        return {"has_dividends": False, "error": str(e)}


# ─── ESG Scoring  (ch02) ─────────────────────────────────────────────────────

def _fetch_esg_data(ticker: str) -> dict:
    """ESG sustainability scores. Uses shared cache."""
    try:
        esg = yf_cache.get_sustainability(ticker)
        if esg is None or esg.empty:
            return {"available": False}

        row = esg.T.iloc[0] if hasattr(esg, "T") and not esg.T.empty else {}

        def _v(key):
            try:
                v = row.get(key)
                return float(v) if v is not None and str(v) not in ("nan", "None", "") else None
            except Exception:
                return None

        return {
            "available": True,
            "total_esg": _v("totalEsg"),
            "environment": _v("environmentScore"),
            "social": _v("socialScore"),
            "governance": _v("governanceScore"),
            "controversy_level": _v("highestControversy"),
            "esg_performance": str(row.get("esgPerformance", "")) if hasattr(row, "get") else None,
        }
    except Exception as e:
        logger.warning("ESG data failed for %s: %s", ticker, e)
        return {"available": False, "error": str(e)}


# ─── Key Financial Ratios  (ch02) ────────────────────────────────────────────

def _fetch_key_ratios(ticker: str) -> dict:
    """Ratios financieros avanzados. Uses shared cache for info and statements."""
    try:
        info = yf_cache.get_ticker_info(ticker)

        def _f(key):
            v = info.get(key)
            try:
                return float(v) if v is not None else None
            except Exception:
                return None

        result = {
            "quick_ratio": _f("quickRatio"),
            "current_ratio": _f("currentRatio"),
            "peg_ratio": _f("trailingPegRatio") or _f("pegRatio"),
            "price_to_book": _f("priceToBook"),
            "price_to_sales": _f("priceToSalesTrailing12Months"),
            "ev_to_ebitda": _f("enterpriseToEbitda"),
            "ev_to_revenue": _f("enterpriseToRevenue"),
            "gross_margin": _f("grossMargins"),
            "operating_margin": _f("operatingMargins"),
            "net_margin": _f("profitMargins"),
            "roe": _f("returnOnEquity"),
            "roa": _f("returnOnAssets"),
            "revenue_growth_yoy": _f("revenueGrowth"),
            "earnings_growth_yoy": _f("earningsGrowth"),
            "interest_coverage": None,
            "asset_turnover": None,
        }

        # Interest Coverage from cached quarterly financials
        try:
            fin = yf_cache.get_quarterly_financials(ticker)
            if fin is not None and not fin.empty:
                col = fin.columns[0]
                ebit = next(
                    (float(fin.loc[nm, col]) for nm in ("EBIT", "Operating Income")
                     if nm in fin.index and pd.notna(fin.loc[nm, col])),
                    None,
                )
                interest = next(
                    (abs(float(fin.loc[nm, col])) for nm in ("Interest Expense", "Net Interest Income")
                     if nm in fin.index and pd.notna(fin.loc[nm, col])),
                    None,
                )
                if ebit is not None and interest and interest > 0:
                    result["interest_coverage"] = round(ebit / interest, 2)
        except Exception:
            pass

        # Asset Turnover from cached statements
        try:
            fin = yf_cache.get_quarterly_financials(ticker)
            bs = yf_cache.get_balance_sheet(ticker)
            if fin is not None and not fin.empty and bs is not None and not bs.empty:
                col_f, col_b = fin.columns[0], bs.columns[0]
                rev = next(
                    (float(fin.loc[nm, col_f]) for nm in ("Total Revenue", "Revenue")
                     if nm in fin.index and pd.notna(fin.loc[nm, col_f])),
                    None,
                )
                assets = next(
                    (float(bs.loc[nm, col_b]) for nm in ("Total Assets",)
                     if nm in bs.index and pd.notna(bs.loc[nm, col_b])),
                    None,
                )
                if rev and assets and assets > 0:
                    result["asset_turnover"] = round(rev / assets, 4)
        except Exception:
            pass

        return result
    except Exception as e:
        logger.warning("Key ratios failed for %s: %s", ticker, e)
        return {"error": str(e)}


# ─── Main Entry Point ────────────────────────────────────────────────────────

def compute_trader_pro(ticker: str) -> dict:
    """Ejecuta todos los análisis Trader Pro en paralelo y retorna el dict combinado.

    Most sub-analyses now use shared yf_cache, so cache is warm after the
    first data access and subsequent calls within the parallel executor are fast.
    """
    ticker = ticker.strip().upper()
    tasks = {
        "sma_backtest": _run_sma_backtest,
        "ichimoku": _compute_ichimoku,
        "analyst": _fetch_analyst_data,
        "dividend": _fetch_dividend_data,
        "esg": _fetch_esg_data,
        "key_ratios": _fetch_key_ratios,
    }
    result = {"symbol": ticker}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fn, ticker): key for key, fn in tasks.items()}
        for fut in as_completed(futs):
            key = futs[fut]
            try:
                result[key] = fut.result()
            except Exception as e:
                result[key] = {"error": str(e)}
    return result
