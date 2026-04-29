"""Unit tests for DataCore WebSocket channel (subscribe, unsubscribe, fan-out, backoff)."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.api.services.data_core import DataCore


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_dc() -> DataCore:
    """Create a DataCore with __init__ bypassed, then set WS-related attrs."""
    with patch.object(DataCore, "__init__", lambda self: None):
        dc = DataCore()
    dc._ws_subscriptions = {}
    dc._ws_upstream = None
    dc._ws_listener_task = None
    dc._ws_lock = asyncio.Lock()
    dc._rest_enabled = False
    dc._client = None
    dc._macro = None
    dc._STANDARD_COLUMNS = DataCore._STANDARD_COLUMNS
    return dc


def _mock_ws() -> MagicMock:
    """Return a mock FastAPI WebSocket with async send_text."""
    ws = MagicMock()
    ws.send_text = AsyncMock()
    return ws


# ---------------------------------------------------------------------------
# _calculate_backoff
# ---------------------------------------------------------------------------

class TestCalculateBackoff:
    def test_attempt_zero(self) -> None:
        assert DataCore._calculate_backoff(0) == 1.0  # 2^0 = 1

    def test_attempt_one(self) -> None:
        assert DataCore._calculate_backoff(1) == 2.0  # 2^1 = 2

    def test_attempt_five(self) -> None:
        assert DataCore._calculate_backoff(5) == 32.0  # 2^5 = 32

    def test_attempt_six_capped(self) -> None:
        assert DataCore._calculate_backoff(6) == 60.0  # 2^6 = 64 → capped at 60

    def test_large_attempt_capped(self) -> None:
        assert DataCore._calculate_backoff(20) == 60.0

    def test_always_at_least_base(self) -> None:
        for n in range(21):
            delay = DataCore._calculate_backoff(n)
            assert delay >= DataCore.WS_BACKOFF_BASE
            assert delay <= DataCore.WS_BACKOFF_MAX


# ---------------------------------------------------------------------------
# _parse_tiingo_iex_tick
# ---------------------------------------------------------------------------

class TestParseTiingoIexTick:
    def test_valid_trade_message(self) -> None:
        data = {
            "messageType": "A",
            "data": ["T", "aapl", "2024-01-15T14:30:00Z", "NASDAQ", 1234, 178.52],
        }
        tick = DataCore._parse_tiingo_iex_tick(data)
        assert tick is not None
        assert tick["ticker"] == "AAPL"
        assert tick["price"] == 178.52
        assert tick["timestamp"] == "2024-01-15T14:30:00Z"
        assert tick["volume"] == 1234

    def test_quote_message_ignored(self) -> None:
        data = {
            "messageType": "A",
            "data": ["Q", "aapl", "2024-01-15T14:30:00Z", "NASDAQ", 100, 178.0],
        }
        assert DataCore._parse_tiingo_iex_tick(data) is None

    def test_non_a_message_ignored(self) -> None:
        data = {"messageType": "H", "data": []}
        assert DataCore._parse_tiingo_iex_tick(data) is None

    def test_short_data_array_ignored(self) -> None:
        data = {"messageType": "A", "data": ["T", "aapl"]}
        assert DataCore._parse_tiingo_iex_tick(data) is None

    def test_list_input_returns_none(self) -> None:
        assert DataCore._parse_tiingo_iex_tick([1, 2, 3]) is None

    def test_volume_none_defaults_to_zero(self) -> None:
        data = {
            "messageType": "A",
            "data": ["T", "MSFT", "2024-01-15T14:30:00Z", "NYSE", None, 400.0],
        }
        tick = DataCore._parse_tiingo_iex_tick(data)
        assert tick is not None
        assert tick["volume"] == 0


# ---------------------------------------------------------------------------
# subscribe_live
# ---------------------------------------------------------------------------

class TestSubscribeLive:
    @pytest.mark.asyncio
    async def test_adds_client_to_subscriptions(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        # Patch _upstream_listener_loop to avoid real connection
        dc._upstream_listener_loop = AsyncMock()
        with patch("asyncio.create_task") as mock_task:
            mock_task.return_value = MagicMock()
            await dc.subscribe_live(["AAPL", "MSFT"], ws)

        assert "AAPL" in dc._ws_subscriptions
        assert "MSFT" in dc._ws_subscriptions
        assert ws in dc._ws_subscriptions["AAPL"]
        assert ws in dc._ws_subscriptions["MSFT"]

    @pytest.mark.asyncio
    async def test_fan_out_multiple_clients_same_ticker(self) -> None:
        dc = _make_dc()
        ws1 = _mock_ws()
        ws2 = _mock_ws()
        dc._upstream_listener_loop = AsyncMock()
        with patch("asyncio.create_task") as mock_task:
            mock_task.return_value = MagicMock()
            await dc.subscribe_live(["AAPL"], ws1)
            await dc.subscribe_live(["AAPL"], ws2)

        assert len(dc._ws_subscriptions["AAPL"]) == 2
        assert ws1 in dc._ws_subscriptions["AAPL"]
        assert ws2 in dc._ws_subscriptions["AAPL"]

    @pytest.mark.asyncio
    async def test_normalises_ticker_to_uppercase(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        dc._upstream_listener_loop = AsyncMock()
        with patch("asyncio.create_task") as mock_task:
            mock_task.return_value = MagicMock()
            await dc.subscribe_live(["aapl", " msft "], ws)

        assert "AAPL" in dc._ws_subscriptions
        assert "MSFT" in dc._ws_subscriptions

    @pytest.mark.asyncio
    async def test_starts_listener_task_on_first_subscribe(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        dc._upstream_listener_loop = AsyncMock()
        with patch("asyncio.create_task") as mock_task:
            mock_task.return_value = MagicMock()
            await dc.subscribe_live(["AAPL"], ws)
            mock_task.assert_called_once()

    @pytest.mark.asyncio
    async def test_sends_upstream_subscribe_for_new_tickers(self) -> None:
        dc = _make_dc()
        ws1 = _mock_ws()
        ws2 = _mock_ws()
        # Simulate an already-running upstream
        dc._ws_upstream = MagicMock()
        dc._ws_upstream.send = AsyncMock()
        dc._ws_listener_task = MagicMock()  # pretend task is running
        dc._ws_subscriptions["AAPL"] = {ws1}

        await dc.subscribe_live(["GOOG"], ws2)

        # Should have sent subscribe for GOOG
        dc._ws_upstream.send.assert_called_once()
        sent = json.loads(dc._ws_upstream.send.call_args[0][0])
        assert sent["eventName"] == "subscribe"
        assert "GOOG" in sent["eventData"]["tickers"]


# ---------------------------------------------------------------------------
# unsubscribe
# ---------------------------------------------------------------------------

class TestUnsubscribe:
    @pytest.mark.asyncio
    async def test_removes_client_from_all_tickers(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        dc._ws_subscriptions = {"AAPL": {ws}, "MSFT": {ws}}

        await dc.unsubscribe(ws)

        assert "AAPL" not in dc._ws_subscriptions
        assert "MSFT" not in dc._ws_subscriptions

    @pytest.mark.asyncio
    async def test_keeps_other_clients(self) -> None:
        dc = _make_dc()
        ws1 = _mock_ws()
        ws2 = _mock_ws()
        dc._ws_subscriptions = {"AAPL": {ws1, ws2}}

        await dc.unsubscribe(ws1)

        assert "AAPL" in dc._ws_subscriptions
        assert ws2 in dc._ws_subscriptions["AAPL"]
        assert ws1 not in dc._ws_subscriptions["AAPL"]

    @pytest.mark.asyncio
    async def test_closes_upstream_when_no_subscriptions(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        dc._ws_subscriptions = {"AAPL": {ws}}
        dc._ws_upstream = MagicMock()
        dc._ws_upstream.close = AsyncMock()
        task = MagicMock()
        task.cancel = MagicMock()
        dc._ws_listener_task = task

        await dc.unsubscribe(ws)

        assert dc._ws_upstream is None
        assert dc._ws_subscriptions == {}

    @pytest.mark.asyncio
    async def test_unsubscribe_nonexistent_client_is_noop(self) -> None:
        dc = _make_dc()
        ws1 = _mock_ws()
        ws2 = _mock_ws()
        dc._ws_subscriptions = {"AAPL": {ws1}}

        await dc.unsubscribe(ws2)

        assert ws1 in dc._ws_subscriptions["AAPL"]


# ---------------------------------------------------------------------------
# _handle_upstream_message — fan-out
# ---------------------------------------------------------------------------

class TestHandleUpstreamMessage:
    @pytest.mark.asyncio
    async def test_forwards_trade_tick_to_subscribed_clients(self) -> None:
        dc = _make_dc()
        ws1 = _mock_ws()
        ws2 = _mock_ws()
        dc._ws_subscriptions = {"AAPL": {ws1, ws2}}

        msg = json.dumps({
            "messageType": "A",
            "data": ["T", "AAPL", "2024-01-15T14:30:00Z", "NASDAQ", 500, 178.52],
        })
        await dc._handle_upstream_message(msg)

        expected = {
            "ticker": "AAPL",
            "price": 178.52,
            "timestamp": "2024-01-15T14:30:00Z",
            "volume": 500,
        }
        for ws in (ws1, ws2):
            ws.send_text.assert_called_once()
            sent = json.loads(ws.send_text.call_args[0][0])
            assert sent == expected

    @pytest.mark.asyncio
    async def test_does_not_forward_to_unsubscribed_ticker(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        dc._ws_subscriptions = {"MSFT": {ws}}

        msg = json.dumps({
            "messageType": "A",
            "data": ["T", "AAPL", "2024-01-15T14:30:00Z", "NASDAQ", 500, 178.52],
        })
        await dc._handle_upstream_message(msg)

        ws.send_text.assert_not_called()

    @pytest.mark.asyncio
    async def test_invalid_json_is_silently_ignored(self) -> None:
        dc = _make_dc()
        dc._ws_subscriptions = {"AAPL": {_mock_ws()}}
        # Should not raise
        await dc._handle_upstream_message("not-json{{{")

    @pytest.mark.asyncio
    async def test_stale_client_removed_on_send_error(self) -> None:
        dc = _make_dc()
        ws_good = _mock_ws()
        ws_bad = _mock_ws()
        ws_bad.send_text = AsyncMock(side_effect=RuntimeError("closed"))
        dc._ws_subscriptions = {"AAPL": {ws_good, ws_bad}}

        msg = json.dumps({
            "messageType": "A",
            "data": ["T", "AAPL", "2024-01-15T14:30:00Z", "NASDAQ", 500, 178.52],
        })
        await dc._handle_upstream_message(msg)

        # The bad client should have been removed
        assert ws_bad not in dc._ws_subscriptions["AAPL"]
        assert ws_good in dc._ws_subscriptions["AAPL"]


# ---------------------------------------------------------------------------
# _broadcast_to_all
# ---------------------------------------------------------------------------

class TestBroadcastToAll:
    @pytest.mark.asyncio
    async def test_sends_to_all_unique_clients(self) -> None:
        dc = _make_dc()
        ws1 = _mock_ws()
        ws2 = _mock_ws()
        dc._ws_subscriptions = {"AAPL": {ws1}, "MSFT": {ws1, ws2}}

        await dc._broadcast_to_all('{"type":"error","message":"Connection lost"}')

        ws1.send_text.assert_called_once()
        ws2.send_text.assert_called_once()

    @pytest.mark.asyncio
    async def test_tolerates_send_failure(self) -> None:
        dc = _make_dc()
        ws = _mock_ws()
        ws.send_text = AsyncMock(side_effect=RuntimeError("gone"))
        dc._ws_subscriptions = {"AAPL": {ws}}

        # Should not raise
        await dc._broadcast_to_all('{"type":"error","message":"Connection lost"}')
