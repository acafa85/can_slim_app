import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_tiingo():
    with patch("api.routers.ideas.tiingo") as mock:
        yield mock


class TestIdeasEndpoint:
    def test_ideas_without_tiingo(self):
        """Test that 503 is returned when Tiingo is not configured."""
        with patch("api.routers.ideas.tiingo", None):
            client = TestClient(app)
            response = client.get("/api/v1/ideas/")
            assert response.status_code == 503

    @patch("api.routers.ideas.tiingo")
    def test_ideas_returns_themes_structure(self, mock_tiingo, client):
        """Test that ideas endpoint returns proper themes structure."""
        mock_tiingo.get_top_iex_movers.return_value = []
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {}
        mock_tiingo.get_metadata.return_value = {"name": "Test Corp"}
        mock_tiingo.get_eod_prices.return_value = []

        response = client.get("/api/v1/ideas/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "themes" in data
        assert isinstance(data["themes"], list)
        assert "generated_at" in data

    @patch("api.routers.ideas.tiingo")
    def test_ideas_includes_all_static_themes(self, mock_tiingo, client):
        """Test that all 5 static themes are present."""
        mock_tiingo.get_top_iex_movers.return_value = []
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {}
        mock_tiingo.get_metadata.return_value = {"name": "Test Corp"}
        mock_tiingo.get_eod_prices.return_value = []

        response = client.get("/api/v1/ideas/")
        data = response.json()
        theme_ids = [t["id"] for t in data["themes"]]

        assert "ai_revolution" in theme_ids
        assert "nuclear_renaissance" in theme_ids
        assert "quality_compounders" in theme_ids
        assert "argentina_recovery" in theme_ids
        assert "weight_loss_drugs" in theme_ids

    @patch("api.routers.ideas.tiingo")
    def test_ideas_stock_structure(self, mock_tiingo, client):
        """Test that stock objects have required fields."""
        mock_tiingo.get_top_iex_movers.return_value = []
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {"marketCap": 1e12, "peRatio": 25}
        mock_tiingo.get_metadata.return_value = {"name": "NVIDIA Corp"}
        mock_tiingo.get_eod_prices.return_value = []

        response = client.get("/api/v1/ideas/")
        data = response.json()

        for theme in data["themes"]:
            for stock in theme["stocks"]:
                assert "ticker" in stock
                assert "name" in stock
                assert "price" in stock
                assert "change_pct" in stock
                assert "ytd_pct" in stock
                assert "marketCap" in stock
                assert "peRatio" in stock
                assert "image" in stock
                assert "reason" in stock
                assert "badge" in stock

    @patch("api.routers.ideas.tiingo")
    def test_trending_theme_when_movers_available(self, mock_tiingo, client):
        """Test that trending theme is included when IEX movers exist."""
        mock_tiingo.get_top_iex_movers.return_value = [
            {"ticker": "AAPL", "lastPrice": 175, "prevClose": 170, "volume": 50000000},
            {"ticker": "MSFT", "lastPrice": 370, "prevClose": 365, "volume": 20000000},
        ]
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {"marketCap": 1e12, "peRatio": 25}
        mock_tiingo.get_metadata.return_value = {"name": "Test Corp"}
        mock_tiingo.get_eod_prices.return_value = []

        response = client.get("/api/v1/ideas/")
        data = response.json()
        theme_ids = [t["id"] for t in data["themes"]]
        assert "trending_now" in theme_ids

    @patch("api.routers.ideas.tiingo")
    def test_trending_theme_absent_when_no_movers(self, mock_tiingo, client):
        """Test that trending theme is NOT included when no movers."""
        mock_tiingo.get_top_iex_movers.return_value = []
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {}
        mock_tiingo.get_metadata.return_value = {}
        mock_tiingo.get_eod_prices.return_value = []

        response = client.get("/api/v1/ideas/")
        data = response.json()
        theme_ids = [t["id"] for t in data["themes"]]
        assert "trending_now" not in theme_ids

    @patch("api.routers.ideas.tiingo")
    def test_ideas_error_handling(self, mock_tiingo, client):
        """Test that errors are handled gracefully."""
        mock_tiingo.get_top_iex_movers.side_effect = Exception("API Error")
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {}
        mock_tiingo.get_metadata.return_value = {}
        mock_tiingo.get_eod_prices.return_value = []

        response = client.get("/api/v1/ideas/")
        assert response.status_code == 200

    @patch("api.routers.ideas.tiingo")
    def test_cache_returns_cached_data(self, mock_tiingo, client):
        """Test that second request returns cached data within TTL."""
        mock_tiingo.get_top_iex_movers.return_value = []
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {}
        mock_tiingo.get_metadata.return_value = {}
        mock_tiingo.get_eod_prices.return_value = []

        response1 = client.get("/api/v1/ideas/")
        response2 = client.get("/api/v1/ideas/")

        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()


class TestThemesListEndpoint:
    def test_themes_list_returns_all_themes(self, client):
        """Test that themes list endpoint returns all theme metadata."""
        response = client.get("/api/v1/ideas/themes")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["themes"]) == 5
        for theme in data["themes"]:
            assert "id" in theme
            assert "icon" in theme
            assert "title" in theme
            assert "subtitle" in theme


class TestThemeStocksEndpoint:
    def test_theme_stocks_returns_tickers(self, client):
        """Test that theme stocks endpoint returns tickers for valid theme."""
        response = client.get("/api/v1/ideas/theme/ai_revolution/stocks")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "tickers" in data
        assert "NVDA" in data["tickers"]
        assert "MSFT" in data["tickers"]

    def test_theme_stocks_returns_404_for_invalid_theme(self, client):
        """Test that 404 is returned for invalid theme ID."""
        response = client.get("/api/v1/ideas/theme/invalid_theme/stocks")
        assert response.status_code == 404


class TestYTDCalculation:
    @patch("api.routers.ideas.tiingo")
    def test_ytd_calculated_from_eod_prices(self, mock_tiingo, client):
        """Test that YTD is calculated from EOD prices when available."""
        mock_tiingo.get_top_iex_movers.return_value = []
        mock_tiingo.get_bulk_iex_quotes.return_value = {}
        mock_tiingo.get_logo_url.return_value = ""
        mock_tiingo.get_fundamentals_daily_latest.return_value = {}
        mock_tiingo.get_metadata.return_value = {"name": "Test"}
        mock_tiingo.get_eod_prices.return_value = [
            {"date": "2024-01-02", "close": 100, "adjClose": 100},
            {"date": "2024-12-15", "close": 120, "adjClose": 120},
        ]

        response = client.get("/api/v1/ideas/")
        assert response.status_code == 200
        data = response.json()

        for theme in data["themes"]:
            for stock in theme["stocks"]:
                if stock["ticker"] == "V":
                    assert stock["ytd_pct"] > 0
                    break


if __name__ == "__main__":
    pytest.main([__file__, "-v"])