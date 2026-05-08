import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from src.api_clients.tiingo_client import TiingoClient
import yfinance as yf
import pandas as pd

logger = logging.getLogger(__name__)

class DividendAnalyzer:
    def __init__(self, tiingo_client: TiingoClient):
        self.client = tiingo_client

    async def get_enhanced_calendar(self, tickers: List[str], start_date: str, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Obtiene el calendario de dividendos usando yfinance (para evitar 403 de Tiingo en Corporate Actions)
        y lo enriquece con métricas institucionales.
        """
        
        # We will use yfinance to get the upcoming dividend data and history.
        def fetch_ticker_data(ticker_symbol):
            try:
                t = yf.Ticker(ticker_symbol)
                info = t.info
                hist = t.dividends
                
                # Format history for _calculate_growth
                history_list = []
                if not hist.empty:
                    # Filter last 6 years
                    cutoff = datetime.now() - timedelta(days=365*6)
                    # Convert index to timezone-naive if it's timezone-aware to avoid errors
                    hist.index = pd.to_datetime(hist.index).tz_localize(None)
                    hist = hist[hist.index >= cutoff]
                    for date, amount in hist.items():
                        history_list.append({
                            "exDate": date.strftime("%Y-%m-%d"),
                            "amount": float(amount)
                        })
                
                growth_metrics = self._calculate_growth(history_list)
                
                ex_timestamp = info.get("exDividendDate")
                ex_date = datetime.fromtimestamp(ex_timestamp).strftime('%Y-%m-%d') if ex_timestamp else None
                
                payment_timestamp = info.get("dividendPayDate")
                payment_date = datetime.fromtimestamp(payment_timestamp).strftime('%Y-%m-%d') if payment_timestamp else "TBA"
                
                # Fetch basic daily fundamentals from Tiingo or use yfinance directly
                # We'll use yfinance since we have info
                payout_ratio = info.get("payoutRatio")
                safety_base = growth_metrics.get("safety_score", 0)
                if payout_ratio is not None:
                    if payout_ratio < 0.6:
                        safety_base += 30
                    elif payout_ratio < 0.8:
                        safety_base += 15
                    elif payout_ratio > 0.95:
                        safety_base -= 25
                        
                div_yield = info.get("dividendYield")
                if div_yield is None:
                    div_yield = info.get("trailingAnnualDividendYield", 0)
                
                # yfinance usually returns percentage directly (e.g. 2.35 for 2.35%), convert to ratio
                if div_yield > 0:
                    div_yield = div_yield / 100 if div_yield > 0.1 else div_yield
                
                div_rate = info.get("dividendRate") or info.get("trailingAnnualDividendRate", 0)
                # Estimate quarterly amount if div_rate is annual
                amount = div_rate / 4 if div_rate else 0
                
                return {
                    "ticker": ticker_symbol.upper(),
                    "name": info.get("shortName", ticker_symbol),
                    "sector": info.get("sector", "N/A"),
                    "industry": info.get("industry", "N/A"),
                    "marketCap": info.get("marketCap"),
                    "peRatio": info.get("trailingPE"),
                    "dividendYield": div_yield,
                    "amount": amount,
                    "exDate": ex_date,
                    "paymentDate": payment_date,
                    "payoutRatio": payout_ratio,
                    "growth_3y": growth_metrics.get("growth_3y"),
                    "growth_5y": growth_metrics.get("growth_5y"),
                    "consistency_years": growth_metrics.get("consistency_years"),
                    "annual_history": growth_metrics.get("annual_history", []),
                    "safety_score": min(max(safety_base, 0), 100),
                    "quality_tier": growth_metrics.get("quality_tier", "N/A"),
                    "image": f"https://static.tiingo.com/img/logos/{ticker_symbol.lower()}.png"
                }
            except Exception as e:
                logger.error(f"Error fetching yfinance data for {ticker_symbol}: {e}")
                return None

        # Fetch in threads since yfinance is blocking
        loop = asyncio.get_event_loop()
        tasks = [loop.run_in_executor(None, fetch_ticker_data, t) for t in tickers]
        results = await asyncio.gather(*tasks)
        
        final_results = []
        for r in results:
            if r and r.get("exDate"):
                final_results.append(r)
                
        # Optional: filter by start_date and end_date if we want to restrict
        # to strictly "upcoming in this window", but since yfinance only gives the *next*
        # ex-date, we might just return them all and sort by exDate.
        return final_results


    def _calculate_growth(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calcula el crecimiento anualizado de dividendos y score de seguridad."""
        if not history:
            return {"consistency_years": 0, "safety_score": 0, "quality_tier": "N/A"}

        # Group by year
        annual_divs = {}
        for h in history:
            date_str = h.get("exDate") or h.get("date")
            if not date_str: continue
            year = date_str.split("-")[0]
            annual_divs[year] = annual_divs.get(year, 0) + h.get("amount", 0)

        years = sorted(annual_divs.keys(), reverse=True)
        
        current_year = datetime.now().year
        last_year = str(current_year - 1)
        
        metrics = {}
        
        # Consistency: count consecutive years with non-zero dividends
        consistency = 0
        for y in range(current_year - 1, current_year - 50, -1):
            if str(y) in annual_divs and annual_divs[str(y)] > 0:
                consistency += 1
            else:
                break
        metrics["consistency_years"] = consistency

        # CAGR Calculation
        def get_cagr(end_val, start_val, n_years):
            if start_val <= 0 or end_val <= 0 or n_years <= 0: return None
            return (pow(end_val / start_val, 1 / n_years) - 1) * 100

        # 3Y Growth
        y3 = str(current_year - 4)
        if last_year in annual_divs and y3 in annual_divs:
            metrics["growth_3y"] = get_cagr(annual_divs[last_year], annual_divs[y3], 3)

        # 5Y Growth
        y5 = str(current_year - 6)
        if last_year in annual_divs and y5 in annual_divs:
            metrics["growth_5y"] = get_cagr(annual_divs[last_year], annual_divs[y5], 5)

        # Annual History (last 6 years) for charts
        history_list = []
        for y in range(current_year - 6, current_year):
            history_list.append({
                "year": str(y),
                "amount": round(annual_divs.get(str(y), 0), 2)
            })
        metrics["annual_history"] = history_list

        # Safety Score (0-100)
        # Based on Consistency (50%), Growth (20%), and Payout Ratio (30% - will be applied in main loop)
        score = min(consistency * 4, 50) # Max 50 points for 12.5+ years of consistency
        if metrics.get("growth_5y", 0) > 0:
            score += min(metrics["growth_5y"], 20) # Max 20 points for 20%+ growth
        
        metrics["safety_score"] = score
        
        # Quality Tier
        if consistency >= 25:
            metrics["quality_tier"] = "Dividend King/Aristocrat"
        elif consistency >= 10:
            metrics["quality_tier"] = "Institutional Core"
        elif consistency >= 5:
            metrics["quality_tier"] = "Rising Star"
        else:
            metrics["quality_tier"] = "Speculative"

        return metrics
