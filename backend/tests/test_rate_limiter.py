"""Unit tests for backend.api.rate_limiter module."""

import asyncio
import time

import pytest

from backend.api.rate_limiter import TiingoRateLimiter


# ---------------------------------------------------------------------------
# Helper to run async code in tests without pytest-asyncio
# ---------------------------------------------------------------------------

def run_async(coro):
    """Run an async coroutine synchronously for testing."""
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------------------
# TiingoRateLimiter — basic behaviour
# ---------------------------------------------------------------------------


class TestTiingoRateLimiterDefaults:
    def test_default_delay_is_50ms(self):
        limiter = TiingoRateLimiter()
        assert limiter._delay == 0.05

    def test_custom_delay_from_env(self, monkeypatch):
        monkeypatch.setenv("TIINGO_RL_DELAY", "0.1")
        limiter = TiingoRateLimiter()
        assert limiter._delay == 0.1

    def test_initial_last_call_is_zero(self):
        limiter = TiingoRateLimiter()
        assert limiter._last_call == 0.0


# ---------------------------------------------------------------------------
# TiingoRateLimiter — acquire timing
# ---------------------------------------------------------------------------


class TestTiingoRateLimiterAcquire:
    def test_first_acquire_returns_immediately(self):
        async def _test():
            limiter = TiingoRateLimiter()
            start = time.monotonic()
            await limiter.acquire()
            elapsed = time.monotonic() - start
            # First call should not wait (last_call is 0.0, far in the past)
            assert elapsed < 0.05

        run_async(_test())

    def test_sequential_acquires_respect_delay(self):
        async def _test():
            limiter = TiingoRateLimiter()
            limiter._delay = 0.05  # 50ms

            await limiter.acquire()
            start = time.monotonic()
            await limiter.acquire()
            elapsed = time.monotonic() - start

            # Second call should wait at least ~50ms
            assert elapsed >= 0.04  # small tolerance for timer precision

        run_async(_test())

    def test_acquire_updates_last_call(self):
        async def _test():
            limiter = TiingoRateLimiter()
            assert limiter._last_call == 0.0
            await limiter.acquire()
            assert limiter._last_call > 0.0

        run_async(_test())

    def test_no_wait_when_enough_time_passed(self):
        async def _test():
            limiter = TiingoRateLimiter()
            limiter._delay = 0.01  # 10ms

            await limiter.acquire()
            await asyncio.sleep(0.02)  # wait longer than delay

            start = time.monotonic()
            await limiter.acquire()
            elapsed = time.monotonic() - start

            # Should return almost immediately since delay already elapsed
            assert elapsed < 0.015

        run_async(_test())

    def test_concurrent_acquires_are_serialized(self):
        async def _test():
            limiter = TiingoRateLimiter()
            limiter._delay = 0.03  # 30ms

            timestamps: list[float] = []

            async def acquire_and_record():
                await limiter.acquire()
                timestamps.append(time.monotonic())

            # Launch 3 concurrent acquires
            await asyncio.gather(
                acquire_and_record(),
                acquire_and_record(),
                acquire_and_record(),
            )

            assert len(timestamps) == 3
            # Each consecutive pair should be separated by at least the delay
            for i in range(1, len(timestamps)):
                gap = timestamps[i] - timestamps[i - 1]
                assert gap >= 0.025  # small tolerance

        run_async(_test())


# ---------------------------------------------------------------------------
# Singleton instance
# ---------------------------------------------------------------------------


class TestSingletonInstance:
    def test_tiingo_limiter_is_importable(self):
        from backend.api.rate_limiter import tiingo_limiter

        assert isinstance(tiingo_limiter, TiingoRateLimiter)

    def test_tiingo_limiter_is_singleton(self):
        from backend.api.rate_limiter import tiingo_limiter as a
        from backend.api.rate_limiter import tiingo_limiter as b

        assert a is b
