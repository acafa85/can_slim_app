"""Macro data adapter — fallback provider using pandas-datareader (FRED, etc.)."""

from __future__ import annotations

import asyncio
import logging

import pandas as pd
import pandas_datareader.data as web

logger = logging.getLogger(__name__)

# Prefix used to identify FRED series in ticker strings
_FRED_PREFIX: str = "FRED:"

# Standard columns expected in every normalised DataFrame
_STANDARD_COLUMNS: list[str] = [
    "date", "open", "high", "low", "close", "volume", "adjClose",
]


class DataNotAvailableError(Exception):
    """Raised when neither Tiingo nor the fallback provider has data for a ticker."""

    def __init__(self, ticker: str, provider: str) -> None:
        self.ticker = ticker
        self.provider = provider
        super().__init__(
            f"Data not available for ticker '{ticker}' from provider '{provider}'"
        )


class MacroAdapter:
    """Fallback data provider using ``pandas-datareader``.

    Supports FRED series (tickers prefixed with ``FRED:``) and generic
    ``pandas-datareader`` sources.  All output is normalised to the
    standard 7-column DataFrame format used throughout the system.
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def get_data(
        self,
        ticker: str,
        start_date: str,
        end_date: str,
    ) -> pd.DataFrame:
        """Fetch data for *ticker* between *start_date* and *end_date*.

        If *ticker* starts with ``FRED:`` the FRED data source is used;
        otherwise a generic ``pandas-datareader`` call is attempted.

        Returns a :class:`~pandas.DataFrame` with the standard columns:
        ``date``, ``open``, ``high``, ``low``, ``close``, ``volume``,
        ``adjClose``.

        Raises:
            DataNotAvailableError: When no data can be retrieved from the
                selected provider.
        """
        is_fred: bool = ticker.upper().startswith(_FRED_PREFIX)

        if is_fred:
            symbol: str = ticker[len(_FRED_PREFIX):]
            provider: str = "fred"
        else:
            symbol = ticker
            provider = "pandas-datareader"

        try:
            raw_df: pd.DataFrame = await asyncio.to_thread(
                self._fetch_sync, symbol, start_date, end_date, provider,
            )
        except Exception as exc:
            logger.error(
                "MacroAdapter failed for %s (provider=%s): %s",
                ticker, provider, exc,
            )
            raise DataNotAvailableError(ticker=ticker, provider=provider) from exc

        if raw_df is None or raw_df.empty:
            raise DataNotAvailableError(ticker=ticker, provider=provider)

        return self._normalize(raw_df, is_fred)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _fetch_sync(
        symbol: str,
        start_date: str,
        end_date: str,
        provider: str,
    ) -> pd.DataFrame:
        """Synchronous wrapper around ``pandas_datareader.data.DataReader``.

        Called via :func:`asyncio.to_thread` so the event loop is never
        blocked.
        """
        if provider == "fred":
            return web.DataReader(symbol, "fred", start=start_date, end=end_date)
        # Generic pandas-datareader source (e.g. stooq, yahoo, etc.)
        return web.DataReader(symbol, "stooq", start=start_date, end=end_date)

    @staticmethod
    def _normalize(df: pd.DataFrame, is_fred: bool) -> pd.DataFrame:
        """Normalise *df* to the standard 7-column format.

        For FRED data the single value column is mapped to ``close`` and
        ``adjClose``; ``open``, ``high``, ``low`` are set to the same
        value and ``volume`` is 0.

        For generic sources the existing OHLCV columns are mapped where
        available.
        """
        result = pd.DataFrame()

        if is_fred:
            # FRED DataReader returns a DataFrame indexed by date with one
            # or more value columns.  We take the first value column.
            value_col: str = df.columns[0]
            values: pd.Series = df[value_col].astype(float)

            result["date"] = pd.to_datetime(df.index, utc=True, errors="coerce")
            result["open"] = values.values
            result["high"] = values.values
            result["low"] = values.values
            result["close"] = values.values
            result["volume"] = 0
            result["adjClose"] = values.values
        else:
            # Generic source — try to map common column names
            col_map: dict[str, str] = {c.lower(): c for c in df.columns}

            # Use the index as date if it looks like a DatetimeIndex
            if isinstance(df.index, pd.DatetimeIndex):
                result["date"] = pd.to_datetime(df.index, utc=True, errors="coerce")
            elif "date" in col_map:
                result["date"] = pd.to_datetime(
                    df[col_map["date"]], utc=True, errors="coerce",
                )
            else:
                result["date"] = pd.to_datetime(df.index, utc=True, errors="coerce")

            for std_col in ("open", "high", "low", "close", "volume"):
                if std_col in col_map:
                    result[std_col] = df[col_map[std_col]].values
                else:
                    result[std_col] = 0

            # adjClose: prefer explicit column, fall back to close
            if "adjclose" in col_map:
                result["adjClose"] = df[col_map["adjclose"]].values
            elif "close" in col_map:
                result["adjClose"] = df[col_map["close"]].values
            else:
                result["adjClose"] = 0

        # Ensure volume is int
        result["volume"] = pd.to_numeric(
            result["volume"], errors="coerce",
        ).fillna(0).astype("int64")

        # Guarantee column order
        result = result[_STANDARD_COLUMNS]
        result = result.reset_index(drop=True)
        return result
