"""Unit tests for DataCore service (REST channel, batch, normalize)."""

from __future__ import annotations

import asyncio
import math
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest

from backend.api.services.data_core import DataCore, TiingoAPIError
from backend.api.services.macro_adapter import DataNotAvailableError
from config import TIINGO_BULK_MAX_TICKERS


# ---------------------------------------------------------------------------
# _batch_tickers
# ---------------------------------------------------------------------------

class TestBatchTickers:
    def setup_method(self) -> None:
        with patch.object(DataCore, "__init__", lambda self: None):
            self.dc = DataCore()

    def test_empty_list(self) -> None:
        assert self.dc._batch_tickers([]) == []

    def test_single_ticker(self) -> None:
        result = self.dc._batch_tickers(["AAPL"])
        assert result == [["AAPL"]]

    def test_exact_batch_size(self) -> None:
        tickers = [f"T{i}" for i in range(TIINGO_BULK_MAX_TICKERS)]
        result = self.dc._batch_tickers(tickers)
        assert len(result) == 1
        assert result[0] == tickers

    def test_multiple_batches(self) -> None:
        n = TIINGO_BULK_MAX_TICKERS + 5
        tickers = [f"T{i}" for i in range(n)]
        result = self.dc._batch_tickers(tickers)
        assert len(result) == math.ceil(n / TIINGO_BULK_MAX_TICKERS)
        flat = [t for batch in result for t in batch]
        assert flat == tickers

    def test_preserves_order(self) -> None:
        tickers = ["ZZZ", "AAA", "MMM"]
        result = self.dc._batch_tickers(tickers)
        assert result == [["ZZZ", "AAA", "MMM"]]


# ---------------------------------------------------------------------------
# _normalize_dataframe
# ---------------------------------------------------------------------------

class TestNormalizeDataframe:
    EXPECTED_COLS = ["date", "open", "high", "low", "close", "volume", "adjClose"]

    def setup_method(self) -> None:
        with patch.object(DataCore, "__init__", lambda self: None):
            self.dc = DataCore()
            self.dc._STANDARD_COLUMNS = DataCore._STANDARD_COLUMNS

    def test_empty_input(self) -> None:
        df = self.dc._normalize_dataframe([])
        assert list(df.columns) == self.EXPECTED_COLS
        assert df.empty

    def test_standard_tiingo_response(self) -> None:
        raw = [
            {
                "date": "2024-01-15T00:00:00+00:00",
                "open": 100.0,
                "high": 105.0,
                "low": 99.0,
                "close": 103.0,
                "volume": 1_000_000,
                "adjClose": 102.5,
            },
        ]
        df = self.dc._normalize_dataframe(raw)
        assert list(df.columns) == self.EXPECTED_COLS
        assert len(df) == 1
        assert df.iloc[0]["close"] == 103.0
        assert df.iloc[0]["volume"] == 1_000_000

    def test_missing_adjclose_falls_back_to_close(self) -> None:
        raw = [
            {
                "date": "2024-01-15T00:00:00+00:00",
                "open": 100.0,
                "high": 105.0,
                "low": 99.0,
                "close": 103.0,
                "volume": 500_000,
            },
        ]
        df = self.dc._normalize_dataframe(raw)
        assert df.iloc[0]["adjClose"] == 103.0

    def test_volume_coerced_to_int(self) -> None:
        raw = [
            {
                "date": "2024-01-15",
                "open": 1.0,
                "high": 2.0,
                "low": 0.5,
                "close": 1.5,
                "volume": 123.7,
                "adjClose": 1.5,
            },
        ]
        df = self.dc._normalize_dataframe(raw)
        assert df["volume"].dtype == "int64"


# ---------------------------------------------------------------------------
# get_historical
# ---------------------------------------------------------------------------

class TestGetHistorical:
    @pytest.fixture()
    def dc(self) -> DataCore:
        with patch.object(DataCore, "__init__", lambda self: None):
            core = DataCore()
            core._rest_enabled = True
            core._client = MagicMock()
            core._macro = None
            core._STANDARD_COLUMNS = DataCore._STANDARD_COLUMNS
            core._ws_subscriptions = {}
            core._ws_client = None
            return core

    @pytest.mark.asyncio
    async def test_returns_tiingo_data(self, dc: DataCore) -> None:
        raw = [
            {
                "date": "2024-01-15T00:00:00+00:00",
                "open": 100.0,
                "high": 105.0,
                "low": 99.0,
                "close": 103.0,
                "volume": 1_000_000,
                "adjClose": 102.5,
            },
        ]
        with patch(
            "backend.api.services.data_core.run_tiingo_sync",
            new_callable=AsyncMock,
            return_value=raw,
        ):
            result = await dc.get_historical(["AAPL"], "2024-01-01", "2024-01-31")
            assert "AAPL" in result
            df, source = result["AAPL"]
            assert source == "tiingo"
            assert len(df) == 1

    @pytest.mark.asyncio
    async def test_timeout_raises_tiingo_api_error(self, dc: DataCore) -> None:
        with patch(
            "backend.api.services.data_core.run_tiingo_sync",
            new_callable=AsyncMock,
            side_effect=asyncio.TimeoutError,
        ):
            with pytest.raises(TiingoAPIError) as exc_info:
                await dc.get_historical(["AAPL"], "2024-01-01", "2024-01-31")
            assert exc_info.value.status_code == 504

    @pytest.mark.asyncio
    async def test_fallback_to_macro_when_tiingo_returns_none(self, dc: DataCore) -> None:
        mock_macro = MagicMock()
        fallback_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-15"]),
                "open": [10.0],
                "high": [11.0],
                "low": [9.0],
                "close": [10.5],
                "volume": [500],
                "adjClose": [10.5],
            }
        )
        mock_macro.get_data = AsyncMock(return_value=fallback_df)
        dc._macro = mock_macro

        with patch(
            "backend.api.services.data_core.run_tiingo_sync",
            new_callable=AsyncMock,
            return_value=None,
        ):
            result = await dc.get_historical(["XYZ"], "2024-01-01", "2024-01-31")
            assert "XYZ" in result
            _, source = result["XYZ"]
            assert source == "macro"

    @pytest.mark.asyncio
    async def test_no_macro_raises_data_not_available(self, dc: DataCore) -> None:
        dc._macro = None
        with patch(
            "backend.api.services.data_core.run_tiingo_sync",
            new_callable=AsyncMock,
            return_value=None,
        ):
            with pytest.raises(DataNotAvailableError):
                await dc.get_historical(["NOPE"], "2024-01-01", "2024-01-31")

    @pytest.mark.asyncio
    async def test_rest_disabled_goes_to_macro(self, dc: DataCore) -> None:
        dc._rest_enabled = False
        mock_macro = MagicMock()
        fallback_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-15"]),
                "open": [10.0],
                "high": [11.0],
                "low": [9.0],
                "close": [10.5],
                "volume": [500],
                "adjClose": [10.5],
            }
        )
        mock_macro.get_data = AsyncMock(return_value=fallback_df)
        dc._macro = mock_macro

        result = await dc.get_historical(["FRED:GDP"], "2024-01-01", "2024-01-31")
        assert "FRED:GDP" in result
        _, source = result["FRED:GDP"]
        assert source == "macro"
