import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)

class DividendAnalyzer:
    def __init__(self, tiingo_client: TiingoClient):
        self.client = tiingo_client

    async def get_enhanced_calendar(self, tickers: List[str], start_date: str, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Obtiene el calendario de dividendos y lo enriquece con métricas institucionales:
        - Yield (TTM)
        - Payout Ratio
        - 3Y/5Y Dividend Growth
        - Dividend Consistency (consecutive years)
        """
        # 1. Fetch raw dividends from corporate actions
        raw_divs = await asyncio.to_thread(self.client.get_dividends_corporate_actions, tickers, start_date, end_date)
        
        if not raw_divs:
            return []

        # 2. Group by ticker to perform batch enrichment
        ticker_list = list(set([d["ticker"] for d in raw_divs]))
        
        # 3. Fetch metadata and daily metrics in parallel
        enrichment_data = {}
        
        async def fetch_ticker_data(ticker):
            try:
                meta = await asyncio.to_thread(self.client.get_metadata, ticker)
                daily = await asyncio.to_thread(self.client.get_fundamentals_daily_latest, ticker)
                
                # Fetch 5Y dividend history to calculate growth
                history_start = (datetime.now() - timedelta(days=365 * 6)).strftime("%Y-%m-%d")
                history = await asyncio.to_thread(self.client.get_dividends_corporate_actions, [ticker], history_start)
                
                growth_metrics = self._calculate_growth(history)
                
                return ticker, {
                    "name": meta.get("name", ticker),
                    "sector": meta.get("sector", "N/A"),
                    "industry": meta.get("industry", "N/A"),
                    "marketCap": daily.get("marketCap"),
                    "peRatio": daily.get("peRatio"),
                    "dividendYield": daily.get("dividendYield"),
                    "payoutRatio": daily.get("payoutRatio"), # If available in daily metrics
                    "growth_3y": growth_metrics.get("growth_3y"),
                    "growth_5y": growth_metrics.get("growth_5y"),
                    "consistency_years": growth_metrics.get("consistency_years"),
                    "logo": f"https://static.tiingo.com/img/logos/{ticker.lower()}.png" # Fallback or dedicated logo service
                }
            except Exception as e:
                logger.error(f"Error enriching {ticker}: {e}")
                return ticker, None

        tasks = [fetch_ticker_data(t) for t in ticker_list]
        enrichment_results = await asyncio.gather(*tasks)
        enrichment_data = {t: data for t, data in enrichment_results if data}

        # 4. Final assembly
        final_results = []
        for div in raw_divs:
            ticker = div["ticker"]
            extra = enrichment_data.get(ticker, {})
            
            # Apply payout ratio penalty to safety score
            payout = extra.get("payoutRatio")
            base_score = extra.get("safety_score", 0)
            if payout is not None:
                if payout < 0.6:
                    base_score += 30
                elif payout < 0.8:
                    base_score += 15
                elif payout > 0.95:
                    base_score -= 25
            
            # Enrich dividend entry
            div.update({
                "name": extra.get("name", ticker),
                "sector": extra.get("sector"),
                "industry": extra.get("industry"),
                "marketCap": extra.get("marketCap"),
                "peRatio": extra.get("peRatio"),
                "dividendYield": extra.get("dividendYield") or div.get("yield"),
                "payoutRatio": payout,
                "growth_3y": extra.get("growth_3y"),
                "growth_5y": extra.get("growth_5y"),
                "consistency_years": extra.get("consistency_years"),
                "annual_history": extra.get("annual_history", []),
                "safety_score": min(max(base_score, 0), 100),

                "quality_tier": extra.get("quality_tier", "N/A"),
                "image": extra.get("logo")
            })
            final_results.append(div)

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

