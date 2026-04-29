import logging
import traceback

import httpx
from fastapi import HTTPException

logger = logging.getLogger(__name__)


def handle_httpx_error(exc: Exception, api_name: str) -> HTTPException:
    """Map httpx and generic exceptions to FastAPI HTTPException responses."""
    if isinstance(exc, httpx.TimeoutException):
        return HTTPException(status_code=504, detail="External API timeout")

    if isinstance(exc, httpx.ConnectError):
        return HTTPException(
            status_code=502,
            detail=f"External API unavailable: {api_name}",
        )

    if isinstance(exc, httpx.HTTPStatusError):
        return HTTPException(
            status_code=502,
            detail=f"External API error: {exc.response.status_code}",
        )

    # Generic / unexpected exception — log full stack trace
    logger.error(
        "Unexpected error calling %s: %s\n%s",
        api_name,
        exc,
        traceback.format_exc(),
    )
    return HTTPException(status_code=500, detail="Internal server error")
