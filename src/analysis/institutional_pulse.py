"""
Institutional Pulse & Catalyst Radar (Tiingo-Only Advanced Edition)
====================================================================
Professional-grade institutional analysis using Tiingo Fundamentals 
and News NLP. Inspired by Gainify and Bloomberg-style terminals.
"""

import logging
from datetime import datetime
import pandas as pd
import numpy as np
from src.api_clients.tiingo_client import TiingoClient
import os

log = logging.getLogger(__name__)

class InstitutionalPulse:
    def __init__(self):
        self.api_key = os.getenv("TIINGO_API", "")
        self.client = TiingoClient(self.api_key)

    def analyze(self, symbol: str) -> dict:
        """
        Performs a deep dive into institutional conviction and catalysts.
        """
        symbol = symbol.upper()
        try:
            # 1. Fetch deep fundamentals
            daily = self.client.get_fundamentals_daily(symbol)
            statements = self.client._fetch_all_statements(symbol)
            news = self.client.get_news(tickers=[symbol], limit=30)

            if not daily or not statements:
                return {"symbol": symbol, "error": "Insufficient fundamental data"}

            # --- A. Institutional Alignment (Buybacks & SBC) ---
            # issrepayEquity: negative means buyback (repurchasing equity)
            # sbcomp: stock based compensation
            cf_annual = self.client._parse_statements(statements, "cash_flow", "annual")
            buyback_activity = "Neutral"
            buyback_yield = 0.0
            sbc_to_revenue = 0.0

            if cf_annual:
                latest_cf = cf_annual[0]
                inc_annual = self.client._parse_statements(statements, "income_statement", "annual")
                latest_inc = inc_annual[0] if inc_annual else {}
                
                # issrepayEquity is usually negative for buybacks in Tiingo
                repay_equity = float(latest_cf.get("issrepayEquity", 0) or 0)
                market_cap = float(daily[-1].get("marketCap", 0) or 1)
                
                if repay_equity < 0:
                    buyback_yield = abs(repay_equity) / market_cap
                    if buyback_yield > 0.03: buyback_activity = "Very Strong (Aggressive Buybacks)"
                    elif buyback_yield > 0.01: buyback_activity = "Strong"
                    else: buyback_activity = "Moderate"
                
                sbc = float(latest_cf.get("sbcomp", 0) or 0)
                revenue = float(latest_inc.get("revenue", 0) or 1)
                sbc_to_revenue = sbc / revenue

            # --- B. Catalyst Radar (News NLP) ---
            catalysts = []
            institutional_mentions = 0
            sentiment_scores = []
            
            keywords = {
                "expansion": ["expansion", "new market", "launch", "opening"],
                "contract": ["contract", "partnership", "agreement", "deal"],
                "innovation": ["fda", "patent", "breakthrough", "r&d", "new product"],
                "institutional": ["vanguard", "blackrock", "fidelity", "hedge fund", "institutional"],
                "analyst": ["price target", "upgrade", "reiterated", "buy rating"]
            }

            for n in news:
                title = n.get("title", "").lower()
                desc = n.get("description", "").lower()
                text = title + " " + desc
                
                # Sentiment (fallback if not provided by Tiingo)
                sent = n.get("sentiment", {}).get("sentimentScore", 0)
                if sent != 0: sentiment_scores.append(sent)

                for cat, keys in keywords.items():
                    if any(k in text for k in keys):
                        catalysts.append({
                            "type": cat,
                            "title": n.get("title"),
                            "date": n.get("publishedDate"),
                            "sentiment": sent
                        })
                        if cat == "institutional":
                            institutional_mentions += 1

            # --- C. Earnings Quality ---
            # Net Income vs Cash Flow from Ops
            latest_inc = self.client._parse_statements(statements, "income_statement", "annual")[0] if statements else {}
            latest_cf = cf_annual[0] if cf_annual else {}
            
            net_income = float(latest_inc.get("netinc", 0) or 0)
            cfo = float(latest_cf.get("ncfo", 0) or 0)
            accrual_ratio = (net_income - cfo) / abs(net_income) if net_income != 0 else 0
            
            earnings_quality = "High" if accrual_ratio < 0 else "Fair"
            if accrual_ratio > 0.2: earnings_quality = "Low (Accruals high)"

            return {
                "symbol": symbol,
                "institutional_conviction": {
                    "buyback_activity": buyback_activity,
                    "buyback_yield_pct": round(buyback_yield * 100, 2),
                    "sbc_to_revenue_pct": round(sbc_to_revenue * 100, 2),
                    "institutional_news_buzz": "High" if institutional_mentions > 3 else "Normal",
                    "mentions_count": institutional_mentions
                },
                "catalyst_radar": catalysts[:10],
                "earnings_quality": {
                    "score": earnings_quality,
                    "accrual_ratio": round(accrual_ratio, 3),
                    "net_income": net_income,
                    "cfo": cfo
                },
                "overall_sentiment": round(sum(sentiment_scores)/len(sentiment_scores), 2) if sentiment_scores else 0.5,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            log.error(f"Pulse analysis failed for {symbol}: {e}")
            return {"symbol": symbol, "error": str(e)}

def analyze_institutional_pulse(symbol: str) -> dict:
    pulse = InstitutionalPulse()
    return pulse.analyze(symbol)
