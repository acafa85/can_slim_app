"""Bounded ThreadPoolExecutor for Tiingo client operations.

Limits concurrent sync Tiingo calls to 20 workers (Requirement 10.5)
and provides a helper to run sync functions with a 30s timeout (Requirement 10.2).
"""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from fastapi import HTTPException

logger = logging.getLogger(__name__)

# Bounded executor — max 20 concurrent Tiingo calls (Requirement 10.5)
tiingo_executor = ThreadPoolExecutor(max_workers=20, thread_name_prefix="tiingo")

# Default timeout for individual Tiingo operations (Requirement 10.2)
TIINGO_OP_TIMEOUT = 30  # seconds


async def run_tiingo_sync(func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Run a sync Tiingo client function in the bounded executor with 30s timeout.

    Raises ``HTTPException(504)`` on timeout.
    """
    loop = asyncio.get_running_loop()
    coro = loop.run_in_executor(tiingo_executor, lambda: func(*args, **kwargs))
    try:
        return await asyncio.wait_for(coro, timeout=TIINGO_OP_TIMEOUT)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="External API timeout")
