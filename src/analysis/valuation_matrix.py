"""
Valuation Matrix (Historical Multi-Horizon Deep Dive)
=====================================================
Calculates historical valuation bands (P/E, P/S) to determine 
if an asset is trading at a premium or discount vs its own history.
"""

import logging
import numpy as np
import pandas as pd
from src.api_clients.tiingo_client import TiingoClient
import os

log = logging.getLogger(__name__)

class ValuationMatrix:
    def __init__(self):
        self.api_key = os.getenv("TIINGO_API", "")
        self.client = TiingoClient(self.api_key)

    def compute(self, symbol: str) -> dict:
        symbol = symbol.upper()
        try:
            daily = self.client.get_fundamentals_daily(symbol)
            if not daily:
                return {"symbol": symbol, "error": "No historical fundamentals"}

            # Convert to DataFrame for easier math
            df = pd.DataFrame(daily)
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')

            # Metrics to analyze
            metrics = ['peRatio', 'psRatio', 'pbRatio', 'enterpriseValue']
            results = {}

            for m in metrics:
                if m not in df.columns or df[m].isnull().all():
                    continue
                
                valid_series = df[m].replace([np.inf, -np.inf], np.nan).dropna()
                if valid_series.empty: continue

                current = float(valid_series.iloc[-1])
                mean_1y = float(valid_series.tail(252).mean())
                mean_3y = float(valid_series.tail(756).mean())
                
                std = float(valid_series.tail(756).std())
                z_score = (current - mean_3y) / std if std != 0 else 0

                # Rating
                if z_score < -1.5: rating = "Significantly Undervalued"
                elif z_score < -0.5: rating = "Undervalued"
                elif z_score > 1.5: rating = "Significantly Overvalued"
                elif z_score > 0.5: rating = "Overvalued"
                else: rating = "Fair Value"

                results[m] = {
                    "current": round(current, 2),
                    "mean_1y": round(mean_1y, 2),
                    "mean_3y": round(mean_3y, 2),
                    "z_score": round(z_score, 2),
                    "rating": rating
                }

            # PEG Ratio (Historical)
            peg = df['trailingPEG1Y'].iloc[-1] if 'trailingPEG1Y' in df.columns else None

            return {
                "symbol": symbol,
                "matrix": results,
                "peg_ratio": round(float(peg), 2) if peg is not None else "N/A",
                "valuation_verdict": results.get('peRatio', {}).get('rating', 'Neutral')
            }
        except Exception as e:
            log.error(f"Valuation matrix failed for {symbol}: {e}")
            return {"symbol": symbol, "error": str(e)}

def compute_valuation_matrix(symbol: str) -> dict:
    vm = ValuationMatrix()
    return vm.compute(symbol)
