"""Pure logic for technical indicators calculation. 
Separated from UI dependencies like Streamlit/Plotly for backend stability.
"""

import numpy as np
import pandas as pd

def compute_indicators_locally(price_data: list[dict]) -> dict:
    """Calcula SMA, EMA, RSI, MACD y Bollinger Bands a partir de precios historicos.

    Retorna dict con misma estructura que AlphaVantageClient.get_technical_bundle().
    """
    df = pd.DataFrame(price_data)

    # Handle adjclose from yfinance
    if "adjclose" in df.columns and "close" not in df.columns:
        df["close"] = df["adjclose"]

    if "close" not in df.columns or "date" not in df.columns or len(df) < 30:
        return {}

    # Robust date parsing (handles both strings and Timestamps)
    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "close"])
    df = df.sort_values("date").reset_index(drop=True)
    close = df["close"].astype(float)
    dates = df["date"].dt.strftime("%Y-%m-%d").tolist()

    bundle = {}

    # SMA
    for period in [20, 50, 200]:
        sma = close.rolling(period, min_periods=1).mean()
        bundle[f"sma_{period}"] = [
            {"date": dates[i], "SMA": float(sma.iloc[i])} for i in range(len(df))
        ]

    # EMA
    for period in [12, 26]:
        ema = close.ewm(span=period, adjust=False).mean()
        bundle[f"ema_{period}"] = [
            {"date": dates[i], "EMA": float(ema.iloc[i])} for i in range(len(df))
        ]

    # RSI (14)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(span=14, adjust=False).mean()
    avg_loss = loss.ewm(span=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.fillna(50)
    bundle["rsi"] = [
        {"date": dates[i], "RSI": float(rsi.iloc[i])} for i in range(len(df))
    ]

    # MACD (12, 26, 9)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_hist = macd_line - signal_line
    bundle["macd"] = [
        {
            "date": dates[i],
            "MACD": float(macd_line.iloc[i]),
            "MACD_Signal": float(signal_line.iloc[i]),
            "MACD_Hist": float(macd_hist.iloc[i]),
        }
        for i in range(len(df))
    ]

    # Bollinger Bands (20, 2)
    sma20 = close.rolling(20, min_periods=1).mean()
    std20 = close.rolling(20, min_periods=1).std().fillna(0)
    bundle["bbands"] = [
        {
            "date": dates[i],
            "upper_band": float(sma20.iloc[i] + 2 * std20.iloc[i]),
            "middle_band": float(sma20.iloc[i]),
            "lower_band": float(sma20.iloc[i] - 2 * std20.iloc[i]),
        }
        for i in range(len(df))
    ]

    return bundle
