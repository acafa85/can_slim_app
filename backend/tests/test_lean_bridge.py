"""Unit tests for LeanDataBridge."""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path

from backend.api.services.lean_bridge import LeanDataBridge, InsufficientDataError


def _make_df(rows: int = 35) -> pd.DataFrame:
    """Create a normalized DataFrame with the given number of rows."""
    dates = pd.date_range("2024-01-01", periods=rows, freq="D")
    rng = np.random.default_rng(42)
    return pd.DataFrame({
        "date": dates,
        "open": rng.uniform(100, 200, rows),
        "high": rng.uniform(100, 200, rows),
        "low": rng.uniform(100, 200, rows),
        "close": rng.uniform(100, 200, rows),
        "volume": rng.integers(1000, 100000, rows),
        "adjClose": rng.uniform(100, 200, rows),
    })


class TestConvertToLeanCsv:
    def test_creates_file_at_correct_path(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(35)
        result = bridge.convert_to_lean_csv(df, "AAPL", tmp_path)
        assert result == tmp_path / "equity" / "usa" / "daily" / "aapl.csv"
        assert result.exists()

    def test_ticker_lowercase_in_filename(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(30)
        result = bridge.convert_to_lean_csv(df, "MSFT", tmp_path)
        assert result.name == "msft.csv"

    def test_csv_has_correct_columns(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(30)
        csv_path = bridge.convert_to_lean_csv(df, "GOOG", tmp_path)
        written = pd.read_csv(csv_path)
        assert list(written.columns) == ["Date", "Open", "High", "Low", "Close", "Volume"]

    def test_date_format_yyyymmdd_hhmm(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(30)
        csv_path = bridge.convert_to_lean_csv(df, "TSLA", tmp_path)
        written = pd.read_csv(csv_path)
        # Check first date matches expected format: "20240101 00:00"
        assert written["Date"].iloc[0] == "20240101 00:00"

    def test_raises_insufficient_data_below_30(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(29)
        with pytest.raises(InsufficientDataError) as exc_info:
            bridge.convert_to_lean_csv(df, "AAPL", tmp_path)
        assert exc_info.value.ticker == "AAPL"
        assert exc_info.value.rows == 29

    def test_exactly_30_rows_succeeds(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(30)
        result = bridge.convert_to_lean_csv(df, "SPY", tmp_path)
        assert result.exists()

    def test_empty_dataframe_raises(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(0)
        with pytest.raises(InsufficientDataError):
            bridge.convert_to_lean_csv(df, "AAPL", tmp_path)


class TestParseLeanCsv:
    def test_round_trip_numeric_equivalence(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(35)
        csv_path = bridge.convert_to_lean_csv(df, "AAPL", tmp_path)
        parsed = bridge.parse_lean_csv(csv_path)

        assert list(parsed.columns) == ["date", "open", "high", "low", "close", "volume"]
        np.testing.assert_allclose(parsed["open"].values, df["open"].values, atol=0.0001)
        np.testing.assert_allclose(parsed["high"].values, df["high"].values, atol=0.0001)
        np.testing.assert_allclose(parsed["low"].values, df["low"].values, atol=0.0001)
        np.testing.assert_allclose(parsed["close"].values, df["close"].values, atol=0.0001)

    def test_parsed_dates_match(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(30)
        csv_path = bridge.convert_to_lean_csv(df, "AAPL", tmp_path)
        parsed = bridge.parse_lean_csv(csv_path)
        # Dates should match at the day level
        original_dates = pd.to_datetime(df["date"]).dt.date
        parsed_dates = pd.to_datetime(parsed["date"]).dt.date
        assert list(original_dates) == list(parsed_dates)

    def test_parsed_has_correct_dtypes(self, tmp_path: Path) -> None:
        bridge = LeanDataBridge()
        df = _make_df(30)
        csv_path = bridge.convert_to_lean_csv(df, "AAPL", tmp_path)
        parsed = bridge.parse_lean_csv(csv_path)
        assert parsed["open"].dtype == np.float64
        assert parsed["high"].dtype == np.float64
        assert parsed["low"].dtype == np.float64
        assert parsed["close"].dtype == np.float64
        assert pd.api.types.is_datetime64_any_dtype(parsed["date"])
