"""DataCore service — centralized market data access via Tiingo REST and WebSocket IEX."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import pandas as pd
import websockets
from fastapi import WebSocket, WebSocketDisconnect

from src.api_clients.tiingo_client import TiingoClient
from backend.api.services.macro_adapter import DataNotAvailableError
from backend.api.tiingo_executor import run_tiingo_sync
from config import TIINGO_API_KEY, TIINGO_BULK_MAX_TICKERS

logger = logging.getLogger(__name__)


class TiingoAPIError(Exception):
    """Raised when the Tiingo REST API returns an HTTP error or times out."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"Tiingo API error {status_code}: {message}")


class DataCore:
    """Centralized market-data gateway.

    Provides historical OHLCV data via the Tiingo REST channel with automatic
    fallback to :class:`MacroAdapter` when Tiingo has no coverage.

    The WebSocket channel connects to Tiingo IEX for live tick data and
    implements fan-out: one upstream subscription per ticker, distributed
    to N frontend clients.
    """

    _STANDARD_COLUMNS: list[str] = [
        "date", "open", "high", "low", "close", "volume", "adjClose",
    ]

    # WebSocket reconnection backoff configuration
    WS_BACKOFF_BASE: float = 1.0       # base delay in seconds
    WS_BACKOFF_MAX: float = 60.0       # maximum delay in seconds
    WS_MAX_RETRIES: int = 10           # max reconnection attempts

    TIINGO_IEX_WS_URL: str = "wss://api.tiingo.com/iex"

    def __init__(self) -> None:
        self._rest_enabled: bool = True
        self._client: TiingoClient | None = None
        self._macro: Any | None = None

        # Lazy-load MacroAdapter (implemented in Task 5.1)
        try:
            from backend.api.services.macro_adapter import MacroAdapter
            self._macro = MacroAdapter()
        except (ImportError, AttributeError):
            logger.info("MacroAdapter not yet available; fallback disabled.")

        if not TIINGO_API_KEY:
            logger.warning(
                "TIINGO_API is empty — REST channel disabled; "
                "all requests will be routed to MacroAdapter."
            )
            self._rest_enabled = False
        else:
            # Persistent HTTP session (Keep-Alive) reused across all REST calls
            self._client = TiingoClient(TIINGO_API_KEY)

        # WebSocket channel — fan-out: ticker → set of connected frontend clients
        self._ws_subscriptions: dict[str, set[WebSocket]] = {}
        # Upstream Tiingo IEX connection (managed internally)
        self._ws_upstream: Any | None = None
        # Background task for the upstream listener loop
        self._ws_listener_task: asyncio.Task[None] | None = None
        # Lock to serialise subscribe/unsubscribe mutations
        self._ws_lock: asyncio.Lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _batch_tickers(self, tickers: list[str]) -> list[list[str]]:
        """Split *tickers* into batches of up to ``TIINGO_BULK_MAX_TICKERS``.

        Returns a list of lists where each inner list has at most
        ``TIINGO_BULK_MAX_TICKERS`` elements and the union of all batches
        equals the original list (preserving order).
        """
        batch_size: int = TIINGO_BULK_MAX_TICKERS
        return [
            tickers[i : i + batch_size]
            for i in range(0, len(tickers), batch_size)
        ]

    def _normalize_dataframe(self, raw_data: list[dict]) -> pd.DataFrame:
        """Convert a Tiingo REST response (``fmt='object'``) into a
        :class:`~pandas.DataFrame` with the standard columns:
        ``date``, ``open``, ``high``, ``low``, ``close``, ``volume``,
        ``adjClose``.
        """
        if not raw_data:
            return pd.DataFrame(columns=self._STANDARD_COLUMNS)

        df = pd.DataFrame(raw_data)

        # Map Tiingo field names to our standard schema
        rename_map: dict[str, str] = {}
        for col in self._STANDARD_COLUMNS:
            # Tiingo already uses these names; handle case-insensitive match
            lower_cols = {c.lower(): c for c in df.columns}
            if col.lower() in lower_cols and lower_cols[col.lower()] != col:
                rename_map[lower_cols[col.lower()]] = col

        if rename_map:
            df = df.rename(columns=rename_map)

        # Ensure 'date' is datetime
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce")

        # Fill missing adjClose with close if needed
        if "adjClose" not in df.columns and "close" in df.columns:
            df["adjClose"] = df["close"]

        # Ensure volume is integer-safe
        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype("int64")

        # Keep only standard columns (in order), filling any missing ones
        for col in self._STANDARD_COLUMNS:
            if col not in df.columns:
                df[col] = 0 if col != "date" else pd.NaT

        df = df[self._STANDARD_COLUMNS]
        return df

    # ------------------------------------------------------------------
    # Public API — REST channel
    # ------------------------------------------------------------------

    async def get_historical(
        self,
        tickers: list[str],
        start_date: str,
        end_date: str,
        frequency: str = "daily",
    ) -> dict[str, tuple[pd.DataFrame, str]]:
        """Fetch historical OHLCV data for *tickers*.

        Returns ``{ticker: (DataFrame_Normalizado, source)}`` where *source*
        is ``"tiingo"`` when data comes from the REST channel or the provider
        name returned by :class:`MacroAdapter` on fallback.

        The method batches tickers according to ``TIINGO_BULK_MAX_TICKERS``,
        requests data with ``fmt='object'`` for memory optimisation, and falls
        back to :class:`MacroAdapter` per-ticker when Tiingo returns no data.
        """
        results: dict[str, tuple[pd.DataFrame, str]] = {}
        tickers_upper = [t.strip().upper() for t in tickers]

        # --- Try Tiingo REST channel first (parallel via asyncio.gather) ---
        if self._rest_enabled and self._client is not None:
            async def _fetch_one(ticker_upper: str) -> tuple[str, list[dict] | None]:
                try:
                    raw = await run_tiingo_sync(
                        self._client.get_eod_prices,
                        ticker_upper,
                        start_date,
                        end_date,
                        frequency,
                    )
                    return ticker_upper, raw
                except asyncio.TimeoutError:
                    logger.error(
                        "Tiingo REST timeout (30s) for ticker %s", ticker_upper,
                    )
                    raise TiingoAPIError(
                        status_code=504,
                        message=f"Timeout fetching {ticker_upper} from Tiingo",
                    )
                except Exception as exc:
                    logger.error(
                        "Tiingo REST error for %s: %s", ticker_upper, exc,
                    )
                    return ticker_upper, None

            fetched = await asyncio.gather(*[_fetch_one(t) for t in tickers_upper])

            for ticker_upper, raw in fetched:
                if raw:
                    df = self._normalize_dataframe(raw)
                    results[ticker_upper] = (df, "tiingo")

        # --- Fallback to MacroAdapter for missing tickers ---
        missing = [t for t in tickers_upper if t not in results]
        for ticker_upper in missing:
            if self._macro is not None:
                try:
                    df = await self._macro.get_data(
                        ticker_upper, start_date, end_date,
                    )
                    results[ticker_upper] = (df, "macro")
                except DataNotAvailableError:
                    raise
                except Exception as exc:
                    logger.error(
                        "MacroAdapter error for %s: %s", ticker_upper, exc,
                    )
                    raise DataNotAvailableError(
                        ticker=ticker_upper, provider="macro",
                    )
            else:
                raise DataNotAvailableError(
                    ticker=ticker_upper, provider="tiingo",
                )

        return results

    # ------------------------------------------------------------------
    # Public API — WebSocket channel (IEX live prices)
    # ------------------------------------------------------------------

    @staticmethod
    def _calculate_backoff(attempt: int) -> float:
        """Return the reconnection delay for the given *attempt* number.

        Uses exponential backoff: ``min(2 ** attempt, 60)`` seconds,
        always ≥ 1 s and ≤ 60 s.
        """
        delay = min(2 ** attempt, DataCore.WS_BACKOFF_MAX)
        return max(delay, DataCore.WS_BACKOFF_BASE)

    async def subscribe_live(self, tickers: list[str], ws: WebSocket) -> None:
        """Subscribe a frontend WebSocket client to live ticks for *tickers*.

        Implements fan-out: if a ticker already has an upstream subscription,
        the new client is simply added to the set.  Otherwise a new upstream
        subscription message is sent to Tiingo IEX.
        """
        async with self._ws_lock:
            new_tickers: list[str] = []
            for raw_ticker in tickers:
                ticker = raw_ticker.strip().upper()
                if ticker not in self._ws_subscriptions:
                    self._ws_subscriptions[ticker] = set()
                    new_tickers.append(ticker)
                self._ws_subscriptions[ticker].add(ws)

            # Ensure the upstream connection is alive
            if self._ws_subscriptions and self._ws_listener_task is None:
                self._ws_listener_task = asyncio.create_task(
                    self._upstream_listener_loop()
                )
            elif new_tickers and self._ws_upstream is not None:
                # Send subscribe message for newly requested tickers
                await self._send_upstream_subscribe(new_tickers)

    async def unsubscribe(self, ws: WebSocket) -> None:
        """Remove *ws* from all ticker subscriptions.

        Cleans up tickers that no longer have any connected clients and
        tears down the upstream connection when no subscriptions remain.
        """
        async with self._ws_lock:
            empty_tickers: list[str] = []
            for ticker, clients in self._ws_subscriptions.items():
                clients.discard(ws)
                if not clients:
                    empty_tickers.append(ticker)

            for ticker in empty_tickers:
                del self._ws_subscriptions[ticker]

            # If no subscriptions remain, cancel the upstream listener
            if not self._ws_subscriptions:
                await self._close_upstream()

    # ------------------------------------------------------------------
    # Internal — upstream Tiingo IEX WebSocket management
    # ------------------------------------------------------------------

    async def _send_upstream_subscribe(self, tickers: list[str]) -> None:
        """Send a subscribe message to the upstream Tiingo IEX connection."""
        if self._ws_upstream is None:
            return
        subscribe_msg = json.dumps({
            "eventName": "subscribe",
            "authorization": TIINGO_API_KEY,
            "eventData": {"thresholdLevel": 5, "tickers": tickers},
        })
        try:
            await self._ws_upstream.send(subscribe_msg)
        except Exception as exc:
            logger.error("Failed to send upstream subscribe: %s", exc)

    async def _connect_upstream(self) -> bool:
        """Open a connection to Tiingo IEX WebSocket.

        Returns ``True`` on success, ``False`` on failure.
        """
        try:
            self._ws_upstream = await websockets.connect(self.TIINGO_IEX_WS_URL)
            # Subscribe to all currently tracked tickers
            all_tickers = list(self._ws_subscriptions.keys())
            if all_tickers:
                await self._send_upstream_subscribe(all_tickers)
            logger.info("Upstream Tiingo IEX WebSocket connected.")
            return True
        except Exception as exc:
            logger.error("Upstream WS connect failed: %s", exc)
            self._ws_upstream = None
            return False

    async def _close_upstream(self) -> None:
        """Close the upstream connection and cancel the listener task."""
        if self._ws_upstream is not None:
            try:
                await self._ws_upstream.close()
            except Exception:
                pass
            self._ws_upstream = None
        if self._ws_listener_task is not None:
            self._ws_listener_task.cancel()
            try:
                await self._ws_listener_task
            except (asyncio.CancelledError, Exception):
                pass
            self._ws_listener_task = None

    async def _upstream_listener_loop(self) -> None:
        """Main loop: connect to Tiingo IEX, read ticks, fan-out to clients.

        Implements automatic reconnection with exponential backoff.
        """
        attempt: int = 0

        while attempt < self.WS_MAX_RETRIES:
            connected = await self._connect_upstream()
            if not connected:
                delay = self._calculate_backoff(attempt)
                logger.warning(
                    "Upstream reconnect attempt %d/%d — waiting %.1fs",
                    attempt + 1, self.WS_MAX_RETRIES, delay,
                )
                await asyncio.sleep(delay)
                attempt += 1
                continue

            # Reset attempt counter on successful connection
            attempt = 0

            try:
                async for raw_message in self._ws_upstream:
                    await self._handle_upstream_message(raw_message)
            except websockets.ConnectionClosed:
                logger.warning("Upstream Tiingo IEX connection closed.")
            except asyncio.CancelledError:
                # Graceful shutdown
                await self._close_upstream()
                return
            except Exception as exc:
                logger.error("Upstream listener error: %s", exc)

            # Connection lost — enter reconnection loop
            self._ws_upstream = None
            delay = self._calculate_backoff(attempt)
            logger.warning(
                "Upstream reconnect attempt %d/%d — waiting %.1fs",
                attempt + 1, self.WS_MAX_RETRIES, delay,
            )
            await asyncio.sleep(delay)
            attempt += 1

        # Exhausted retries — notify all connected clients
        logger.error(
            "Exhausted %d reconnection attempts to Tiingo IEX.",
            self.WS_MAX_RETRIES,
        )
        error_payload = json.dumps({
            "type": "error",
            "message": "Connection lost",
        })
        await self._broadcast_to_all(error_payload)
        self._ws_listener_task = None

    async def _handle_upstream_message(self, raw_message: str | bytes) -> None:
        """Parse a Tiingo IEX message and fan-out to subscribed clients."""
        try:
            data = json.loads(raw_message)
        except (json.JSONDecodeError, TypeError):
            return

        # Tiingo IEX sends messages with messageType "A" for trade/quote data
        # The data array format: [messageType, ticker, date, ...]
        # We extract the relevant fields and normalise the payload.
        tick = self._parse_tiingo_iex_tick(data)
        if tick is None:
            return

        ticker = tick["ticker"]
        payload = json.dumps(tick)

        # Fan-out to all clients subscribed to this ticker
        async with self._ws_lock:
            clients = self._ws_subscriptions.get(ticker, set()).copy()

        stale: list[WebSocket] = []
        for client_ws in clients:
            try:
                await client_ws.send_text(payload)
            except (WebSocketDisconnect, RuntimeError, Exception):
                stale.append(client_ws)

        # Clean up disconnected clients
        if stale:
            async with self._ws_lock:
                for client_ws in stale:
                    for _ticker, subs in self._ws_subscriptions.items():
                        subs.discard(client_ws)

    @staticmethod
    def _parse_tiingo_iex_tick(data: dict | list) -> dict[str, Any] | None:
        """Extract a normalised tick payload from a Tiingo IEX message.

        Returns ``{"ticker", "price", "timestamp", "volume"}`` or ``None``
        if the message is not a trade update.
        """
        # Tiingo IEX sends {"messageType": "A", "data": [type, ticker, date, ...]}
        # type "T" = trade, "Q" = quote.  We forward trades.
        if isinstance(data, dict):
            msg_type = data.get("messageType")
            inner = data.get("data")
            if msg_type != "A" or not isinstance(inner, list) or len(inner) < 6:
                return None
            # inner: [type, ticker, date, exchange, size, price, ...]
            record_type = inner[0]
            if record_type != "T":
                return None
            return {
                "ticker": str(inner[1]).upper(),
                "price": float(inner[5]),
                "timestamp": str(inner[2]),
                "volume": int(inner[4]) if inner[4] is not None else 0,
            }
        return None

    async def _broadcast_to_all(self, payload: str) -> None:
        """Send *payload* to every connected frontend client."""
        async with self._ws_lock:
            all_clients: set[WebSocket] = set()
            for clients in self._ws_subscriptions.values():
                all_clients.update(clients)

        for client_ws in all_clients:
            try:
                await client_ws.send_text(payload)
            except Exception:
                pass
