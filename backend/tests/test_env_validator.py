"""Unit tests for backend/api/env_validator.py

Tests combinations of present/absent environment variables.
"""
import os
from unittest.mock import patch

import pytest

from backend.api.env_validator import validate_env, REQUIRED_VARS


# ---------------------------------------------------------------------------
# All vars present → all True
# ---------------------------------------------------------------------------

def test_all_vars_present():
    env = {
        "ALPHA_VANTAGE_API_KEY": "key1",
        "FINNHUB_API_KEY": "key2",
        "SEC_API_KEY": "key3",
    }
    with patch.dict(os.environ, env, clear=False):
        result = validate_env()

    assert result["ALPHA_VANTAGE_API_KEY"] is True
    assert result["FINNHUB_API_KEY"] is True
    assert result["SEC_API_KEY"] is True


# ---------------------------------------------------------------------------
# All vars absent → all False
# ---------------------------------------------------------------------------

def test_all_vars_absent():
    # Remove all required vars from environment
    clean_env = {k: v for k, v in os.environ.items() if k not in REQUIRED_VARS}
    with patch.dict(os.environ, clean_env, clear=True):
        result = validate_env()

    assert result["ALPHA_VANTAGE_API_KEY"] is False
    assert result["FINNHUB_API_KEY"] is False
    assert result["SEC_API_KEY"] is False


# ---------------------------------------------------------------------------
# Some vars present, some absent → mixed dict
# ---------------------------------------------------------------------------

def test_some_vars_present_some_absent():
    clean_env = {k: v for k, v in os.environ.items() if k not in REQUIRED_VARS}
    clean_env["ALPHA_VANTAGE_API_KEY"] = "present"
    # FINNHUB_API_KEY and SEC_API_KEY absent

    with patch.dict(os.environ, clean_env, clear=True):
        result = validate_env()

    assert result["ALPHA_VANTAGE_API_KEY"] is True
    assert result["FINNHUB_API_KEY"] is False
    assert result["SEC_API_KEY"] is False


# ---------------------------------------------------------------------------
# Var present but empty string → False
# ---------------------------------------------------------------------------

def test_var_present_but_empty_string():
    env = {
        "ALPHA_VANTAGE_API_KEY": "",
        "FINNHUB_API_KEY": "valid",
        "SEC_API_KEY": "valid",
    }
    with patch.dict(os.environ, env, clear=False):
        result = validate_env()

    assert result["ALPHA_VANTAGE_API_KEY"] is False


# ---------------------------------------------------------------------------
# Var present but whitespace only → False
# ---------------------------------------------------------------------------

def test_var_present_but_whitespace_only():
    env = {
        "ALPHA_VANTAGE_API_KEY": "   ",
        "FINNHUB_API_KEY": "valid",
        "SEC_API_KEY": "valid",
    }
    with patch.dict(os.environ, env, clear=False):
        result = validate_env()

    assert result["ALPHA_VANTAGE_API_KEY"] is False


# ---------------------------------------------------------------------------
# WARNING is logged for each missing/empty var
# ---------------------------------------------------------------------------

def test_warning_logged_for_missing_var():
    clean_env = {k: v for k, v in os.environ.items() if k not in REQUIRED_VARS}

    with patch.dict(os.environ, clean_env, clear=True):
        with patch("backend.api.env_validator.logger") as mock_logger:
            validate_env()

    # Should have logged a warning for each of the 3 missing vars
    assert mock_logger.warning.call_count == len(REQUIRED_VARS)


def test_warning_logged_for_empty_var():
    env = {
        "ALPHA_VANTAGE_API_KEY": "",
        "FINNHUB_API_KEY": "valid",
        "SEC_API_KEY": "valid",
    }
    with patch.dict(os.environ, env, clear=False):
        with patch("backend.api.env_validator.logger") as mock_logger:
            validate_env()

    # Only ALPHA_VANTAGE_API_KEY is empty → 1 warning
    assert mock_logger.warning.call_count == 1
    call_args = str(mock_logger.warning.call_args)
    assert "ALPHA_VANTAGE_API_KEY" in call_args


def test_warning_logged_for_whitespace_var():
    env = {
        "ALPHA_VANTAGE_API_KEY": "   ",
        "FINNHUB_API_KEY": "   ",
        "SEC_API_KEY": "valid",
    }
    with patch.dict(os.environ, env, clear=False):
        with patch("backend.api.env_validator.logger") as mock_logger:
            validate_env()

    assert mock_logger.warning.call_count == 2


def test_no_warning_when_all_vars_present():
    env = {
        "ALPHA_VANTAGE_API_KEY": "key1",
        "FINNHUB_API_KEY": "key2",
        "SEC_API_KEY": "key3",
    }
    with patch.dict(os.environ, env, clear=False):
        with patch("backend.api.env_validator.logger") as mock_logger:
            validate_env()

    mock_logger.warning.assert_not_called()
