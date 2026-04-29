"""
Charting Router — Professional OHLCV & Technical Indicators API.

Provides real historical price data and server-side indicator calculations
for the TradingView Lightweight Charts frontend.
"""

import os
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

logger = logging.getLogger(__name__)

router = APIRouter()

def _calc_fibonacci(highs: np.ndarray, lows: np.ndarray) -> Dict[str, float]:
    """Calculate Fibonacci retracement levels for the given range."""
    if len(highs) == 0:
        return {}
    
    max_h = float(np.max(highs))
    min_l = float(np.min(lows))
    diff = max_h - min_l
    
    return {
        "0": round(max_h, 4),
        "23.6": round(max_h - 0.236 * diff, 4),
        "38.2": round(max_h - 0.382 * diff, 4),
        "50.0": round(max_h - 0.5 * diff, 4),
        "61.8": round(max_h - 0.618 * diff, 4),
        "78.6": round(max_h - 0.786 * diff, 4),
        "100": round(min_l, 4),
    }

# ─── In-memory cache ───────────────────────────────────────────────────────────
_cache: Dict[str, Any] = {}
CACHE_TTL = timedelta(minutes=5)


def _cache_key(ticker: str, period: str, interval: str) -> str:
    return f"{ticker}:{period}:{interval}"


def _get_cached(key: str) -> Optional[Any]:
    entry = _cache.get(key)
    if entry and (datetime.now() - entry["ts"]) < CACHE_TTL:
        return entry["data"]
    return None


def _set_cached(key: str, data: Any) -> None:
    _cache[key] = {"data": data, "ts": datetime.now()}


# ─── Tiingo data fetcher ─────────────────────────────────────────────────────
def _fetch_ohlcv(ticker: str, period: str = "6mo", interval: str = "1d") -> List[Dict[str, Any]]:
    """Fetch OHLCV data from Tiingo and return as list of dicts."""
    import os
    from src.api_clients.tiingo_client import TiingoClient

    key = os.getenv("TIINGO_API", "")
    if not key:
        return []

    client = TiingoClient(key)
    # Map period to start_date
    from datetime import datetime, timedelta
    end = datetime.now()
    if period == "1d":
        start = end - timedelta(days=1)
    elif period == "5d":
        start = end - timedelta(days=5)
    elif period == "1mo":
        start = end - timedelta(days=30)
    elif period == "3mo":
        start = end - timedelta(days=90)
    elif period == "6mo":
        start = end - timedelta(days=180)
    elif period == "1y":
        start = end - timedelta(days=365)
    elif period == "2y":
        start = end - timedelta(days=730)
    elif period == "5y":
        start = end - timedelta(days=1825)
    else:
        start = end - timedelta(days=180)

    freq = "daily"
    if interval in ("1m", "2m", "5m", "15m", "30m", "60m", "1h"):
        freq = interval  # Tiingo supports these for paid plans

    prices = client.get_eod_prices(
        ticker,
        start_date=start.strftime("%Y-%m-%d"),
        end_date=end.strftime("%Y-%m-%d"),
        freq=freq,
    )
    client.close()

    result = []
    for row in prices:
        ts = row.get("date", "")
        if "T" in ts:
            ts = ts.split("T")[0]
        result.append({
            "time": ts,
            "open": round(float(row.get("open", 0)), 4),
            "high": round(float(row.get("high", 0)), 4),
            "low": round(float(row.get("low", 0)), 4),
            "close": round(float(row.get("close", 0)), 4),
            "volume": int(row.get("volume", 0)),
        })
    return result


# ─── Technical Indicator Calculations ──────────────────────────────────────────
def _calc_sma(closes: np.ndarray, period: int) -> List[Optional[float]]:
    result = [None] * len(closes)
    for i in range(period - 1, len(closes)):
        result[i] = round(float(np.mean(closes[i - period + 1:i + 1])), 4)
    return result


def _calc_ema(closes: np.ndarray, period: int) -> List[Optional[float]]:
    result = [None] * len(closes)
    multiplier = 2 / (period + 1)
    ema = float(closes[0])
    for i in range(len(closes)):
        ema = (float(closes[i]) - ema) * multiplier + ema
        if i >= period - 1:
            result[i] = round(ema, 4)
    return result


def _calc_bollinger(closes: np.ndarray, period: int = 20, std_dev: float = 2.0):
    upper = [None] * len(closes)
    lower = [None] * len(closes)
    middle = [None] * len(closes)
    for i in range(period - 1, len(closes)):
        window = closes[i - period + 1:i + 1]
        mean = float(np.mean(window))
        sd = float(np.std(window))
        middle[i] = round(mean, 4)
        upper[i] = round(mean + std_dev * sd, 4)
        lower[i] = round(mean - std_dev * sd, 4)
    return {"upper": upper, "middle": middle, "lower": lower}


def _calc_rsi(closes: np.ndarray, period: int = 14) -> List[Optional[float]]:
    result = [None] * len(closes)
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)

    if len(gains) < period:
        return result

    avg_gain = float(np.mean(gains[:period]))
    avg_loss = float(np.mean(losses[:period]))

    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + float(gains[i])) / period
        avg_loss = (avg_loss * (period - 1) + float(losses[i])) / period
        rs = avg_gain / avg_loss if avg_loss != 0 else 100
        result[i + 1] = round(100 - 100 / (1 + rs), 2)

    # Fill the first RSI value
    if avg_loss != 0:
        rs = float(np.mean(gains[:period])) / float(np.mean(losses[:period]))
        result[period] = round(100 - 100 / (1 + rs), 2)

    return result


def _calc_macd(closes: np.ndarray, fast: int = 12, slow: int = 26, signal_period: int = 9):
    ema_fast = _calc_ema(closes, fast)
    ema_slow = _calc_ema(closes, slow)

    macd_line = [None] * len(closes)
    for i in range(len(closes)):
        if ema_fast[i] is not None and ema_slow[i] is not None:
            macd_line[i] = round(ema_fast[i] - ema_slow[i], 4)

    # Signal line (EMA of MACD)
    valid_macd = [(i, v) for i, v in enumerate(macd_line) if v is not None]
    signal = [None] * len(closes)
    histogram = [None] * len(closes)

    if len(valid_macd) >= signal_period:
        macd_vals = np.array([v for _, v in valid_macd])
        sig = _calc_ema(macd_vals, signal_period)
        for j, (orig_idx, _) in enumerate(valid_macd):
            if sig[j] is not None:
                signal[orig_idx] = sig[j]
                histogram[orig_idx] = round(macd_line[orig_idx] - sig[j], 4)

    return {"macd": macd_line, "signal": signal, "histogram": histogram}


def _calc_stochastic(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray,
                      k_period: int = 14, d_period: int = 3):
    k_values = [None] * len(closes)
    d_values = [None] * len(closes)

    for i in range(k_period - 1, len(closes)):
        highest = float(np.max(highs[i - k_period + 1:i + 1]))
        lowest = float(np.min(lows[i - k_period + 1:i + 1]))
        if highest != lowest:
            k_values[i] = round(((float(closes[i]) - lowest) / (highest - lowest)) * 100, 2)
        else:
            k_values[i] = 50.0

    # %D is SMA of %K
    for i in range(len(k_values)):
        if i >= k_period - 1 + d_period - 1:
            window = [v for v in k_values[i - d_period + 1:i + 1] if v is not None]
            if window:
                d_values[i] = round(float(np.mean(window)), 2)

    return {"k": k_values, "d": d_values}


def _calc_ichimoku(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray):
    n = len(closes)
    tenkan = [None] * n  # Conversion Line (9)
    kijun = [None] * n   # Base Line (26)
    senkou_a = [None] * (n + 26)  # Leading Span A
    senkou_b = [None] * (n + 26)  # Leading Span B
    chikou = [None] * n  # Lagging Span

    for i in range(8, n):
        h = float(np.max(highs[i - 8:i + 1]))
        l = float(np.min(lows[i - 8:i + 1]))
        tenkan[i] = round((h + l) / 2, 4)

    for i in range(25, n):
        h = float(np.max(highs[i - 25:i + 1]))
        l = float(np.min(lows[i - 25:i + 1]))
        kijun[i] = round((h + l) / 2, 4)

    for i in range(25, n):
        if tenkan[i] is not None and kijun[i] is not None:
            senkou_a[i + 26] = round((tenkan[i] + kijun[i]) / 2, 4)

    for i in range(51, n):
        h = float(np.max(highs[i - 51:i + 1]))
        l = float(np.min(lows[i - 51:i + 1]))
        senkou_b[i + 26] = round((h + l) / 2, 4)

    for i in range(26, n):
        chikou[i - 26] = round(float(closes[i]), 4)

    return {
        "tenkan": tenkan[:n],
        "kijun": kijun[:n],
        "senkou_a": senkou_a[:n],
        "senkou_b": senkou_b[:n],
        "chikou": chikou[:n],
    }


def _calc_atr(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14):
    result = [None] * len(closes)
    tr = []
    for i in range(len(closes)):
        if i == 0:
            tr.append(float(highs[i] - lows[i]))
        else:
            tr.append(max(
                float(highs[i] - lows[i]),
                abs(float(highs[i] - closes[i - 1])),
                abs(float(lows[i] - closes[i - 1]))
            ))

    for i in range(period - 1, len(tr)):
        if i == period - 1:
            result[i] = round(float(np.mean(tr[:period])), 4)
        else:
            result[i] = round((result[i - 1] * (period - 1) + tr[i]) / period, 4)

    return result


def _calc_obv(closes: np.ndarray, volumes: np.ndarray):
    result = [0.0]
    for i in range(1, len(closes)):
        if closes[i] > closes[i - 1]:
            result.append(result[-1] + float(volumes[i]))
        elif closes[i] < closes[i - 1]:
            result.append(result[-1] - float(volumes[i]))
        else:
            result.append(result[-1])
    return [round(v, 0) for v in result]


def _calc_vwap(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, volumes: np.ndarray):
    typical = (highs + lows + closes) / 3
    cum_tp_vol = np.cumsum(typical * volumes)
    cum_vol = np.cumsum(volumes)
    vwap = np.where(cum_vol != 0, cum_tp_vol / cum_vol, 0)
    return [round(float(v), 4) for v in vwap]


def _calc_rs_line(closes: np.ndarray, benchmark_closes: np.ndarray) -> List[Optional[float]]:
    """Calculate Relative Strength Line (Stock / Benchmark)."""
    n = min(len(closes), len(benchmark_closes))
    result = [None] * len(closes)
    
    # Align from the end
    for i in range(1, n + 1):
        idx = len(closes) - i
        b_idx = len(benchmark_closes) - i
        if benchmark_closes[b_idx] != 0:
            result[idx] = round((float(closes[idx]) / float(benchmark_closes[b_idx])) * 100, 4)
    return result


def _analyze_stage(closes: np.ndarray, sma200: List[Optional[float]]) -> List[Optional[int]]:
    """Simple Stage Analysis based on Stan Weinstein's 4 Stages."""
    stages = [None] * len(closes)
    for i in range(200, len(closes)):
        price = float(closes[i])
        ma200 = sma200[i]
        if ma200 is None:
            continue
            
        prev_ma200 = sma200[i-1]
        ma_slope = ma200 - (prev_ma200 if prev_ma200 is not None else ma200)
        
        if price > ma200 and ma_slope > 0:
            stages[i] = 2  # Advancing
        elif price < ma200 and ma_slope < 0:
            stages[i] = 4  # Declining
        elif price > ma200 and ma_slope <= 0:
            stages[i] = 3  # Topping
        else:
            stages[i] = 1  # Basing
    return stages


def _compute_all_indicators(ohlcv: List[Dict], benchmark_ohlcv: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """Compute all technical indicators from OHLCV data."""
    if not ohlcv or len(ohlcv) < 2:
        return {}

    opens = np.array([d["open"] for d in ohlcv], dtype=float)
    highs = np.array([d["high"] for d in ohlcv], dtype=float)
    lows = np.array([d["low"] for d in ohlcv], dtype=float)
    closes = np.array([d["close"] for d in ohlcv], dtype=float)
    volumes = np.array([d["volume"] for d in ohlcv], dtype=float)
    times = [d["time"] for d in ohlcv]

    result = {"times": times}

    # Moving Averages
    result["sma20"] = _calc_sma(closes, 20)
    result["sma50"] = _calc_sma(closes, 50)
    result["sma200"] = _calc_sma(closes, 200)
    result["ema12"] = _calc_ema(closes, 12)
    result["ema26"] = _calc_ema(closes, 26)

    # Bollinger Bands
    bb = _calc_bollinger(closes, 20, 2.0)
    result["bb_upper"] = bb["upper"]
    result["bb_middle"] = bb["middle"]
    result["bb_lower"] = bb["lower"]

    # RSI
    result["rsi"] = _calc_rsi(closes, 14)

    # MACD
    macd = _calc_macd(closes, 12, 26, 9)
    result["macd_line"] = macd["macd"]
    result["macd_signal"] = macd["signal"]
    result["macd_histogram"] = macd["histogram"]

    # Stochastic
    stoch = _calc_stochastic(highs, lows, closes, 14, 3)
    result["stoch_k"] = stoch["k"]
    result["stoch_d"] = stoch["d"]

    # Ichimoku
    ichimoku = _calc_ichimoku(highs, lows, closes)
    result["ichimoku_tenkan"] = ichimoku["tenkan"]
    result["ichimoku_kijun"] = ichimoku["kijun"]
    result["ichimoku_senkou_a"] = ichimoku["senkou_a"]
    result["ichimoku_senkou_b"] = ichimoku["senkou_b"]
    result["ichimoku_chikou"] = ichimoku["chikou"]

    # ATR
    result["atr"] = _calc_atr(highs, lows, closes, 14)

    # OBV
    result["obv"] = _calc_obv(closes, volumes)

    # VWAP
    result["vwap"] = _calc_vwap(highs, lows, closes, volumes)

    # Fibonacci
    result["fibonacci"] = _calc_fibonacci(highs, lows)

    # RS Line (Relative Strength vs Benchmark)
    if benchmark_ohlcv:
        b_closes = np.array([d["close"] for d in benchmark_ohlcv], dtype=float)
        result["rs_line"] = _calc_rs_line(closes, b_closes)
    else:
        result["rs_line"] = [None] * len(closes)

    # Stage Analysis
    result["stage"] = _analyze_stage(closes, result["sma200"])

    return result


# ─── API Endpoints ─────────────────────────────────────────────────────────────

@router.get("/history/{ticker}")
async def get_chart_history(
    ticker: str,
    period: str = Query(default="6mo", description="1d,5d,1mo,3mo,6mo,1y,2y,5y,max"),
    interval: str = Query(default="1d", description="1m,5m,15m,1h,1d,1wk,1mo"),
):
    """Get historical OHLCV data for charting."""
    ticker = ticker.upper()

    valid_periods = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "max"}
    valid_intervals = {"1m", "2m", "5m", "15m", "30m", "60m", "1h", "1d", "5d", "1wk", "1mo"}

    if period not in valid_periods:
        raise HTTPException(status_code=400, detail=f"Invalid period. Use: {valid_periods}")
    if interval not in valid_intervals:
        raise HTTPException(status_code=400, detail=f"Invalid interval. Use: {valid_intervals}")

    key = _cache_key(ticker, period, interval)
    cached = _get_cached(key)
    if cached:
        return cached

    try:
        ohlcv = await run_in_threadpool(_fetch_ohlcv, ticker, period, interval)
    except Exception as e:
        logger.error(f"Error fetching OHLCV for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch data for {ticker}")

    if not ohlcv:
        raise HTTPException(status_code=404, detail=f"No data found for {ticker}")

    response = {
        "ticker": ticker,
        "period": period,
        "interval": interval,
        "count": len(ohlcv),
        "data": ohlcv,
    }

    _set_cached(key, response)
    return response


@router.get("/indicators/{ticker}")
async def get_chart_indicators(
    ticker: str,
    period: str = Query(default="6mo"),
    interval: str = Query(default="1d"),
):
    """Get pre-computed technical indicators for a ticker."""
    ticker = ticker.upper()
    ind_key = f"ind:{_cache_key(ticker, period, interval)}"

    cached = _get_cached(ind_key)
    if cached:
        return cached

    # First get OHLCV data
    ohlcv_key = _cache_key(ticker, period, interval)
    ohlcv_cached = _get_cached(ohlcv_key)

    if ohlcv_cached:
        ohlcv = ohlcv_cached["data"]
    else:
        try:
            ohlcv = await run_in_threadpool(_fetch_ohlcv, ticker, period, interval)
        except Exception as e:
            logger.error(f"Error fetching OHLCV for indicators {ticker}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch data for {ticker}")

        if not ohlcv:
            raise HTTPException(status_code=404, detail=f"No data found for {ticker}")

    # Fetch SPY for RS Line
    benchmark_ohlcv = None
    if ticker != "SPY":
        benchmark_key = _cache_key("SPY", period, interval)
        benchmark_cached = _get_cached(benchmark_key)
        if benchmark_cached:
            benchmark_ohlcv = benchmark_cached["data"]
        else:
            try:
                benchmark_ohlcv = await run_in_threadpool(_fetch_ohlcv, "SPY", period, interval)
                if benchmark_ohlcv:
                    _set_cached(benchmark_key, {"ticker": "SPY", "period": period, "interval": interval, "data": benchmark_ohlcv, "count": len(benchmark_ohlcv)})
            except:
                logger.warning("Could not fetch benchmark data for RS Line")

    try:
        indicators = await run_in_threadpool(_compute_all_indicators, ohlcv, benchmark_ohlcv)
    except Exception as e:
        logger.error(f"Error computing indicators for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to compute indicators")

    response = {
        "ticker": ticker,
        "period": period,
        "interval": interval,
        "indicators": indicators,
    }

    _set_cached(ind_key, response)
    return response
