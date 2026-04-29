"""Sanitization utilities for safe data handling.

Provides functions to sanitize floats (NaN/Infinity → None) for JSON serialization
and ticker strings (strip, uppercase, character validation, length limit).
"""

import math
import re
from typing import Any, Optional

# Only allow alphanumeric, dot, and hyphen in tickers
_VALID_TICKER_RE = re.compile(r"[^A-Za-z0-9.\-]")


def sanitize_float(value: Any) -> Optional[float]:
    """Convert NaN/Infinity to None for safe JSON serialization.

    Args:
        value: Any value to sanitize. Will attempt float conversion.

    Returns:
        A finite float, or None if the value is None, NaN, Infinity,
        or cannot be converted to float.
    """
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def sanitize_ticker(ticker: str) -> str:
    """Sanitize a ticker string for safe use in API calls.

    Applies: strip whitespace, remove invalid characters (keep only
    alphanumeric, '.', '-'), convert to uppercase, limit to 10 chars.

    Args:
        ticker: Raw ticker string from user input.

    Returns:
        Sanitized ticker string.
    """
    cleaned = _VALID_TICKER_RE.sub("", ticker.strip())
    return cleaned.upper()[:10]
