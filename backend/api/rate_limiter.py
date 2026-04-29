"""Global rate limiter for Tiingo API calls.

Provides an async lock-based rate limiter that enforces a configurable
minimum delay between consecutive REST calls to Tiingo, preventing
quota exhaustion under concurrent load.
"""

import asyncio
import os
import time


class TiingoRateLimiter:
    """Async rate limiter enforcing a minimum delay between API calls.

    The delay is configurable via the ``TIINGO_RL_DELAY`` environment variable
    (in seconds). Defaults to 0.05 (50 ms) for Tiingo PRO tier.
    """

    def __init__(self) -> None:
        self._delay: float = float(os.getenv("TIINGO_RL_DELAY", "0.05"))
        self._last_call: float = 0.0
        self._lock: asyncio.Lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until the minimum delay has elapsed since the last call."""
        async with self._lock:
            now = time.monotonic()
            wait = self._delay - (now - self._last_call)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call = time.monotonic()


# Singleton instance for global use across the backend.
tiingo_limiter = TiingoRateLimiter()
