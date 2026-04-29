"""Unit tests for backend.api.sanitizers module."""

import math

import pytest

from backend.api.sanitizers import sanitize_float, sanitize_ticker


# ---------------------------------------------------------------------------
# sanitize_float
# ---------------------------------------------------------------------------

class TestSanitizeFloat:
    def test_none_returns_none(self):
        assert sanitize_float(None) is None

    def test_nan_returns_none(self):
        assert sanitize_float(float("nan")) is None

    def test_positive_infinity_returns_none(self):
        assert sanitize_float(float("inf")) is None

    def test_negative_infinity_returns_none(self):
        assert sanitize_float(float("-inf")) is None

    def test_finite_float_unchanged(self):
        assert sanitize_float(3.14) == 3.14

    def test_zero(self):
        assert sanitize_float(0) == 0.0

    def test_negative_float(self):
        assert sanitize_float(-42.5) == -42.5

    def test_integer_converted_to_float(self):
        result = sanitize_float(7)
        assert result == 7.0
        assert isinstance(result, float)

    def test_string_number_converted(self):
        assert sanitize_float("123.45") == 123.45

    def test_invalid_string_returns_none(self):
        assert sanitize_float("not_a_number") is None

    def test_empty_string_returns_none(self):
        assert sanitize_float("") is None

    def test_list_returns_none(self):
        assert sanitize_float([1, 2]) is None

    def test_math_nan_returns_none(self):
        assert sanitize_float(math.nan) is None

    def test_math_inf_returns_none(self):
        assert sanitize_float(math.inf) is None


# ---------------------------------------------------------------------------
# sanitize_ticker
# ---------------------------------------------------------------------------

class TestSanitizeTicker:
    def test_basic_uppercase(self):
        assert sanitize_ticker("aapl") == "AAPL"

    def test_strips_whitespace(self):
        assert sanitize_ticker("  MSFT  ") == "MSFT"

    def test_limits_to_10_chars(self):
        assert sanitize_ticker("ABCDEFGHIJKLM") == "ABCDEFGHIJ"

    def test_removes_special_characters(self):
        assert sanitize_ticker("AA!@#PL") == "AAPL"

    def test_preserves_dot(self):
        assert sanitize_ticker("BRK.B") == "BRK.B"

    def test_preserves_hyphen(self):
        assert sanitize_ticker("BF-B") == "BF-B"

    def test_removes_spaces_inside(self):
        assert sanitize_ticker("AA PL") == "AAPL"

    def test_empty_string(self):
        assert sanitize_ticker("") == ""

    def test_only_invalid_chars(self):
        assert sanitize_ticker("!@#$%^&*()") == ""

    def test_mixed_case_with_numbers(self):
        assert sanitize_ticker("spy3x") == "SPY3X"

    def test_unicode_removed(self):
        assert sanitize_ticker("ÁÀPLé") == "PL"

    def test_tabs_and_newlines_stripped(self):
        assert sanitize_ticker("\tAAPL\n") == "AAPL"
