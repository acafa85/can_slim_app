"""Unit tests for backend/api/error_handler.py

Tests each exception type → expected HTTP status code mapping.
"""
import logging
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi import HTTPException

from backend.api.error_handler import handle_httpx_error


# ---------------------------------------------------------------------------
# httpx.TimeoutException → 504
# ---------------------------------------------------------------------------

def test_timeout_exception_returns_504():
    exc = httpx.TimeoutException("timed out")
    result = handle_httpx_error(exc, "TestAPI")
    assert isinstance(result, HTTPException)
    assert result.status_code == 504
    assert result.detail == "External API timeout"


# ---------------------------------------------------------------------------
# httpx.HTTPStatusError (status 400) → 502
# ---------------------------------------------------------------------------

def test_http_status_error_400_returns_502():
    mock_response = MagicMock()
    mock_response.status_code = 400
    exc = httpx.HTTPStatusError("bad request", request=MagicMock(), response=mock_response)
    result = handle_httpx_error(exc, "TestAPI")
    assert isinstance(result, HTTPException)
    assert result.status_code == 502
    assert "400" in result.detail


# ---------------------------------------------------------------------------
# httpx.HTTPStatusError (status 500) → 502
# ---------------------------------------------------------------------------

def test_http_status_error_500_returns_502():
    mock_response = MagicMock()
    mock_response.status_code = 500
    exc = httpx.HTTPStatusError("server error", request=MagicMock(), response=mock_response)
    result = handle_httpx_error(exc, "TestAPI")
    assert isinstance(result, HTTPException)
    assert result.status_code == 502
    assert "500" in result.detail


# ---------------------------------------------------------------------------
# httpx.ConnectError → 502
# ---------------------------------------------------------------------------

def test_connect_error_returns_502():
    exc = httpx.ConnectError("connection refused")
    result = handle_httpx_error(exc, "TestAPI")
    assert isinstance(result, HTTPException)
    assert result.status_code == 502
    assert "TestAPI" in result.detail


# ---------------------------------------------------------------------------
# generic Exception → 500
# ---------------------------------------------------------------------------

def test_generic_exception_returns_500():
    exc = Exception("something went wrong")
    result = handle_httpx_error(exc, "TestAPI")
    assert isinstance(result, HTTPException)
    assert result.status_code == 500
    assert result.detail == "Internal server error"


# ---------------------------------------------------------------------------
# Detail message format checks
# ---------------------------------------------------------------------------

def test_timeout_detail_message():
    exc = httpx.TimeoutException("timeout")
    result = handle_httpx_error(exc, "Finnhub")
    assert result.detail == "External API timeout"


def test_connect_error_detail_includes_api_name():
    exc = httpx.ConnectError("refused")
    result = handle_httpx_error(exc, "AlphaVantage")
    assert "AlphaVantage" in result.detail
    assert "unavailable" in result.detail.lower()


def test_http_status_error_detail_includes_status_code():
    mock_response = MagicMock()
    mock_response.status_code = 429
    exc = httpx.HTTPStatusError("rate limited", request=MagicMock(), response=mock_response)
    result = handle_httpx_error(exc, "Finnhub")
    assert "429" in result.detail


def test_generic_exception_detail_hides_internals():
    exc = Exception("secret internal detail that should not leak")
    result = handle_httpx_error(exc, "TestAPI")
    # Must not expose internal details
    assert result.detail == "Internal server error"
    assert "secret" not in result.detail


# ---------------------------------------------------------------------------
# Generic Exception logs the stack trace
# ---------------------------------------------------------------------------

def test_generic_exception_logs_stack_trace():
    exc = Exception("boom")
    with patch("backend.api.error_handler.logger") as mock_logger:
        handle_httpx_error(exc, "TestAPI")
        mock_logger.error.assert_called_once()
        # The call should include the api_name and the exception
        call_args = mock_logger.error.call_args
        assert "TestAPI" in str(call_args)
