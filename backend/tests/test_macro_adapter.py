"""Unit tests for MacroAdapter."""

from __future__ import annotations

import asyncio
from unittest.mock import patch, MagicMock

import pandas as pd
import pytest

from backend.api.services.macro_adapter import (
    DataNotAvailableError,
    MacroAdapter,
    _STANDARD_COLUMNS,
)


@pytest.fixture
def adapter() -> MacroAdapter:
    return MacroAdapter()


# ------------------------------------------------------------------
# FRED prefix detection
# ------------------------------------------------------------------

class TestFredPrefixDetection:
    """Verify that the FRED: prefix is correctly detected and stripped."""

    def test_fred_prefix_detected(self, adapter: MacroAdapter) -> None:
        """Ticker starting with FRED: should use fred provider."""
        fred_df = pd.DataFrame(
            {"GDP": [100.0, 101.0, 102.0]},
            index=pd.date_range("2023-01-01", periods=3, freq="MS"),
        )
        with patch.object(MacroAdapter, "_fetch_sync", return_value=fred_df):
            result = asyncio.get_event_loop().run_until_complete(
                adapter.get_data("FRED:GDP", "2023-01-01", "2023-03-01")
            )
        assert list(result.columns) == _STANDARD_COLUMNS
        assert (result["close"] == result["adjClose"]).all()
        assert (result["volume"] == 0).all()

    def test_fred_prefix_case_insensitive(self, adapter: MacroAdapter) -> None:
        """fred: prefix (lowercase) should also be detected."""
        fred_df = pd.DataFrame(
            {"UNRATE": [3.5, 3.6]},
            index=pd.date_range("2023-01-01", periods=2, freq="MS"),
        )
        with patch.object(MacroAdapter, "_fetch_sync", return_value=fred_df):
            result = asyncio.get_event_loop().run_until_complete(
                adapter.get_data("fred:UNRATE", "2023-01-01", "2023-02-01")
            )
        assert list(result.columns) == _STANDARD_COLUMNS

    def test_non_fred_ticker(self, adapter: MacroAdapter) -> None:
        """Ticker without FRED: prefix should use generic provider."""
        generic_df = pd.DataFrame(
            {
                "Open": [100.0],
                "High": [105.0],
                "Low": [99.0],
                "Close": [103.0],
                "Volume": [1000],
            },
            index=pd.DatetimeIndex(["2023-01-01"]),
        )
        with patch.object(MacroAdapter, "_fetch_sync", return_value=generic_df):
            result = asyncio.get_event_loop().run_until_complete(
                adapter.get_data("AAPL", "2023-01-01", "2023-01-01")
            )
        assert list(result.columns) == _STANDARD_COLUMNS
        assert result["close"].iloc[0] == 103.0


# ------------------------------------------------------------------
# Normalization
# ------------------------------------------------------------------

class TestNormalization:
    """Verify DataFrame normalization produces the standard 7 columns."""

    def test_fred_normalization_maps_value_to_all_price_cols(self) -> None:
        """FRED single-value column should be mapped to open/high/low/close/adjClose."""
        df = pd.DataFrame(
            {"CPI": [250.5, 251.0, 251.5]},
            index=pd.date_range("2023-01-01", periods=3, freq="MS"),
        )
        result = MacroAdapter._normalize(df, is_fred=True)
        assert list(result.columns) == _STANDARD_COLUMNS
        for col in ("open", "high", "low", "close", "adjClose"):
            assert (result[col] == df["CPI"].values).all()
        assert (result["volume"] == 0).all()

    def test_generic_normalization_preserves_ohlcv(self) -> None:
        """Generic source with standard OHLCV columns should be preserved."""
        df = pd.DataFrame(
            {
                "Open": [10.0, 11.0],
                "High": [12.0, 13.0],
                "Low": [9.0, 10.0],
                "Close": [11.0, 12.0],
                "Volume": [500, 600],
            },
            index=pd.DatetimeIndex(["2023-01-01", "2023-01-02"]),
        )
        result = MacroAdapter._normalize(df, is_fred=False)
        assert list(result.columns) == _STANDARD_COLUMNS
        assert result["open"].iloc[0] == 10.0
        assert result["high"].iloc[1] == 13.0
        assert result["volume"].iloc[0] == 500
        # adjClose falls back to close when no adjclose column
        assert result["adjClose"].iloc[0] == 11.0

    def test_normalization_with_missing_columns(self) -> None:
        """Missing columns should default to 0."""
        df = pd.DataFrame(
            {"Close": [100.0]},
            index=pd.DatetimeIndex(["2023-06-01"]),
        )
        result = MacroAdapter._normalize(df, is_fred=False)
        assert list(result.columns) == _STANDARD_COLUMNS
        assert result["open"].iloc[0] == 0
        assert result["volume"].iloc[0] == 0
        assert result["close"].iloc[0] == 100.0


# ------------------------------------------------------------------
# Error handling
# ------------------------------------------------------------------

class TestErrorHandling:
    """Verify DataNotAvailableError is raised correctly."""

    def test_empty_dataframe_raises(self, adapter: MacroAdapter) -> None:
        """Empty DataFrame from provider should raise DataNotAvailableError."""
        with patch.object(MacroAdapter, "_fetch_sync", return_value=pd.DataFrame()):
            with pytest.raises(DataNotAvailableError) as exc_info:
                asyncio.get_event_loop().run_until_complete(
                    adapter.get_data("FRED:FAKE", "2023-01-01", "2023-12-31")
                )
            assert exc_info.value.ticker == "FRED:FAKE"
            assert exc_info.value.provider == "fred"

    def test_fetch_exception_raises(self, adapter: MacroAdapter) -> None:
        """Exception during fetch should raise DataNotAvailableError."""
        with patch.object(
            MacroAdapter, "_fetch_sync", side_effect=Exception("network error")
        ):
            with pytest.raises(DataNotAvailableError) as exc_info:
                asyncio.get_event_loop().run_until_complete(
                    adapter.get_data("AAPL", "2023-01-01", "2023-12-31")
                )
            assert exc_info.value.ticker == "AAPL"
            assert exc_info.value.provider == "pandas-datareader"
