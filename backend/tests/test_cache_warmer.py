"""Tests for cache_warmer stale fallback support."""

import time
from unittest.mock import patch

import pytest

from backend.api.cache_warmer import (
    STALE_THRESHOLD_SECONDS,
    _set_cached,
    _store,
    _store_lock,
    build_stale_response,
    get_cached_with_age,
    get_stale_fallback,
)


@pytest.fixture(autouse=True)
def _clear_store():
    """Reset the in-memory store before each test."""
    with _store_lock:
        _store.clear()
    yield
    with _store_lock:
        _store.clear()


# ── get_cached_with_age ──────────────────────────────────────────────────────


class TestGetCachedWithAge:
    def test_returns_none_tuple_when_no_entry(self):
        data, age = get_cached_with_age("nonexistent")
        assert data is None
        assert age is None

    def test_returns_data_and_age_for_existing_entry(self):
        _set_cached("screener", {"tickers": ["AAPL"]})
        data, age = get_cached_with_age("screener")
        assert data == {"tickers": ["AAPL"]}
        assert age is not None
        assert age >= 0
        # Just cached, age should be very small
        assert age < 2

    def test_age_increases_over_time(self):
        with _store_lock:
            _store["trending"] = {
                "data": {"items": []},
                "timestamp": time.time() - 120,  # 2 minutes ago
            }
        data, age = get_cached_with_age("trending")
        assert data == {"items": []}
        assert age >= 119  # allow small float drift


# ── get_stale_fallback ───────────────────────────────────────────────────────


class TestGetStaleFallback:
    def test_returns_false_when_no_cache(self):
        data, age, is_stale = get_stale_fallback("missing")
        assert data is None
        assert age is None
        assert is_stale is False

    def test_returns_stale_data_within_threshold(self):
        with _store_lock:
            _store["screener"] = {
                "data": {"count": 5},
                "timestamp": time.time() - 600,  # 10 min ago
            }
        data, age, is_stale = get_stale_fallback("screener")
        assert data == {"count": 5}
        assert is_stale is True
        assert age >= 599
        assert age < STALE_THRESHOLD_SECONDS

    def test_rejects_data_beyond_threshold(self):
        with _store_lock:
            _store["screener"] = {
                "data": {"count": 5},
                "timestamp": time.time() - 2000,  # > 30 min
            }
        data, age, is_stale = get_stale_fallback("screener")
        assert data is None
        assert age is None
        assert is_stale is False

    def test_boundary_just_under_threshold(self):
        with _store_lock:
            _store["trending"] = {
                "data": {"ok": True},
                "timestamp": time.time() - (STALE_THRESHOLD_SECONDS - 1),
            }
        data, age, is_stale = get_stale_fallback("trending")
        assert is_stale is True
        assert data == {"ok": True}

    def test_boundary_exactly_at_threshold(self):
        with _store_lock:
            _store["trending"] = {
                "data": {"ok": True},
                "timestamp": time.time() - STALE_THRESHOLD_SECONDS,
            }
        data, age, is_stale = get_stale_fallback("trending")
        assert is_stale is False


# ── build_stale_response ─────────────────────────────────────────────────────


class TestBuildStaleResponse:
    def test_dict_data_merged(self):
        result = build_stale_response({"count": 3, "items": []}, 900)
        assert result["stale"] is True
        assert result["data_age_seconds"] == 900
        assert result["count"] == 3
        assert result["items"] == []

    def test_non_dict_data_wrapped(self):
        result = build_stale_response([1, 2, 3], 450)
        assert result["stale"] is True
        assert result["data_age_seconds"] == 450
        assert result["data"] == [1, 2, 3]

    def test_age_is_integer(self):
        result = build_stale_response({}, 1200)
        assert isinstance(result["data_age_seconds"], int)
