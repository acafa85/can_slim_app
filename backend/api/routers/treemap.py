"""Sector Treemap Router — FinViz-style market visualization with Mango.io quality scoring."""

import os
import logging
from typing import Any
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from datetime import datetime, timedelta

from backend.api.cache_warmer import get_cached
from src.api_clients.tiingo_client import TiingoClient

router = APIRouter()
logger = logging.getLogger(__name__)

TIINGO_KEY = os.getenv("TIINGO_API", "")

# Expanded institutional universe organized by GICS sectors
SECTOR_UNIVERSE = {
    "Technology": [
        "AAPL", "MSFT", "NVDA", "AVGO", "ORCL", "CRM", "ADBE", "CSCO", "INTC",
        "AMD", "QCOM", "TXN", "INTU", "NOW", "AMAT", "MU", "LRCX", "ADI", "KLAC",
        "NXPI", "MRVL", "SNPS", "CDNS", "FTNT", "PANW", "CRWD", "DDOG", "NET",
        "PLTR", "SMCI", "ARM", "ANET", "MDB", "SNOW", "ZS", "OKTA", "PATH", "U",
    ],
    "Healthcare": [
        "LLY", "UNH", "JNJ", "MRK", "ABBV", "TMO", "ABT", "DHR", "PFE", "AMGN",
        "GILD", "VRTX", "REGN", "ISRG", "BSX", "SYK", "MDT", "CI", "HUM", "ELV",
        "ZTS", "DXCM", "EW", "BDX", "BAX", "A", "IQV", "IDXX", "RMD", "MTD",
    ],
    "Financials": [
        "JPM", "V", "MA", "BAC", "WFC", "GS", "MS", "BLK", "SPGI", "C", "AXP",
        "SCHW", "CB", "MMC", "PGR", "AON", "TRV", "ALL", "AIG", "MET", "PRU",
        "USB", "PNC", "TFC", "COF", "DFS", "SYF", "ICE", "CME", "MCO", "MSCI",
        "COIN", "MSTR", "MARA", "RIOT", "HOOD", "SOFI", "UPST", "LC", "AFRM",
    ],
    "Consumer Discretionary": [
        "AMZN", "TSLA", "HD", "NKE", "MCD", "SBUX", "LOW", "TJX", "BKNG", "CMG",
        "MAR", "ABNB", "GM", "F", "RIVN", "LCID", "DKNG", "RBLX", "EBAY", "ETSY",
        "YUM", "DRI", "ORLY", "AZO", "AAP", "AAPL", "LULU", "ULTA", "ROST", "GPS",
        "MELI", "BABA", "JD", "PDD", "SE", "NIO", "XPEV", "LI", "TCEHY",
    ],
    "Communication Services": [
        "META", "GOOGL", "GOOG", "NFLX", "DIS", "CMCSA", "VZ", "T", "TMUS",
        "CHTR", "EA", "TTWO", "RBLX", "PINS", "SNAP", "MTCH", "BIDU", "NTES",
        "WB", "BILI", "IQ", "SPOT", "WMG", "LYV", "FOXA", "FOX", "PARA", "WBD",
    ],
    "Industrials": [
        "GE", "CAT", "BA", "HON", "UPS", "RTX", "LMT", "DE", "MMM", "EMR",
        "ETN", "ITW", "PH", "CMI", "GD", "NOC", "TDG", "LHX", "TXT", "ROK",
        "DOV", "IR", "XYL", "IEX", "FTV", "AME", "GNRC", "HUBB", "SNA", "SWK",
        "EOSE", "PCAR", "FAST", "ODFL", "CHRW", "EXPD", "JBHT",
    ],
    "Consumer Staples": [
        "PG", "KO", "PEP", "WMT", "COST", "PM", "MO", "MDLZ", "CL", "KMB",
        "GIS", "K", "HSY", "SYY", "TSN", "HRL", "CPB", "CAG", "STZ", "TAP",
        "CLX", "CHD", "EL", "ADM", "BG", "SJM", "KHC", "MNST", "DLTR", "DG",
        "ABEV", "NESN", "UL", "MC", "LVMUY",
    ],
    "Energy": [
        "XOM", "CVX", "COP", "SLB", "EOG", "PXD", "MPC", "VLO", "PSX", "OXY",
        "HAL", "BKR", "WMB", "KMI", "OKE", "LNG", "DVN", "FANG", "MRO", "APA",
        "HES", "CTRA", "EQT", "AR", "RRC", "SM", "MGY", "NOV", "FTI", "HP",
        "PBR", "SHEL", "BP", "TTE", "ENI", "EQNR",
    ],
    "Materials": [
        "LIN", "APD", "ECL", "SHW", "DD", "NEM", "FCX", "NUE", "VMC", "MLM",
        "PPG", "ALB", "CE", "IFF", "FMC", "MOS", "CF", "DOW", "EMN", "CTVA",
        "LYB", "RPM", "SEE", "AMCR", "IP", "WRK", "BALL", "AVY", "PKG", "CCK",
        "VALE", "SCCO", "BHP", "RIO", "AA",
    ],
    "Real Estate": [
        "PLD", "AMT", "CCI", "EQIX", "PSA", "WELL", "DLR", "O", "SBAC", "AVB",
        "EQR", "INVH", "ESS", "MAA", "UDR", "CPT", "ARE", "VTR", "PEAK", "HST",
        "REG", "FRT", "KIM", "SPG", "BXP", "VNO", "SLG", "MAC", "TCO", "SKT",
    ],
    "Utilities": [
        "NEE", "DUK", "SO", "D", "AEP", "EXC", "SRE", "XEL", "WEC", "ED",
        "ES", "PEG", "EIX", "PPL", "FE", "ETR", "CNP", "DTE", "AEE", "CMS",
        "NI", "LNT", "EVRG", "PNW", "ATO", "NWE", "OGE", "AVA", "BKH", "MDU",
    ],
}

# Sector ETF mapping for relative strength calculation
SECTOR_ETFS = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Financials": "XLF",
    "Consumer Discretionary": "XLY",
    "Communication Services": "XLC",
    "Industrials": "XLI",
    "Consumer Staples": "XLP",
    "Energy": "XLE",
    "Materials": "XLB",
    "Real Estate": "XLRE",
    "Utilities": "XLU",
}


def _get_tiingo() -> TiingoClient:
    if not TIINGO_KEY:
        raise HTTPException(status_code=503, detail="TIINGO_API no configurada")
    return TiingoClient(TIINGO_KEY)


def _calculate_quality_score(daily_metrics: dict, price_data: list) -> float:
    """
    Mango.io Quality Score (0-100):
    - ROE weight: 25% (profitability)
    - Revenue Growth: 20% (top-line expansion)
    - Earnings Growth: 20% (bottom-line expansion)
    - Net Margin: 15% (profitability quality)
    - Operating Margin: 10% (operational efficiency)
    - Momentum (price vs 50d avg): 10% (trend strength)
    """
    score = 0.0

    # ROE (0-25 points)
    roe = daily_metrics.get("roe", 0) or 0
    if roe > 30: score += 25
    elif roe > 20: score += 20
    elif roe > 15: score += 15
    elif roe > 10: score += 10
    elif roe > 5: score += 5

    # Revenue Growth (0-20 points)
    rev_growth = daily_metrics.get("revenueGrowth", 0) or 0
    if rev_growth > 30: score += 20
    elif rev_growth > 20: score += 16
    elif rev_growth > 10: score += 12
    elif rev_growth > 5: score += 8
    elif rev_growth > 0: score += 4

    # Earnings Growth (0-20 points)
    eps_growth = daily_metrics.get("earningsGrowth", 0) or 0
    if eps_growth > 30: score += 20
    elif eps_growth > 20: score += 16
    elif eps_growth > 10: score += 12
    elif eps_growth > 5: score += 8
    elif eps_growth > 0: score += 4

    # Net Margin (0-15 points)
    net_margin = daily_metrics.get("netMargin", 0) or 0
    if net_margin > 25: score += 15
    elif net_margin > 15: score += 12
    elif net_margin > 10: score += 9
    elif net_margin > 5: score += 6
    elif net_margin > 0: score += 3

    # Operating Margin (0-10 points)
    op_margin = daily_metrics.get("operatingMargin", 0) or 0
    if op_margin > 30: score += 10
    elif op_margin > 20: score += 8
    elif op_margin > 15: score += 6
    elif op_margin > 10: score += 4
    elif op_margin > 5: score += 2

    # Momentum (0-10 points) - price vs recent average
    if len(price_data) >= 10:
        recent_prices = [p.get("close", 0) for p in price_data[-10:]]
        if recent_prices and all(p > 0 for p in recent_prices):
            avg_price = sum(recent_prices) / len(recent_prices)
            current = recent_prices[-1]
            momentum = ((current - avg_price) / avg_price) * 100
            if momentum > 5: score += 10
            elif momentum > 2: score += 7
            elif momentum > 0: score += 4
            elif momentum > -2: score += 2

    return round(min(score, 100), 1)


def _calculate_momentum_score(price_data: list) -> dict:
    """Calculate momentum indicators for relative strength."""
    if len(price_data) < 50:
        return {"rs_1m": 0, "rs_3m": 0, "rs_6m": 0, "trend": "neutral"}

    closes = [p.get("close", 0) for p in price_data]
    closes = [c for c in closes if c > 0]

    if len(closes) < 50:
        return {"rs_1m": 0, "rs_3m": 0, "rs_6m": 0, "trend": "neutral"}

    current = closes[-1]

    # 1-month return
    rs_1m = ((current - closes[-21]) / closes[-21]) * 100 if len(closes) >= 21 else 0
    # 3-month return
    rs_3m = ((current - closes[-63]) / closes[-63]) * 100 if len(closes) >= 63 else 0
    # 6-month return
    rs_6m = ((current - closes[-126]) / closes[-126]) * 100 if len(closes) >= 126 else 0

    # Trend determination
    sma_20 = sum(closes[-20:]) / 20
    sma_50 = sum(closes[-50:]) / 50
    if current > sma_20 > sma_50:
        trend = "bullish"
    elif current < sma_20 < sma_50:
        trend = "bearish"
    else:
        trend = "neutral"

    return {
        "rs_1m": round(rs_1m, 2),
        "rs_3m": round(rs_3m, 2),
        "rs_6m": round(rs_6m, 2),
        "trend": trend,
    }


def _format_market_cap(mc: float) -> str:
    """Format market cap for display."""
    if not mc or mc <= 0:
        return "N/A"
    if mc >= 1e12:
        return f"${mc / 1e12:.2f}T"
    elif mc >= 1e9:
        return f"${mc / 1e9:.1f}B"
    elif mc >= 1e6:
        return f"${mc / 1e6:.1f}M"
    return f"${mc:,.0f}"


@router.get("/sector-treemap")
async def get_sector_treemap(
    metric: str = Query(default="change", description="Metric to visualize: change, quality, marketcap, volume, rs"),
    timeframe: str = Query(default="1D", description="Timeframe: 1D, 1W, 1M, 3M, 6M, 1Y"),
    min_quality: float = Query(default=0, description="Minimum quality score filter (0-100)"),
    sectors: str = Query(default="", description="Comma-separated sectors to include (empty = all)"),
):
    """
    Mango.io Sector Treemap — Optimized Cache-First version.
    """
    cache_key = f"treemap_{metric}_{timeframe}_{min_quality}_{sectors}"
    cached = get_cached(cache_key)
    if cached:
        return cached

    if not TIINGO_KEY:
        raise HTTPException(status_code=503, detail="TIINGO_API no configurada")

    try:
        # Use data from screener cache if available (very fast)
        screener_payload = get_cached("screener")
        screener_data = {item["ticker"].upper(): item for item in screener_payload["data"]} if screener_payload else {}
        
        client = _get_tiingo()
        selected_sectors = [s.strip() for s in sectors.split(",") if s.strip()] if sectors else list(SECTOR_UNIVERSE.keys())

        sectors_data = {}
        total_market_cap = 0

        # Collect tickers to process
        target_tickers = []
        ticker_to_sector = {}
        for sector in selected_sectors:
            for t in SECTOR_UNIVERSE.get(sector, []):
                target_tickers.append(t)
                ticker_to_sector[t] = sector

        # Bulk fetch quotes for tickers NOT in cache
        missing_tickers = [t for t in target_tickers if t not in screener_data]
        if missing_tickers:
            missing_quotes = await run_in_threadpool(client.get_bulk_quotes, missing_tickers)
            missing_metas = await run_in_threadpool(client.get_bulk_metadata, missing_tickers)
            for t in missing_tickers:
                q = missing_quotes.get(t, {})
                m = missing_metas.get(t, {})
                if q:
                    screener_data[t] = {
                        "ticker": t, "name": m.get("name", t), "price": q.get("price", 0),
                        "change_percent": q.get("change_percent", 0), "volume": q.get("volume", 0),
                        "market_cap": 0 # Will fetch if needed
                    }

        for ticker in target_tickers:
            item = screener_data.get(ticker)
            if not item: continue
            
            sector = ticker_to_sector.get(ticker, "Other")
            
            # Quality Score calculation using cached data
            quality_score = _calculate_quality_score(item, []) # Simplified calculation if price history missing
            if quality_score < min_quality: continue

            mc = item.get("market_cap") or 0
            
            # Determine color value
            if metric == "change": color_value = item.get("change_percent", 0)
            elif metric == "quality": color_value = quality_score
            elif metric == "marketcap": color_value = mc
            elif metric == "volume": color_value = item.get("volume", 0)
            else: color_value = item.get("change_percent", 0)

            stock_data = {
                "ticker": ticker,
                "name": item.get("name", ticker),
                "sector": sector,
                "price": item.get("price", 0),
                "change_percent": item.get("change_percent", 0),
                "market_cap": mc,
                "market_cap_formatted": _format_market_cap(mc),
                "quality_score": quality_score,
                "color_value": color_value,
                "canslim_pass": quality_score >= 50
            }

            if sector not in sectors_data:
                sectors_data[sector] = {"name": sector, "children": [], "total_market_cap": 0, "avg_change": 0, "stock_count": 0}

            sectors_data[sector]["children"].append(stock_data)
            sectors_data[sector]["total_market_cap"] += mc
            sectors_data[sector]["stock_count"] += 1
            total_market_cap += mc

        # Finalize averages
        for s_data in sectors_data.values():
            if s_data["children"]:
                s_data["avg_change"] = round(sum(c["change_percent"] for c in s_data["children"]) / len(s_data["children"]), 2)
                s_data["children"].sort(key=lambda x: x["market_cap"], reverse=True)

        result = {
            "sectors": list(sectors_data.values()),
            "total_market_cap": total_market_cap,
            "metric": metric,
            "timeframe": timeframe,
            "timestamp": datetime.now().isoformat(),
            "source": "tiingo_optimized"
        }
        
        from backend.api.cache_warmer import _set_cached
        _set_cached(cache_key, result)
        return result
    except Exception as e:
        logger.error(f"Treemap error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        client.close()


@router.get("/sectors")
async def get_available_sectors():
    """Return available sectors and their stock counts."""
    result = {}
    for sector, tickers in SECTOR_UNIVERSE.items():
        result[sector] = {
            "count": len(tickers),
            "etf": SECTOR_ETFS.get(sector, "N/A"),
        }
    return result
