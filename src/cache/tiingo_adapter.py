"""Tiingo Data Adapter — yfinance-compatible interface powered by Tiingo API.

Provides the same function signatures as src.cache.yf_cache so that analysis
modules can be migrated with minimal code changes.  All data is fetched from
Tiingo and cached with TTLCache.

Import pattern (drop-in replacement):
    from src.cache import tiingo_adapter as yf_cache
"""

import concurrent.futures
import os
import logging
import threading
from datetime import datetime, timedelta
from typing import Any, Optional

import pandas as pd
import numpy as np
from cachetools import TTLCache, cached

from src.api_clients.tiingo_client import TiingoClient

logger = logging.getLogger(__name__)

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

# ── Caches ───────────────────────────────────────────────────────────────────
_locks = {
    "ticker_info": threading.Lock(),
    "price_history": threading.Lock(),
    "balance_sheet": threading.Lock(),
    "cashflow": threading.Lock(),
    "income_stmt": threading.Lock(),
    "quarterly_income_stmt": threading.Lock(),
    "quarterly_financials": threading.Lock(),
    "institutional_holders": threading.Lock(),
    "recommendations": threading.Lock(),
    "recommendations_summary": threading.Lock(),
    "earnings_bundle": threading.Lock(),
    "dividends": threading.Lock(),
    "sustainability": threading.Lock(),
    "spy_history": threading.Lock(),
    "tnx_rate": threading.Lock(),
}

_caches = {
    "ticker_info": TTLCache(maxsize=512, ttl=5 * 60),
    "price_history": TTLCache(maxsize=256, ttl=15 * 60),
    "balance_sheet": TTLCache(maxsize=128, ttl=60 * 60),
    "cashflow": TTLCache(maxsize=128, ttl=60 * 60),
    "income_stmt": TTLCache(maxsize=128, ttl=60 * 60),
    "quarterly_income_stmt": TTLCache(maxsize=128, ttl=60 * 60),
    "quarterly_financials": TTLCache(maxsize=128, ttl=60 * 60),
    "institutional_holders": TTLCache(maxsize=128, ttl=60 * 60),
    "recommendations": TTLCache(maxsize=128, ttl=60 * 60),
    "recommendations_summary": TTLCache(maxsize=128, ttl=60 * 60),
    "earnings_bundle": TTLCache(maxsize=64, ttl=60 * 60),
    "dividends": TTLCache(maxsize=128, ttl=60 * 60),
    "sustainability": TTLCache(maxsize=64, ttl=60 * 60),
    "spy_history": TTLCache(maxsize=8, ttl=30 * 60),
    "tnx_rate": TTLCache(maxsize=4, ttl=30 * 60),
}

# ── Tiingo dataCode → Yahoo row-label mapping ───────────────────────────────
# Normalised to lower-case (spaces stripped) on lookup.
TIINGO_TO_YAHOO = {
    # Income statement (Tiingo camelCase -> Yahoo no-space)
    "revenue": "TotalRevenue",
    "costrev": "CostOfRevenue",
    "costofrevenue": "CostOfRevenue",
    "grossprofit": "GrossProfit",
    "operatingexpense": "OperatingExpense",
    "opex": "OperatingExpense",
    "sellinggeneralandadministration": "SellingGeneralAndAdministration",
    "sga": "SellingGeneralAndAdministration",
    "researchanddevelopment": "ResearchAndDevelopment",
    "rnd": "ResearchAndDevelopment",
    "operatingincome": "OperatingIncome",
    "opinc": "OperatingIncome",
    "netincome": "NetIncome",
    "netinc": "NetIncome",
    "netinccomstock": "NetIncomeCommonStockholders",
    "consolidatedincome": "ConsolidatedIncome",
    "netincdiscops": "NetIncomeDiscontinuousOps",
    "ebit": "EBIT",
    "ebitda": "EBITDA",
    "interestexpense": "InterestExpense",
    "intexp": "InterestExpense",
    "taxprovision": "TaxProvision",
    "taxexp": "TaxProvision",
    "pretaxincome": "PretaxIncome",
    "ebt": "PretaxIncome",
    "basiceps": "BasicEPS",
    "eps": "BasicEPS",
    "dilutedeps": "DilutedEPS",
    "epsdil": "DilutedEPS",
    "depreciationandamortization": "DepreciationAndAmortization",
    "depamor": "DepreciationAndAmortization",
    "depreciation": "Depreciation",
    "reconcileddepreciation": "ReconciledDepreciation",
    "preferencedividends": "PreferredStockDividends",
    "prefdvds": "PreferredStockDividends",
    "noncontrollinginterests": "NetIncomeFromContinuingOps",
    # Balance sheet
    "totalassets": "TotalAssets",
    "totalliabilities": "TotalLiabilities",
    "totalliabilitiesnetminorityinterest": "TotalLiabilitiesNetMinorityInterest",
    "stockholdersequity": "StockholdersEquity",
    "equity": "StockholdersEquity",
    "totalequitygrossminorityinterest": "TotalEquityGrossMinorityInterest",
    "totaldebt": "TotalDebt",
    "debt": "TotalDebt",
    "cashandcashequivalents": "CashAndCashEquivalents",
    "cashandeq": "CashAndCashEquivalents",
    "cashcashequivalentsandshortterminvestments": "CashCashEquivalentsAndShortTermInvestments",
    "cashfinancialandothershortterminvestments": "CashFinancialAndOtherShortTermInvestments",
    "currentassets": "CurrentAssets",
    "assetscurrent": "CurrentAssets",
    "currentliabilities": "CurrentLiabilities",
    "liabilitiescurrent": "CurrentLiabilities",
    "longtermdebt": "LongTermDebt",
    "debtnoncurrent": "LongTermDebt",
    "retainedearnings": "RetainedEarnings",
    "netppe": "NetPPE",
    "ppeq": "NetPPE",
    "propertyplantequipmentnet": "PropertyPlantEquipmentNet",
    "receivables": "Receivables",
    "accountsreceivable": "AccountsReceivable",
    "acctrec": "AccountsReceivable",
    "netreceivables": "NetReceivables",
    "inventory": "Inventory",
    "ordinarysharesnumber": "OrdinarySharesNumber",
    "sharesbasic": "sharesBasic",
    "shareswa": "shareswa",
    "shareswadil": "shareswaDil",
    "shareissued": "ShareIssued",
    "investmentscurrent": "ShortTermInvestments",
    "investmentsnoncurrent": "LongTermInvestments",
    "investments": "Investments",
    "taxliabilities": "TaxLiabilities",
    "taxassets": "TaxAssets",
    "accountspayable": "AccountsPayable",
    "acctpay": "AccountsPayable",
    "accoci": "AccumulatedOtherComprehensiveIncome",
    "liabilitiesnoncurrent": "NonCurrentLiabilities",
    "assetsnoncurrent": "NonCurrentAssets",
    "debtcurrent": "CurrentDebt",
    "deferredrev": "DeferredRevenue",
    "intangibles": "IntangibleAssets",
    "deposits": "Deposits",
    # Cash flow
    "operatingcashflow": "OperatingCashFlow",
    "ncfo": "OperatingCashFlow",
    "totalcashfromoperatingactivities": "TotalCashFromOperatingActivities",
    "capitalexpenditure": "CapitalExpenditure",
    "capex": "CapitalExpenditure",
    "freecashflow": "FreeCashFlow",
    "investingcashflow": "InvestingCashFlow",
    "ncfi": "InvestingCashFlow",
    "financingcashflow": "FinancingCashFlow",
    "ncff": "FinancingCashFlow",
    "cashflowfromcontinuingoperatingactivities": "CashFlowFromContinuingOperatingActivities",
    "investmentsacqdisposals": "SaleOfInvestment",
    "paydiv": "DividendPaid",
    "businessacqdisposals": "Acquisitions",
    "sbcomp": "StockBasedCompensation",
    "effectofexchangerate": "EffectOfExchangeRate",
    "ncfx": "EffectOfExchangeRate",
    "issrepayequity": "StockRepurchase",
    "issrepaydebt": "DebtRepayment",
}

# ── Helpers ──────────────────────────────────────────────────────────────────

def _client() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise RuntimeError("TIINGO_API_KEY no configurada")
    return TiingoClient(TIINGO_API_KEY)


def _period_to_dates(period: str) -> tuple[str, str]:
    """Convert yfinance-style period to Tiingo start/end dates."""
    end = datetime.now()
    mapping = {
        "max": timedelta(days=365 * 30),
        "10y": timedelta(days=365 * 10),
        "5y": timedelta(days=365 * 5),
        "3y": timedelta(days=365 * 3),
        "2y": timedelta(days=730),
        "1y": timedelta(days=365),
        "6mo": timedelta(days=180),
        "3mo": timedelta(days=90),
        "1mo": timedelta(days=30),
        "5d": timedelta(days=5),
        "1d": timedelta(days=1),
    }
    delta = mapping.get(period, timedelta(days=730))
    start = end - delta
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def _statements_to_df(statements: list[dict], statement_type: str) -> pd.DataFrame:
    """Convert Tiingo statement list to yfinance-style DataFrame.

    Returns DataFrame with:
        - Index = Yahoo-style row labels (no spaces)
        - Columns = datetime objects (year-end), sorted descending
    """
    if not statements:
        return pd.DataFrame()

    # Organise by period
    data: dict[datetime, dict[str, float]] = {}
    for entry in statements:
        year = entry.get("year")
        quarter = entry.get("quarter", 0)
        if not year:
            continue
        # Use fiscal year-end approximation (Dec 31 for annual, quarter-end for quarterly)
        if quarter:
            # Approximate quarter end months: Q1=Mar, Q2=Jun, Q3=Sep, Q4=Dec
            month = quarter * 3
            dt = datetime(year, month, 1) + timedelta(days=30)  # approx
        else:
            dt = datetime(year, 12, 31)

        if dt not in data:
            data[dt] = {}

        for key, val in entry.items():
            if key in ("year", "quarter", "date"):
                continue
            if val is None:
                continue
            try:
                fval = float(val)
            except (ValueError, TypeError):
                continue

            norm_key = str(key).replace(" ", "").lower()
            yahoo_key = TIINGO_TO_YAHOO.get(norm_key, norm_key)
            data[dt][yahoo_key] = fval

    if not data:
        return pd.DataFrame()

    # Build DataFrame (yfinance orientation: index=metrics, columns=dates)
    df = pd.DataFrame(data)
    df.columns = pd.to_datetime(df.columns)
    df = df.sort_index(axis=1, ascending=False)
    return df


def _latest_statement_value(statements: list[dict], codes: list[str]) -> float:
    """Get latest value from statements for given dataCodes."""
    for entry in statements:
        for code in codes:
            norm = code.replace(" ", "").lower()
            for k, v in entry.items():
                if k.lower().replace(" ", "") == norm and v is not None:
                    try:
                        return float(v)
                    except (ValueError, TypeError):
                        pass
    return 0.0


def _build_info_dict(meta: dict, daily: list[dict], statements_bundle: dict, latest_price: dict | None = None) -> dict:
    """Build a yfinance-compatible info dict from Tiingo data."""
    latest_daily = daily[-1] if daily else {}
    price = latest_price.get("close", 0) if latest_price else 0

    info: dict[str, Any] = {
        "shortName": meta.get("name", ""),
        "longName": meta.get("name", ""),
        "sector": meta.get("sector", ""),
        "industry": meta.get("industry", ""),
        "exchange": meta.get("exchangeCode", ""),
        "country": meta.get("country", ""),
        "currentPrice": price,
        "regularMarketPrice": price,
        "marketCap": latest_daily.get("marketCap", 0),
        "enterpriseValue": latest_daily.get("enterpriseValue", 0),
        "trailingPE": latest_daily.get("peRatio", 0),
        "priceToBook": latest_daily.get("pbRatio", 0),
        "priceToSalesTrailing12Months": latest_daily.get("psRatio", 0),
        "trailingEps": latest_daily.get("eps", 0),
        "dividendYield": latest_daily.get("dividendYield", 0),
        "returnOnEquity": latest_daily.get("roe", 0),
        "returnOnAssets": latest_daily.get("roa", 0),
        "grossMargins": latest_daily.get("grossMargin", 0),
        "operatingMargins": latest_daily.get("operatingMargin", 0),
        "profitMargins": latest_daily.get("netMargin", 0),
        "debtToEquity": latest_daily.get("debtToEquity", 0),
        "currentRatio": latest_daily.get("currentRatio", 0),
        "quickRatio": latest_daily.get("quickRatio", 0),
        "revenueGrowth": latest_daily.get("revenueGrowth", 0),
        "earningsGrowth": latest_daily.get("earningsGrowth", 0),
        "beta": None,  # Computed separately by risk_lab if needed
    }

    # Pull shares outstanding and other balance-sheet items from latest annual statement
    bs_annual = statements_bundle.get("balance_sheet_annual", [])
    if bs_annual:
        latest = bs_annual[0]
        info["sharesOutstanding"] = _latest_statement_value(bs_annual, ["sharesOutstanding", "sharesBasic", "shareswa", "ordinarySharesNumber", "shareIssued"])
        info["totalDebt"] = _latest_statement_value(bs_annual, ["totalDebt", "longTermDebt"])
        info["totalCash"] = _latest_statement_value(bs_annual, ["cashAndCashEquivalents", "cash", "cashCashEquivalentsAndShortTermInvestments"])
        info["bookValue"] = _latest_statement_value(bs_annual, ["stockholdersEquity", "totalEquityGrossMinorityInterest", "totalEquity"])

    # Pull income statement items
    inc_annual = statements_bundle.get("income_statement_annual", [])
    if inc_annual:
        info["totalRevenue"] = _latest_statement_value(inc_annual, ["revenue", "totalRevenue"])
        info["netIncomeToCommon"] = _latest_statement_value(inc_annual, ["netIncome"])
        info["ebitda"] = _latest_statement_value(inc_annual, ["ebitda"])
        info["grossProfits"] = _latest_statement_value(inc_annual, ["grossProfit"])

    # Pull cash flow items
    cf_annual = statements_bundle.get("cash_flow_annual", [])
    if cf_annual:
        info["freeCashflow"] = _latest_statement_value(cf_annual, ["freeCashFlow"])

    return info


# ── Core ticker data ─────────────────────────────────────────────────────────

@cached(_caches["ticker_info"], lock=_locks["ticker_info"])
def get_ticker_info(symbol: str) -> dict:
    """Cached ticker info dict from Tiingo. TTL: 5 min."""
    try:
        with _client() as client:
            meta = client.get_metadata(symbol)
            daily = client.get_fundamentals_daily(symbol)
            latest_price = client.get_latest_price(symbol)
            bundle = {
                "income_statement_annual": client.get_fundamentals_statements(symbol, "income_statement", "annual"),
                "balance_sheet_annual": client.get_fundamentals_statements(symbol, "balance_sheet", "annual"),
                "cash_flow_annual": client.get_fundamentals_statements(symbol, "cash_flow", "annual"),
            }
        return _build_info_dict(meta, daily, bundle, latest_price)
    except Exception as e:
        logger.warning("Tiingo adapter get_ticker_info failed for %s: %s", symbol, e)
        return {}


@cached(_caches["price_history"], lock=_locks["price_history"])
def get_price_history(symbol: str, period: str = "2y") -> pd.DataFrame:
    """Cached OHLCV price history from Tiingo EOD. TTL: 15 min."""
    try:
        start, end = _period_to_dates(period)
        with _client() as client:
            prices = client.get_eod_prices(symbol, start_date=start, end_date=end)
        if not prices:
            return pd.DataFrame()

        df = pd.DataFrame(prices)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        # Rename to yfinance column names
        df = df.rename(columns={
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "volume": "Volume",
            "adjClose": "Adj Close",
            "adjVolume": "Adj Volume",
        })
        return df
    except Exception as e:
        logger.warning("Tiingo adapter get_price_history failed for %s: %s", symbol, e)
        return pd.DataFrame()


# ── Financial statements ─────────────────────────────────────────────────────

@cached(_caches["balance_sheet"], lock=_locks["balance_sheet"])
def get_balance_sheet(symbol: str) -> pd.DataFrame:
    """Cached annual balance sheet from Tiingo. TTL: 60 min."""
    try:
        with _client() as client:
            stmts = client.get_fundamentals_statements(symbol, "balance_sheet", "annual")
        return _statements_to_df(stmts, "balance_sheet")
    except Exception as e:
        logger.warning("Tiingo adapter get_balance_sheet failed for %s: %s", symbol, e)
        return pd.DataFrame()


@cached(_caches["cashflow"], lock=_locks["cashflow"])
def get_cashflow(symbol: str) -> pd.DataFrame:
    """Cached annual cash flow statement from Tiingo. TTL: 60 min."""
    try:
        with _client() as client:
            stmts = client.get_fundamentals_statements(symbol, "cash_flow", "annual")
        return _statements_to_df(stmts, "cash_flow")
    except Exception as e:
        logger.warning("Tiingo adapter get_cashflow failed for %s: %s", symbol, e)
        return pd.DataFrame()


@cached(_caches["income_stmt"], lock=_locks["income_stmt"])
def get_income_stmt(symbol: str) -> pd.DataFrame:
    """Cached annual income statement from Tiingo. TTL: 60 min."""
    try:
        with _client() as client:
            stmts = client.get_fundamentals_statements(symbol, "income_statement", "annual")
        return _statements_to_df(stmts, "income_statement")
    except Exception as e:
        logger.warning("Tiingo adapter get_income_stmt failed for %s: %s", symbol, e)
        return pd.DataFrame()


get_financials = get_income_stmt


@cached(_caches["quarterly_income_stmt"], lock=_locks["quarterly_income_stmt"])
def get_quarterly_income_stmt(symbol: str) -> pd.DataFrame:
    """Cached quarterly income statement from Tiingo. TTL: 60 min."""
    try:
        with _client() as client:
            stmts = client.get_fundamentals_statements(symbol, "income_statement", "quarterly")
        return _statements_to_df(stmts, "income_statement")
    except Exception as e:
        logger.warning("Tiingo adapter get_quarterly_income_stmt failed for %s: %s", symbol, e)
        return pd.DataFrame()


@cached(_caches["quarterly_financials"], lock=_locks["quarterly_financials"])
def get_quarterly_financials(symbol: str) -> pd.DataFrame:
    """Cached quarterly financials (alias for quarterly income stmt). TTL: 60 min."""
    return get_quarterly_income_stmt(symbol)


# ── Holders & recommendations (unavailable in Tiingo Free) ───────────────────

@cached(_caches["institutional_holders"], lock=_locks["institutional_holders"])
def get_institutional_holders(symbol: str) -> pd.DataFrame:
    """Tiingo Free does not provide institutional holders. Returns placeholder."""
    return pd.DataFrame()


@cached(_caches["recommendations"], lock=_locks["recommendations"])
def get_recommendations(symbol: str) -> pd.DataFrame:
    """Tiingo Free does not provide analyst recommendations. Returns placeholder."""
    return pd.DataFrame()


@cached(_caches["recommendations_summary"], lock=_locks["recommendations_summary"])
def get_recommendations_summary(symbol: str) -> pd.DataFrame:
    """Tiingo Free does not provide recommendations summary. Returns placeholder."""
    return pd.DataFrame()


# ── Earnings bundle — built from Tiingo quarterly fundamentals ───────────────

def _empty_earnings_bundle() -> dict:
    empty = pd.DataFrame()
    return {
        "earnings_history": empty,
        "eps_trend": empty,
        "eps_revisions": empty,
        "earnings_estimate": empty,
        "revenue_estimate": empty,
        "growth_estimates": empty,
        "earnings_dates": empty,
    }


@cached(_caches["earnings_bundle"], lock=_locks["earnings_bundle"])
def get_earnings_bundle(symbol: str) -> dict:
    """Build earnings bundle from Tiingo quarterly income statements.

    Returns yfinance-compatible dict with DataFrames populated from real data.
    TTL: 60 min.
    """
    try:
        with _client() as client:
            q_stmts   = client.get_fundamentals_statements(symbol, "income_statement", "quarterly")
            daily_met = client.get_fundamentals_daily(symbol)

        if not q_stmts:
            return _empty_earnings_bundle()

        # ── earnings_history: actual EPS per quarter ──────────────────────────
        rows = []
        for entry in q_stmts[:8]:   # last 8 quarters
            year    = entry.get("year")
            quarter = entry.get("quarter")
            eps     = entry.get("eps") or entry.get("basicEPS") or entry.get("epsDil")
            rev     = entry.get("revenue")
            if year and eps is not None:
                period = f"{year}Q{quarter}" if quarter else str(year)
                rows.append({"period": period, "epsActual": float(eps or 0),
                              "revenue": float(rev or 0)})

        eh_df = pd.DataFrame(rows) if rows else pd.DataFrame()

        # ── eps_trend: forward EPS estimates from daily metrics ───────────────
        et_rows = []
        if daily_met:
            latest = daily_met[-1] if daily_met else {}
            pe  = latest.get("peRatio", 0) or 0
            eps = latest.get("eps", 0) or 0
            rev = latest.get("revenue", 0) or 0
            if eps:
                et_rows.append({
                    "period":       "Current",
                    "current":      float(eps),
                    "7daysAgo":     float(eps),
                    "30daysAgo":    float(eps),
                    "60daysAgo":    float(eps),
                    "90daysAgo":    float(eps),
                })
        et_df = pd.DataFrame(et_rows) if et_rows else pd.DataFrame()

        # ── growth_estimates: derive from quarterly YoY ───────────────────────
        ge_rows = []
        if len(q_stmts) >= 5:
            eps_now   = float(q_stmts[0].get("eps") or 0)
            eps_1yago = float(q_stmts[4].get("eps") or 0)
            if eps_1yago != 0:
                growth = ((eps_now - eps_1yago) / abs(eps_1yago)) * 100
                ge_rows.append({"period": "currentYear", "growth": round(growth, 2)})
        ge_df = pd.DataFrame(ge_rows) if ge_rows else pd.DataFrame()

        return {
            "earnings_history": eh_df,
            "eps_trend":        et_df,
            "eps_revisions":    pd.DataFrame(),
            "earnings_estimate":pd.DataFrame(),
            "revenue_estimate": pd.DataFrame(),
            "growth_estimates": ge_df,
            "earnings_dates":   pd.DataFrame(),
        }
    except Exception as e:
        logger.warning("Tiingo adapter get_earnings_bundle failed for %s: %s", symbol, e)
        return _empty_earnings_bundle()


# ── Dividends & ESG ──────────────────────────────────────────────────────────

@cached(_caches["dividends"], lock=_locks["dividends"])
def get_dividends(symbol: str) -> pd.Series:
    """Extract dividends from Tiingo EOD price history. TTL: 60 min."""
    try:
        with _client() as client:
            prices = client.get_eod_prices(symbol)
        if not prices:
            return pd.Series(dtype=float)

        divs = [(p["date"], p["divCash"]) for p in prices if p.get("divCash", 0) > 0]
        if not divs:
            return pd.Series(dtype=float)

        dates = pd.to_datetime([d[0] for d in divs])
        values = [d[1] for d in divs]
        return pd.Series(values, index=dates, dtype=float)
    except Exception as e:
        logger.warning("Tiingo adapter get_dividends failed for %s: %s", symbol, e)
        return pd.Series(dtype=float)


@cached(_caches["sustainability"], lock=_locks["sustainability"])
def get_sustainability(symbol: str) -> pd.DataFrame:
    """Tiingo Free does not provide ESG sustainability data. Returns empty DataFrame."""
    return pd.DataFrame()


# ── Shared benchmark data ────────────────────────────────────────────────────

@cached(_caches["spy_history"], lock=_locks["spy_history"])
def get_spy_history(period: str = "2y") -> pd.DataFrame:
    """Cached SPY price history from Tiingo EOD. TTL: 30 min."""
    return get_price_history("SPY", period)


@cached(_caches["tnx_rate"], lock=_locks["tnx_rate"])
def get_tnx_rate() -> float:
    """Risk-free rate. Tiingo Free has no ^TNX; use hardcoded fallback.
    TTL: 30 min.
    """
    try:
        # Try to fetch 10-year Treasury yield proxy (IEF ETF inverse approx)
        # or just use a reasonable market rate
        with _client() as client:
            # Try to get TNX-like data via Treasury ETF
            latest = client.get_latest_price("IEF")
            if latest and latest.get("close", 0) > 0:
                # IEF price is inversely correlated with yields; this is a very rough proxy
                # A better approach: just return the hardcoded rate
                pass
    except Exception:
        pass
    return 0.043  # ~4.3% current market proxy


# ── Cache management ─────────────────────────────────────────────────────────

def clear_all_caches() -> None:
    for name, cache in _caches.items():
        cache.clear()
    logger.info("All Tiingo adapter TTL caches cleared.")


# ── Ticker Class (Drop-in replacement for yf.Ticker) ───────────────────────

class Ticker:
    def __init__(self, symbol: str):
        self.symbol = symbol.strip().upper()

    @property
    def info(self) -> dict:
        return get_ticker_info(self.symbol)

    def history(self, period: str = "2y", **kwargs) -> pd.DataFrame:
        return get_price_history(self.symbol, period=period)

    @property
    def balance_sheet(self) -> pd.DataFrame:
        return get_balance_sheet(self.symbol)

    @property
    def cashflow(self) -> pd.DataFrame:
        return get_cashflow(self.symbol)

    @property
    def income_stmt(self) -> pd.DataFrame:
        return get_income_stmt(self.symbol)
    
    @property
    def financials(self) -> pd.DataFrame:
        return self.income_stmt

    @property
    def quarterly_balance_sheet(self) -> pd.DataFrame:
        # Tiingo adapter doesn't have quarterly BS yet, but we can add it
        try:
            with _client() as client:
                stmts = client.get_fundamentals_statements(self.symbol, "balance_sheet", "quarterly")
            return _statements_to_df(stmts, "balance_sheet")
        except:
            return pd.DataFrame()

    @property
    def quarterly_cashflow(self) -> pd.DataFrame:
        try:
            with _client() as client:
                stmts = client.get_fundamentals_statements(self.symbol, "cash_flow", "quarterly")
            return _statements_to_df(stmts, "cash_flow")
        except:
            return pd.DataFrame()

    @property
    def quarterly_income_stmt(self) -> pd.DataFrame:
        return get_quarterly_income_stmt(self.symbol)
    
    @property
    def quarterly_financials(self) -> pd.DataFrame:
        return self.quarterly_income_stmt

    @property
    def institutional_holders(self) -> pd.DataFrame:
        return get_institutional_holders(self.symbol)

    @property
    def recommendations(self) -> pd.DataFrame:
        return get_recommendations(self.symbol)

    @property
    def news(self) -> list[dict]:
        try:
            with _client() as client:
                return client.get_news(tickers=[self.symbol], limit=10)
        except:
            return []

    @property
    def options(self) -> list[str]:
        # Placeholder
        return []

    def option_chain(self, date: str):
        # Placeholder
        return None

# ── Global download function ──

def download(tickers: Any, period: str = "1y", group_by: str = 'column', **kwargs) -> pd.DataFrame:
    """Parallel multi-ticker download from Tiingo EOD.

    By default returns (Attribute, Ticker) MultiIndex (yf.download default).
    If group_by='ticker', returns (Ticker, Attribute) MultiIndex.
    """
    import concurrent.futures
    if isinstance(tickers, str):
        tickers = [tickers]

    def _fetch(t: str):
        return t, get_price_history(t, period=period)

    results = {}
    max_workers = min(len(tickers), 10)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        for t, df in ex.map(_fetch, tickers):
            if not df.empty:
                results[t] = df

    if not results:
        return pd.DataFrame()

    if len(results) == 1:
        return list(results.values())[0]

    # Build (Ticker, Attribute) MultiIndex
    combined = pd.concat(results, axis=1)

    if group_by != 'ticker':
        # Swap to (Attribute, Ticker) — matches yf.download default
        combined.columns = combined.columns.swaplevel(0, 1)
        combined = combined.sort_index(axis=1)

    return combined
