"""Integration tests for backend/api/routers/market.py

Tests the fallback cascade pattern:
  cache fresh → Tiingo call → cache stale → 503
"""
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _patch_cache_and_tiingo(
    fresh_cache=None,
    stale_fallback=(None, None, False),
    tiingo_result=None,
    tiingo_error=None,
):
    """Return a context-manager stack that patches cache + Tiingo calls."""
    import contextlib

    @contextlib.contextmanager
    def _ctx():
        with patch("backend.api.routers.market.get_cached", return_value=fresh_cache), \
             patch("backend.api.routers.market.get_stale_fallback", return_value=stale_fallback), \
             patch("backend.api.routers.market.tiingo_limiter") as mock_limiter, \
             patch("backend.api.routers.market.TIINGO_KEY", "test-key"):

            # Make acquire() a no-op async function
            mock_limiter.acquire = AsyncMock()

            if tiingo_error:
                with patch("backend.api.routers.market._get_tiingo", side_effect=tiingo_error):
                    yield
            elif tiingo_result is not None:
                mock_client = MagicMock()
                mock_client.get_bulk_quotes.return_value = tiingo_result
                mock_client.close = MagicMock()
                with patch("backend.api.routers.market._get_tiingo", return_value=mock_client), \
                     patch("fastapi.concurrency.run_in_threadpool", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
                    yield
            else:
                yield

    return _ctx()


# ---------------------------------------------------------------------------
# /screener — fresh cache hit
# ---------------------------------------------------------------------------

def test_screener_fresh_cache():
    """When fresh cache exists, return it directly (sanitized)."""
    cached_payload = {
        "data": [
            {"ticker": "AAPL", "name": "Apple", "sector": "Tech",
             "price": 150.0, "change_percent": 2.5, "market_cap": 3e12,
             "pe_ratio": 28.5, "eps": 6.0, "dividend_yield": 0.5,
             "volume": 1000000, "image": None, "source": "tiingo"}
        ],
        "count": 1,
        "source": "tiingo",
    }
    with _patch_cache_and_tiingo(fresh_cache=cached_payload):
        resp = client.get("/api/v1/market/screener")

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    assert len(body["data"]) == 1
    assert body["data"][0]["ticker"] == "AAPL"
    assert body["data"][0]["price"] == 150.0


# ---------------------------------------------------------------------------
# /screener — no cache, Tiingo success
# ---------------------------------------------------------------------------

def test_screener_tiingo_fallback():
    """When no cache, call Tiingo and return results."""
    tiingo_bulk = {
        "AAPL": {"price": 155.0, "change_percent": 1.2, "name": "Apple",
                  "sector": "Tech", "volume": 500000},
    }
    with _patch_cache_and_tiingo(fresh_cache=None, tiingo_result=tiingo_bulk):
        resp = client.get("/api/v1/market/screener")

    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "tiingo_fallback"


# ---------------------------------------------------------------------------
# /screener — no cache, Tiingo fails, stale cache available
# ---------------------------------------------------------------------------

def test_screener_stale_fallback():
    """When Tiingo fails and stale cache exists, return stale data with headers."""
    stale_payload = {
        "data": [
            {"ticker": "MSFT", "name": "Microsoft", "sector": "Tech",
             "price": 400.0, "change_percent": -0.5, "market_cap": 2.8e12,
             "pe_ratio": 35.0, "eps": 11.0, "dividend_yield": 0.8,
             "volume": 800000, "image": None, "source": "tiingo"}
        ],
        "count": 1,
        "source": "tiingo",
    }
    with _patch_cache_and_tiingo(
        fresh_cache=None,
        tiingo_error=Exception("Tiingo down"),
        stale_fallback=(stale_payload, 600, True),
    ):
        resp = client.get("/api/v1/market/screener")

    assert resp.status_code == 200
    body = resp.json()
    assert body["stale"] is True
    assert body["data_age_seconds"] == 600
    assert resp.headers.get("X-Data-Age") == "600"


# ---------------------------------------------------------------------------
# /screener — everything fails → 503
# ---------------------------------------------------------------------------

def test_screener_503_when_all_fail():
    """When cache, Tiingo, and stale all fail, return 503."""
    with _patch_cache_and_tiingo(
        fresh_cache=None,
        tiingo_error=Exception("Tiingo down"),
        stale_fallback=(None, None, False),
    ):
        resp = client.get("/api/v1/market/screener")

    assert resp.status_code == 503



# ---------------------------------------------------------------------------
# /screener — missing TIINGO_API → 503
# ---------------------------------------------------------------------------

def test_screener_missing_api_key():
    """When TIINGO_API is empty and no cache, return 503."""
    with patch("backend.api.routers.market.get_cached", return_value=None), \
         patch("backend.api.routers.market.get_stale_fallback", return_value=(None, None, False)), \
         patch("backend.api.routers.market.TIINGO_KEY", ""):
        resp = client.get("/api/v1/market/screener")

    assert resp.status_code == 503
    assert "TIINGO_API" in resp.json()["detail"]


# ---------------------------------------------------------------------------
# /quotes — empty tickers → 422
# ---------------------------------------------------------------------------

def test_quotes_empty_tickers():
    resp = client.get("/api/v1/market/quotes?tickers=")
    assert resp.status_code == 422


def test_quotes_missing_tickers_param():
    resp = client.get("/api/v1/market/quotes")
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# /quotes — >50 tickers → 400
# ---------------------------------------------------------------------------

def test_quotes_too_many_tickers():
    tickers = ",".join([f"T{i:03d}" for i in range(51)])
    resp = client.get(f"/api/v1/market/quotes?tickers={tickers}")
    assert resp.status_code == 400
    assert "50" in resp.json()["detail"]


# ---------------------------------------------------------------------------
# /quotes — Tiingo success
# ---------------------------------------------------------------------------

def test_quotes_tiingo_success():
    """When no cache, Tiingo returns quotes successfully."""
    tiingo_bulk = {
        "AAPL": {"price": 150.0, "change_percent": 2.0, "volume": 1000,
                  "name": "Apple", "sector": "Tech", "exchange": "NASDAQ",
                  "source": "tiingo"},
        "MSFT": {"price": 400.0, "change_percent": -0.5, "volume": 2000,
                  "name": "Microsoft", "sector": "Tech", "exchange": "NASDAQ",
                  "source": "tiingo"},
    }
    with _patch_cache_and_tiingo(fresh_cache=None, tiingo_result=tiingo_bulk):
        # quotes uses quotes_portfolio cache key, so patch get_cached to return None
        resp = client.get("/api/v1/market/quotes?tickers=AAPL,MSFT")

    assert resp.status_code == 200
    body = resp.json()
    assert "AAPL" in body
    assert body["AAPL"]["price"] == 150.0
    assert "MSFT" in body


# ---------------------------------------------------------------------------
# /quotes — stale fallback
# ---------------------------------------------------------------------------

def test_quotes_stale_fallback():
    """When Tiingo fails, serve stale cache with X-Data-Age header."""
    stale_data = {
        "AAPL": {"price": 148.0, "change_percent": 1.0, "volume": 900,
                  "name": "Apple", "sector": "Tech", "exchange": "NASDAQ",
                  "source": "tiingo"},
    }
    with _patch_cache_and_tiingo(
        fresh_cache=None,
        tiingo_error=Exception("Tiingo down"),
        stale_fallback=(stale_data, 900, True),
    ):
        resp = client.get("/api/v1/market/quotes?tickers=AAPL")

    assert resp.status_code == 200
    body = resp.json()
    assert body["stale"] is True
    assert body["data_age_seconds"] == 900
    assert resp.headers.get("X-Data-Age") == "900"


# ---------------------------------------------------------------------------
# /quotes — 503 when everything fails
# ---------------------------------------------------------------------------

def test_quotes_503_when_all_fail():
    with _patch_cache_and_tiingo(
        fresh_cache=None,
        tiingo_error=Exception("Tiingo down"),
        stale_fallback=(None, None, False),
    ):
        resp = client.get("/api/v1/market/quotes?tickers=AAPL")

    assert resp.status_code == 503


# ---------------------------------------------------------------------------
# sanitize_float applied — NaN/Infinity become null
# ---------------------------------------------------------------------------

def test_screener_sanitizes_nan_values():
    """NaN and Infinity in screener data should become null/0."""
    cached_payload = {
        "data": [
            {"ticker": "TEST", "name": "Test", "sector": "N/A",
             "price": float("nan"), "change_percent": float("inf"),
             "market_cap": float("-inf"), "pe_ratio": float("nan"),
             "eps": None, "dividend_yield": 0.5,
             "volume": 100, "image": None, "source": "tiingo"}
        ],
        "count": 1,
        "source": "tiingo",
    }
    with _patch_cache_and_tiingo(fresh_cache=cached_payload):
        resp = client.get("/api/v1/market/screener")

    assert resp.status_code == 200
    item = resp.json()["data"][0]
    # NaN price → sanitize_float returns None → or 0
    assert item["price"] == 0
    # Infinity change_percent → sanitize_float returns None → or 0
    assert item["change_percent"] == 0
    # -Infinity market_cap → None
    assert item["market_cap"] is None
    # NaN pe_ratio → None
    assert item["pe_ratio"] is None
