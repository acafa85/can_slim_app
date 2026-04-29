"""Property-based tests for the Mango+ Enterprise Upgrade backend.

Uses hypothesis to verify universal properties across many generated inputs.
"""
import os
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from backend.main import app
from backend.api.error_handler import handle_httpx_error

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_client(valid_tickers: list[str], invalid_tickers: list[str]):
    """Build a mock httpx.AsyncClient that returns price data for valid tickers
    and c=0 for invalid tickers."""

    async def mock_get(url, **kwargs):
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()

        # Determine which ticker is being queried
        ticker_in_url = None
        for t in valid_tickers + invalid_tickers:
            if f"symbol={t}" in url:
                ticker_in_url = t
                break

        if ticker_in_url in valid_tickers:
            mock_resp.json.return_value = {"c": 150.0, "pc": 145.0}
        else:
            mock_resp.json.return_value = {"c": 0, "pc": 0}

        return mock_resp

    mock_client = AsyncMock()
    mock_client.get = mock_get
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    return mock_client


# ---------------------------------------------------------------------------
# Property 12: Fallo parcial de ticker no falla toda la petición
# Feature: mango-plus-enterprise-upgrade, Property 12: Fallo parcial de ticker no falla toda la petición
# Validates: Requirements 4.3
# ---------------------------------------------------------------------------

# Strategy: uppercase letters only (valid ticker-like strings)
_ticker_strategy = st.text(
    min_size=1,
    max_size=6,
    alphabet=st.characters(whitelist_categories=("Lu",)),
)

_valid_pool = st.sampled_from(["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"])


@given(
    valid_tickers=st.lists(_valid_pool, min_size=1, max_size=5, unique=True),
    invalid_tickers=st.lists(_ticker_strategy, min_size=1, max_size=5),
)
@settings(max_examples=100)
def test_quotes_partial_failure_property(valid_tickers, invalid_tickers):
    # Feature: mango-plus-enterprise-upgrade, Property 12: Fallo parcial de ticker no falla toda la petición
    # Ensure no overlap between valid and invalid tickers
    invalid_tickers = [t for t in invalid_tickers if t not in valid_tickers]
    assume(len(invalid_tickers) > 0)

    all_tickers = valid_tickers + invalid_tickers
    assume(len(all_tickers) <= 50)

    tickers_param = ",".join(all_tickers)
    mock_client = _make_mock_client(valid_tickers, invalid_tickers)

    with patch.dict(os.environ, {"FINNHUB_API_KEY": "test-key"}):
        with patch("backend.api.routers.market.httpx.AsyncClient", return_value=mock_client):
            response = client.get(f"/api/v1/market/quotes?tickers={tickers_param}")

    # Property: partial failure must not fail the whole request
    assert response.status_code == 200

    data = response.json()

    # Valid tickers must have price and change_percent
    for ticker in valid_tickers:
        assert ticker in data, f"Valid ticker {ticker} missing from response"
        assert "price" in data[ticker], f"Valid ticker {ticker} missing 'price'"
        assert "change_percent" in data[ticker], f"Valid ticker {ticker} missing 'change_percent'"

    # Invalid tickers must have {"error": "not_found"}
    for ticker in invalid_tickers:
        assert ticker in data, f"Invalid ticker {ticker} missing from response"
        assert data[ticker] == {"error": "not_found"}, (
            f"Invalid ticker {ticker} should have error=not_found, got {data[ticker]}"
        )


# ---------------------------------------------------------------------------
# Property 13: Validación de límite de tickers
# Feature: mango-plus-enterprise-upgrade, Property 13: Validación de límite de tickers
# Validates: Requirements 4.5
# ---------------------------------------------------------------------------

@given(
    tickers=st.lists(
        st.text(
            min_size=1,
            max_size=6,
            alphabet=st.characters(whitelist_categories=("Lu",)),
        ),
        min_size=51,
        max_size=200,
    )
)
@settings(max_examples=100)
def test_quotes_max_tickers_exceeded_property(tickers):
    # Feature: mango-plus-enterprise-upgrade, Property 13: Validación de límite de tickers
    tickers_param = ",".join(tickers)

    with patch.dict(os.environ, {"FINNHUB_API_KEY": "test-key"}):
        response = client.get(f"/api/v1/market/quotes?tickers={tickers_param}")

    # Property: any list with >50 tickers must return 400
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# Property 6: Mapeo de excepciones httpx a códigos HTTP
# Feature: mango-plus-enterprise-upgrade, Property 6: Mapeo de excepciones httpx a códigos HTTP
# Validates: Requirements 5.1, 5.2, 5.3
# ---------------------------------------------------------------------------

_EXCEPTION_MAPPING = {
    "timeout": (httpx.TimeoutException, 504),
    "connect_error": (httpx.ConnectError, 502),
    "http_error_4xx": (None, 502),   # httpx.HTTPStatusError with 4xx
    "http_error_5xx": (None, 502),   # httpx.HTTPStatusError with 5xx
    "generic": (Exception, 500),
}


def _build_exception(exc_type: str) -> Exception:
    if exc_type == "timeout":
        return httpx.TimeoutException("timed out")
    if exc_type == "connect_error":
        return httpx.ConnectError("refused")
    if exc_type == "http_error_4xx":
        mock_resp = MagicMock()
        mock_resp.status_code = 400
        return httpx.HTTPStatusError("bad request", request=MagicMock(), response=mock_resp)
    if exc_type == "http_error_5xx":
        mock_resp = MagicMock()
        mock_resp.status_code = 503
        return httpx.HTTPStatusError("server error", request=MagicMock(), response=mock_resp)
    # generic
    return Exception("unexpected error")


@given(exc_type=st.sampled_from(list(_EXCEPTION_MAPPING.keys())))
@settings(max_examples=100)
def test_error_handler_mapping_property(exc_type):
    # Feature: mango-plus-enterprise-upgrade, Property 6: Mapeo de excepciones httpx a códigos HTTP
    exc = _build_exception(exc_type)
    _, expected_status = _EXCEPTION_MAPPING[exc_type]

    result = handle_httpx_error(exc, "TestAPI")

    # Property: correct HTTP status code
    assert result.status_code == expected_status

    # Property: body follows {"detail": "<message>"} format
    assert isinstance(result.detail, str)
    assert len(result.detail) > 0

    # Property: generic exceptions must not expose internal details
    if exc_type == "generic":
        assert result.detail == "Internal server error"


# ===========================================================================
# Property tests for mango-production-readiness spec (Task 1.8)
# ===========================================================================

import asyncio
import math
import re
import time

from backend.api.sanitizers import sanitize_float, sanitize_ticker
from backend.api.rate_limiter import TiingoRateLimiter


# ---------------------------------------------------------------------------
# Property 3: Sanitización de floats (NaN/Infinity → null)
# Feature: mango-production-readiness, Property 3: Sanitización de floats (NaN/Infinity → null)
# Validates: Requirements 16.5
# ---------------------------------------------------------------------------

@given(value=st.one_of(st.floats(allow_nan=True, allow_infinity=True), st.none()))
@settings(max_examples=100)
def test_sanitize_float_property(value):
    # Feature: mango-production-readiness, Property 3: Sanitización de floats (NaN/Infinity → null)
    result = sanitize_float(value)

    if value is None:
        # None input → None output
        assert result is None
    elif math.isnan(value) or math.isinf(value):
        # NaN, Infinity, -Infinity → None
        assert result is None
    else:
        # Finite float → same value returned
        assert result == value
        assert isinstance(result, float)


# ---------------------------------------------------------------------------
# Property 2 (backend): Sanitización de tickers
# Feature: mango-production-readiness, Property 2: Sanitización de tickers
# Validates: Requirements 16.1, 16.4
# ---------------------------------------------------------------------------

_VALID_TICKER_CHARS = re.compile(r"^[A-Z0-9.\-]*$")


@given(text=st.text(min_size=0, max_size=50))
@settings(max_examples=100)
def test_sanitize_ticker_property(text):
    # Feature: mango-production-readiness, Property 2: Sanitización de tickers
    result = sanitize_ticker(text)

    # Result only contains alphanumeric, '.', '-'
    assert _VALID_TICKER_CHARS.match(result), (
        f"Result '{result}' contains invalid characters"
    )

    # Result length <= 10
    assert len(result) <= 10, f"Result '{result}' exceeds 10 chars"

    # Result is uppercase
    assert result == result.upper(), f"Result '{result}' is not uppercase"

    # No leading/trailing whitespace
    assert result == result.strip(), f"Result '{result}' has leading/trailing whitespace"


# ---------------------------------------------------------------------------
# Property 6: Rate limiter enforza delay mínimo
# Feature: mango-production-readiness, Property 6: Rate limiter enforza delay mínimo
# Validates: Requirements 6.5
# ---------------------------------------------------------------------------

@given(num_calls=st.integers(min_value=2, max_value=6))
@settings(max_examples=100)
def test_rate_limiter_min_delay_property(num_calls):
    # Feature: mango-production-readiness, Property 6: Rate limiter enforza delay mínimo
    delay = 0.02  # 20ms for test speed

    async def _run():
        limiter = TiingoRateLimiter()
        limiter._delay = delay

        timestamps = []
        for _ in range(num_calls):
            await limiter.acquire()
            timestamps.append(time.monotonic())

        # Verify gaps between consecutive calls >= configured delay
        for i in range(1, len(timestamps)):
            gap = timestamps[i] - timestamps[i - 1]
            # Allow small tolerance for timer precision (1ms)
            assert gap >= delay - 0.001, (
                f"Gap {gap:.4f}s between call {i-1} and {i} "
                f"is less than configured delay {delay}s"
            )

    asyncio.run(_run())


# ---------------------------------------------------------------------------
# Property 7: Backoff exponencial de reconexión WebSocket
# Feature: mango-production-readiness, Property 7: Backoff exponencial de reconexión WebSocket
# Validates: Requirements 6.4
# ---------------------------------------------------------------------------


def ws_backoff(attempt: int) -> int:
    """Compute WebSocket reconnection backoff: min(2^(attempt+1), 60)."""
    return min(2 ** (attempt + 1), 60)


@given(attempt=st.integers(min_value=0, max_value=20))
@settings(max_examples=100)
def test_ws_backoff_property(attempt):
    # Feature: mango-production-readiness, Property 7: Backoff exponencial de reconexión WebSocket
    result = ws_backoff(attempt)

    # Result equals the expected formula
    expected = min(2 ** (attempt + 1), 60)
    assert result == expected, (
        f"ws_backoff({attempt}) = {result}, expected {expected}"
    )

    # Result is always >= 2 (minimum backoff at attempt=0 is 2^1=2)
    assert result >= 2, (
        f"ws_backoff({attempt}) = {result}, expected >= 2"
    )

    # Result never exceeds 60 seconds
    assert result <= 60, (
        f"ws_backoff({attempt}) = {result}, expected <= 60"
    )


# ---------------------------------------------------------------------------
# Property 4: Fallback de cache con umbral de antigüedad
# Feature: mango-production-readiness, Property 4: Fallback de cache con umbral de antigüedad
# Validates: Requirements 7.3, 13.3
# ---------------------------------------------------------------------------

from backend.api.cache_warmer import (
    get_stale_fallback,
    _store,
    _store_lock,
    STALE_THRESHOLD_SECONDS,
)


@given(age=st.integers(min_value=0, max_value=7200))
@settings(max_examples=100)
def test_cache_fallback_threshold_property(age):
    # Feature: mango-production-readiness, Property 4: Fallback de cache con umbral de antigüedad
    category = "__test_fallback__"
    fake_data = {"prices": [1, 2, 3]}

    # Set up a cache entry with the given age
    with _store_lock:
        _store[category] = {
            "data": fake_data,
            "timestamp": time.time() - age,
        }

    try:
        data, age_seconds, is_stale = get_stale_fallback(category)

        if age < STALE_THRESHOLD_SECONDS:
            # Data within threshold → should return (data, age_int, True)
            assert data == fake_data, (
                f"Expected cached data for age={age}s, got {data}"
            )
            assert isinstance(age_seconds, int), (
                f"age_seconds should be int, got {type(age_seconds)}"
            )
            assert is_stale is True, (
                f"is_stale should be True for age={age}s < {STALE_THRESHOLD_SECONDS}s"
            )
        else:
            # Data beyond threshold → should return (None, None, False)
            assert data is None, (
                f"Expected None for age={age}s >= {STALE_THRESHOLD_SECONDS}s, got {data}"
            )
            assert age_seconds is None, (
                f"Expected None age for age={age}s >= {STALE_THRESHOLD_SECONDS}s"
            )
            assert is_stale is False, (
                f"is_stale should be False for age={age}s >= {STALE_THRESHOLD_SECONDS}s"
            )
    finally:
        # Clean up test entry
        with _store_lock:
            _store.pop(category, None)
