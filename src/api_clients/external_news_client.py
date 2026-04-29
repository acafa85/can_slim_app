"""
External News Client — Tiingo-only financial news source.

Provides:
  1. Ticker-specific news
  2. Global macro news (via Tiingo tags)
  3. Sector news (via Tiingo tags)
"""

import os
import logging
from typing import List, Dict
from datetime import datetime, timedelta

from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)

class ExternalNewsClient:
    """
    Client for fetching financial news using Tiingo API.
    Replaces yfinance as the news provider.
    """

    def __init__(self, api_key: str = ""):
        self.api_key = api_key or os.getenv("TIINGO_API", "")

    def get_news(self, symbol: str, limit: int = 20) -> List[Dict]:
        """
        Fetches recent financial news for a given stock symbol via Tiingo.
        """
        if not symbol:
            return []
            
        try:
            with TiingoClient(self.api_key) as client:
                raw_news = client.get_news(tickers=[symbol.strip().upper()], limit=limit)
                
            return [self._parse_tiingo_article(item, "ticker") for item in raw_news]
        except Exception as e:
            logger.error(f"Error fetching news for {symbol}: {e}")
            return []

    def get_global_macro_news(self, limit: int = 15) -> List[Dict]:
        """
        Fetches global macro/market news using Tiingo tags.
        """
        # Tiingo tags for macro context
        macro_tags = ["Markets", "Economy", "Central Banks", "Monetary Policy", "GDP"]
        
        try:
            with TiingoClient(self.api_key) as client:
                raw_news = client.get_news(tags=macro_tags, limit=limit)
                
            return [self._parse_tiingo_article(item, "macro") for item in raw_news]
        except Exception as e:
            logger.error(f"Error fetching macro news: {e}")
            return []

    def get_sector_news(self, sector: str, limit: int = 10) -> List[Dict]:
        """
        Fetches sector-specific news using Tiingo tags.
        """
        if not sector:
            return []

        sector_to_tags = {
            "Technology": ["Technology", "Semiconductors", "Software"],
            "Healthcare": ["Healthcare", "Biotechnology", "Pharmaceuticals"],
            "Financial": ["Financials", "Banking", "Insurance"],
            "Energy": ["Energy", "Oil & Gas", "Renewables"],
            "Consumer": ["Consumer Cyclical", "Retail", "E-commerce"],
        }

        tags = sector_to_tags.get(sector, [sector])
        
        try:
            with TiingoClient(self.api_key) as client:
                raw_news = client.get_news(tags=tags, limit=limit)
                
            return [self._parse_tiingo_article(item, "sector") for item in raw_news]
        except Exception as e:
            logger.error(f"Error fetching sector news for {sector}: {e}")
            return []

    def _parse_tiingo_article(self, item: dict, category: str) -> dict:
        """Standardizes Tiingo news format to the internal application format."""
        pub_date = item.get("publishedDate", "")
        if pub_date:
            try:
                pub_date = pub_date.split("T")[0]
            except Exception:
                pass

        return {
            "title": item.get("title", ""),
            "summary": item.get("description", ""),
            "url": item.get("url", ""),
            "published_date": pub_date,
            "source": item.get("source", "Tiingo"),
            "type": "STORY",
            "category": category,
            "tickers": item.get("tickers", []),
            "sentiment": item.get("sentiment", {})
        }
