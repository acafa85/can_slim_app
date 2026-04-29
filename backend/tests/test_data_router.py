"""Tests for the data router — GET /api/v1/data/historical."""

import asyncio
import sys
import os
from unittest.mock import patch, AsyncMock

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api.routers.data import router
from backend.api.services.data_core import TiingoAPIError
from backend.api.services.macro_adapter import DataNotAvailableError

# Create a minimal app with just the data router for isolated testing
_test_app = FastAPI()
_test_app.include_router(router, prefix="/api/v1/data")


@pytest.fixture
def client():
    return TestClient(_test_app)


def _make_df() -> pd.DataFrame:
    """Return a small normalised DataFrame for mocking."""
    return pd.DataFrame({
        "date": pd.to_datetime(["2024-01-02", "2024-01-03"], utc=True),
        "open": [150.0, 151.0],
        "high": [155.0, 156.0],
        "low": [149.0, 150.0],
        "close": [154.0, 155.0],
        "volume": [1000000, 1100000],
        "adjClose": [154.0, 155.0],
    })


class TestGetHistoricalValidation:
    """Validation tests — tickers and date format."""

    def test_empty_tickers_returns_422(self, client):
        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 422
        assert "tickers" in response.json()["detail"].lower()

    def test_whitespace_only_tickers_returns_422(self, client):
        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": " , , ", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 422

    def test_invalid_start_date_returns_422(self, client):
        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "not-a-date", "end_date": "2024-12-31"},
        )
        assert response.status_code == 422
        assert "fecha" in response.json()["detail"].lower() or "ISO" in response.json()["detail"]

    def test_invalid_end_date_returns_422(self, client):
        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-01-01", "end_date": "31-12-2024"},
        )
        assert response.status_code == 422

    def test_impossible_date_returns_422(self, client):
        """Feb 30 matches regex but is not a real date."""
        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-02-30", "end_date": "2024-12-31"},
        )
        assert response.status_code == 422


class TestGetHistoricalSuccess:
    """Happy-path tests with mocked DataCore."""

    @patch("backend.api.routers.data._data_core")
    def test_single_ticker_returns_data_and_source(self, mock_core, client):
        df = _make_df()
        mock_core.get_historical = AsyncMock(return_value={"AAPL": (df, "tiingo")})

        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 200
        body = response.json()
        assert "data" in body
        assert "source" in body
        assert "AAPL" in body["data"]
        assert body["source"]["AAPL"] == "tiingo"
        assert len(body["data"]["AAPL"]) == 2

    @patch("backend.api.routers.data._data_core")
    def test_multiple_tickers(self, mock_core, client):
        df = _make_df()
        mock_core.get_historical = AsyncMock(
            return_value={"AAPL": (df, "tiingo"), "MSFT": (df, "fred")}
        )

        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL,MSFT", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 200
        body = response.json()
        assert "AAPL" in body["data"]
        assert "MSFT" in body["data"]
        assert body["source"]["MSFT"] == "fred"

    @patch("backend.api.routers.data._data_core")
    def test_default_frequency_is_daily(self, mock_core, client):
        df = _make_df()
        mock_core.get_historical = AsyncMock(return_value={"AAPL": (df, "tiingo")})

        client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        call_args = mock_core.get_historical.call_args
        assert call_args[0][3] == "daily" or call_args[1].get("frequency") == "daily" or call_args[0][-1] == "daily"


class TestGetHistoricalErrors:
    """Error-handling tests."""

    @patch("backend.api.routers.data._data_core")
    def test_timeout_returns_504(self, mock_core, client):
        mock_core.get_historical = AsyncMock(side_effect=asyncio.TimeoutError())

        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 504
        assert "timeout" in response.json()["detail"].lower()

    @patch("backend.api.routers.data._data_core")
    def test_tiingo_api_error_504_returns_504(self, mock_core, client):
        mock_core.get_historical = AsyncMock(
            side_effect=TiingoAPIError(504, "Timeout fetching AAPL from Tiingo")
        )

        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 504

    @patch("backend.api.routers.data._data_core")
    def test_tiingo_api_error_502_returns_502(self, mock_core, client):
        mock_core.get_historical = AsyncMock(
            side_effect=TiingoAPIError(500, "Internal server error")
        )

        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "AAPL", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 502

    @patch("backend.api.routers.data._data_core")
    def test_data_not_available_returns_404(self, mock_core, client):
        mock_core.get_historical = AsyncMock(
            side_effect=DataNotAvailableError(ticker="XYZ", provider="tiingo")
        )

        response = client.get(
            "/api/v1/data/historical",
            params={"tickers": "XYZ", "start_date": "2024-01-01", "end_date": "2024-12-31"},
        )
        assert response.status_code == 404
        assert "XYZ" in response.json()["detail"]


# ---------------------------------------------------------------------------
# WebSocket /ws/live-prices tests
# ---------------------------------------------------------------------------

class TestLivePricesWebSocket:
    """Tests for the WS /ws/live-prices endpoint."""

    def test_websocket_accepts_and_subscribes(self, client):
        """Client connects, sends tickers, and the endpoint subscribes via DataCore."""
        with patch("backend.api.routers.data._data_core") as mock_core:
            mock_core.subscribe_live = AsyncMock()
            mock_core.unsubscribe = AsyncMock()

            with client.websocket_connect("/api/v1/data/ws/live-prices") as ws:
                ws.send_json({"tickers": ["AAPL", "MSFT"]})
                # Close from client side to trigger disconnect
            # After disconnect, unsubscribe should have been called
            mock_core.subscribe_live.assert_called_once()
            call_args = mock_core.subscribe_live.call_args[0]
            assert call_args[0] == ["AAPL", "MSFT"]
            mock_core.unsubscribe.assert_called_once()

    def test_websocket_unsubscribes_on_disconnect(self, client):
        """Ensure unsubscribe is called when the client disconnects."""
        with patch("backend.api.routers.data._data_core") as mock_core:
            mock_core.subscribe_live = AsyncMock()
            mock_core.unsubscribe = AsyncMock()

            with client.websocket_connect("/api/v1/data/ws/live-prices") as ws:
                ws.send_json({"tickers": ["GOOG"]})

            mock_core.unsubscribe.assert_called_once()

    def test_websocket_empty_tickers(self, client):
        """Client sends empty tickers list — should still subscribe (with empty list)."""
        with patch("backend.api.routers.data._data_core") as mock_core:
            mock_core.subscribe_live = AsyncMock()
            mock_core.unsubscribe = AsyncMock()

            with client.websocket_connect("/api/v1/data/ws/live-prices") as ws:
                ws.send_json({"tickers": []})

            mock_core.subscribe_live.assert_called_once()
            call_args = mock_core.subscribe_live.call_args[0]
            assert call_args[0] == []
