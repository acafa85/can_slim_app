"""Tests for the /health endpoint.

Verifies that env_status contains boolean values and the expected keys,
without exposing actual API key values.
"""
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.main import app

EXPECTED_ENV_KEYS = {"ALPHA_VANTAGE_API_KEY", "FINNHUB_API_KEY", "SEC_API_KEY"}


# ---------------------------------------------------------------------------
# /health returns 200
# ---------------------------------------------------------------------------

def test_health_returns_200():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# env_status contains only boolean values (not strings, not actual key values)
# ---------------------------------------------------------------------------

def test_env_status_contains_only_booleans():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "env_status" in data

    env_status = data["env_status"]
    for key, value in env_status.items():
        assert isinstance(value, bool), (
            f"env_status['{key}'] should be bool, got {type(value).__name__}: {value!r}"
        )


def test_env_status_does_not_expose_key_values():
    """Ensure actual API key values are not present in the response."""
    secret_key = "super-secret-api-key-12345"
    env = {
        "ALPHA_VANTAGE_API_KEY": secret_key,
        "FINNHUB_API_KEY": secret_key,
        "SEC_API_KEY": secret_key,
    }
    with patch.dict(os.environ, env, clear=False):
        with TestClient(app) as client:
            response = client.get("/health")

    assert response.status_code == 200
    response_text = response.text
    assert secret_key not in response_text


# ---------------------------------------------------------------------------
# env_status has the expected keys
# ---------------------------------------------------------------------------

def test_env_status_has_expected_keys():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    env_status = data["env_status"]

    assert set(env_status.keys()) == EXPECTED_ENV_KEYS


# ---------------------------------------------------------------------------
# env_status reflects actual presence of vars
# ---------------------------------------------------------------------------

def test_env_status_true_when_vars_present():
    env = {
        "ALPHA_VANTAGE_API_KEY": "key1",
        "FINNHUB_API_KEY": "key2",
        "SEC_API_KEY": "key3",
    }
    with patch.dict(os.environ, env, clear=False):
        with TestClient(app) as client:
            response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    for val in data["env_status"].values():
        assert isinstance(val, bool)
        assert val is True


def test_env_status_false_when_vars_absent():
    """When all required vars are absent, env_status values must be False booleans."""
    from backend.api.env_validator import REQUIRED_VARS
    clean_env = {k: v for k, v in os.environ.items() if k not in REQUIRED_VARS}

    with patch.dict(os.environ, clean_env, clear=True):
        with TestClient(app) as client:
            response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    env_status = data["env_status"]
    for val in env_status.values():
        assert isinstance(val, bool)
        assert val is False
