"""Unit tests for typed exceptions defined in services."""

import pytest

from backend.api.services.data_core import TiingoAPIError
from backend.api.services.lean_bridge import InsufficientDataError
from backend.api.services.macro_adapter import DataNotAvailableError


class TestTiingoAPIError:
    def test_attributes(self) -> None:
        err = TiingoAPIError(status_code=502, message="Bad Gateway")
        assert err.status_code == 502
        assert err.message == "Bad Gateway"

    def test_str(self) -> None:
        err = TiingoAPIError(status_code=504, message="Timeout")
        assert "504" in str(err)
        assert "Timeout" in str(err)

    def test_is_exception(self) -> None:
        with pytest.raises(TiingoAPIError):
            raise TiingoAPIError(status_code=500, message="Internal")


class TestDataNotAvailableError:
    def test_attributes(self) -> None:
        err = DataNotAvailableError(ticker="FRED:GDP", provider="pandas-datareader")
        assert err.ticker == "FRED:GDP"
        assert err.provider == "pandas-datareader"

    def test_str(self) -> None:
        err = DataNotAvailableError(ticker="XYZ", provider="fred")
        assert "XYZ" in str(err)
        assert "fred" in str(err)

    def test_is_exception(self) -> None:
        with pytest.raises(DataNotAvailableError):
            raise DataNotAvailableError(ticker="ABC", provider="tiingo")


class TestInsufficientDataError:
    def test_attributes(self) -> None:
        err = InsufficientDataError(ticker="AAPL", rows=15)
        assert err.ticker == "AAPL"
        assert err.rows == 15

    def test_str(self) -> None:
        err = InsufficientDataError(ticker="MSFT", rows=5)
        assert "MSFT" in str(err)
        assert "5" in str(err)

    def test_is_exception(self) -> None:
        with pytest.raises(InsufficientDataError):
            raise InsufficientDataError(ticker="GOOG", rows=10)
