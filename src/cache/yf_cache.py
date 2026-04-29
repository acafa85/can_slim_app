"""Centralized Tiingo data adapter — Drop-in replacement for yfinance cache.
Redirects all calls to src.cache.tiingo_adapter.
"""

from src.cache.tiingo_adapter import (
    get_ticker_info,
    get_price_history,
    get_balance_sheet,
    get_cashflow,
    get_income_stmt,
    get_financials,
    get_quarterly_income_stmt,
    get_quarterly_financials,
    get_institutional_holders,
    get_recommendations,
    get_recommendations_summary,
    get_earnings_bundle,
    get_dividends,
    get_sustainability,
    get_spy_history,
    get_tnx_rate,
    clear_all_caches,
    Ticker,
    download
)

import logging
logger = logging.getLogger(__name__)

def get_cache_stats() -> dict:
    """Return empty stats for compatibility."""
    return {}
