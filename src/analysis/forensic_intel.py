"""
Forensic Intel — Real SEC EDGAR Form 4 Insider Transactions
=============================================================
Uses the completely free SEC EDGAR public API:
  - https://www.sec.gov/files/company_tickers.json  (ticker → CIK map)
  - https://data.sec.gov/submissions/CIK{cik}.json  (all filings index)
  - https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{doc}  (Form 4 XML)

No API key required. SEC only requires a User-Agent header with contact info.
All data is cached aggressively to minimize round-trips.
"""

import json
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import Optional

import requests

log = logging.getLogger(__name__)

# ── SEC EDGAR constants ───────────────────────────────────────────────────────
EDGAR_BASE = "https://data.sec.gov"
EDGAR_FILES = "https://www.sec.gov/files"
EDGAR_ARCHIVES = "https://www.sec.gov/Archives/edgar/data"
EDGAR_HEADERS = {
    "User-Agent": "CanSLIM Research app@canslim.io",   # SEC requires name + email
    "Accept-Encoding": "gzip, deflate",
}

# ── In-memory CIK cache (24 h TTL) ───────────────────────────────────────────
_cik_map: dict[str, str] = {}        # ticker.upper() → zero-padded CIK (10 chars)
_cik_map_loaded_at: Optional[float] = None
_cik_map_lock = threading.Lock()
_CIK_MAP_TTL = 86_400                # 24 hours
_CIK_DISK_PATH = "/tmp/canslim_sec_cik_map.json"


def _load_cik_map() -> dict[str, str]:
    """Load SEC ticker→CIK map (disk cache → memory cache → live fetch)."""
    global _cik_map, _cik_map_loaded_at
    now = time.time()

    with _cik_map_lock:
        if _cik_map and _cik_map_loaded_at and (now - _cik_map_loaded_at) < _CIK_MAP_TTL:
            return _cik_map

        # Try disk cache first
        if os.path.exists(_CIK_DISK_PATH):
            mtime = os.path.getmtime(_CIK_DISK_PATH)
            if (now - mtime) < _CIK_MAP_TTL:
                try:
                    with open(_CIK_DISK_PATH) as fh:
                        _cik_map = json.load(fh)
                        _cik_map_loaded_at = now
                        return _cik_map
                except Exception:
                    pass

        # Fetch from SEC
        try:
            resp = requests.get(
                f"{EDGAR_FILES}/company_tickers.json",
                headers=EDGAR_HEADERS,
                timeout=20,
            )
            if resp.status_code == 200:
                raw = resp.json()
                new_map: dict[str, str] = {}
                for entry in raw.values():
                    ticker = str(entry.get("ticker", "")).upper()
                    cik = str(entry.get("cik_str", "")).zfill(10)
                    if ticker:
                        new_map[ticker] = cik
                # Save to disk
                try:
                    with open(_CIK_DISK_PATH, "w") as fh:
                        json.dump(new_map, fh)
                except Exception:
                    pass
                _cik_map = new_map
                _cik_map_loaded_at = now
                return _cik_map
        except Exception as e:
            log.warning(f"[FORENSIC] CIK map fetch failed: {e}")

        return _cik_map  # return stale if live fetch fails


def _get_cik(ticker: str) -> Optional[str]:
    """Return zero-padded 10-char CIK for ticker, or None if not found."""
    return _load_cik_map().get(ticker.strip().upper())


# ── Form 4 filing retrieval ───────────────────────────────────────────────────

def _get_recent_form4_filings(cik: str, limit: int = 15) -> list[dict]:
    """Pull recent Form 4 / 4/A filings from EDGAR submissions index."""
    try:
        url = f"{EDGAR_BASE}/submissions/CIK{cik}.json"
        resp = requests.get(url, headers=EDGAR_HEADERS, timeout=15)
        if resp.status_code != 200:
            return []

        data = resp.json()
        recent = data.get("filings", {}).get("recent", {})
        forms      = recent.get("form",           [])
        dates      = recent.get("filingDate",     [])
        accessions = recent.get("accessionNumber",[])
        primary_docs = recent.get("primaryDocument", [])

        results = []
        for i, form in enumerate(forms):
            if form in ("4", "4/A") and len(results) < limit:
                results.append({
                    "form":        form,
                    "date":        dates[i]       if i < len(dates)        else "",
                    "accession":   accessions[i]  if i < len(accessions)   else "",
                    "primary_doc": primary_docs[i] if i < len(primary_docs) else "",
                    "cik":         cik,
                })
        return results
    except Exception as e:
        log.debug(f"[FORENSIC] Form 4 list fetch failed for CIK {cik}: {e}")
        return []


# ── Form 4 XML parsing ────────────────────────────────────────────────────────

def _xml_val(tag: str, text: str) -> str:
    """Extract first value between XML tags (no namespace awareness needed for Form 4)."""
    m = re.search(rf"<{re.escape(tag)}[^>]*>([^<]*)</{re.escape(tag)}>", text, re.IGNORECASE)
    return m.group(1).strip() if m else ""


def _parse_form4_xml(cik: str, accession: str, primary_doc: str) -> Optional[dict]:
    """Download and parse a Form 4 XML. Returns structured transaction dict or None."""
    try:
        cik_raw = str(int(cik))  # strip leading zeros for archive path
        accession_clean = accession.replace("-", "")
        url = f"{EDGAR_ARCHIVES}/{cik_raw}/{accession_clean}/{primary_doc}"

        resp = requests.get(
            url,
            headers={"User-Agent": "CanSLIM Research app@canslim.io"},
            timeout=10,
        )
        if resp.status_code != 200:
            return None

        xml = resp.text

        # Reporter identity
        reporter_name  = _xml_val("rptOwnerName", xml)
        is_officer     = _xml_val("isOfficer", xml) == "1"
        is_director    = _xml_val("isDirector", xml) == "1"
        officer_title  = _xml_val("officerTitle", xml)
        period_of_report = _xml_val("periodOfReport", xml)

        role = officer_title or ("Director" if is_director else "10% Owner")

        # Non-derivative transactions (actual stock buys/sells)
        transactions: list[dict] = []
        for block in re.findall(
            r"<nonDerivativeTransaction>(.*?)</nonDerivativeTransaction>",
            xml, re.DOTALL
        ):
            tx_code  = _xml_val("transactionCode", block)
            shares   = _xml_val("transactionShares", block)
            price    = _xml_val("transactionPricePerShare", block)
            ad_code  = _xml_val("transactionAcquiredDisposedCode", block)

            if not tx_code or not shares:
                continue

            try:
                shares_f = float(shares)
                price_f  = float(price) if price else 0.0
                value    = shares_f * price_f
            except (ValueError, TypeError):
                continue

            direction = "BUY" if ad_code.upper() == "A" else "SELL"
            # Skip option exercises (code M) and gifts (code G) from main signal
            is_open_market = tx_code in ("P", "S")

            transactions.append({
                "tx_code":      tx_code,
                "direction":    direction,
                "shares":       int(shares_f),
                "price":        round(price_f, 4),
                "value":        int(value),
                "open_market":  is_open_market,
            })

        if not transactions:
            return None

        return {
            "reporter":       reporter_name or "Insider",
            "role":           role,
            "is_officer":     is_officer,
            "is_director":    is_director,
            "period":         period_of_report,
            "transactions":   transactions,
        }
    except Exception as e:
        log.debug(f"[FORENSIC] Form 4 parse error for {accession}: {e}")
        return None


# ── Tiingo news helper ────────────────────────────────────────────────────────

def _get_tiingo_news(symbol: str) -> list[dict]:
    """Fetch recent news from Tiingo (used as secondary forensic signal)."""
    try:
        from src.api_clients.tiingo_client import TiingoClient
        import os
        key = os.getenv("TIINGO_API", "")
        if not key:
            return []
        with TiingoClient(key) as client:
            news = client.get_news(tickers=[symbol], limit=8)
        return news or []
    except Exception:
        return []


def _fallback_forensic(symbol: str, news: list) -> dict:
    """Return minimal forensic dict when EDGAR data is unavailable."""
    return {
        "symbol":      symbol,
        "insiders":    [],
        "news":        news[:5],
        "price_data":  {"name": symbol},
        "stats": {
            "total_buys":       0,
            "total_sells":      0,
            "buy_value":        0,
            "sell_value":       0,
            "net_direction":    "N/D",
            "total_transactions": 0,
        },
        "sec_events": [],
        "data_source": "SEC EDGAR (sin datos disponibles)",
    }


# ── Public API ────────────────────────────────────────────────────────────────

def compute_forensic_single(symbol: str) -> dict:
    """
    Full forensic analysis via SEC EDGAR Form 4 insider transactions.

    Steps:
      1. Resolve ticker → CIK (disk-cached 24 h)
      2. Pull recent Form 4 filings index from EDGAR submissions endpoint
      3. Parse up to 10 Form 4 XML files in parallel (ThreadPoolExecutor)
      4. Aggregate buy/sell stats and return structured result
    """
    symbol = symbol.strip().upper()

    # Run CIK lookup and Tiingo news in parallel
    with ThreadPoolExecutor(max_workers=2) as ex:
        cik_fut  = ex.submit(_get_cik, symbol)
        news_fut = ex.submit(_get_tiingo_news, symbol)
        cik      = cik_fut.result(timeout=25)
        news     = news_fut.result(timeout=12)

    if not cik:
        log.info(f"[FORENSIC] No CIK found for {symbol}, returning fallback")
        return _fallback_forensic(symbol, news)

    # Get Form 4 filing list
    filings = _get_recent_form4_filings(cik, limit=15)
    if not filings:
        return _fallback_forensic(symbol, news)

    # Parse up to 10 most recent Form 4 XML files in parallel
    insiders: list[dict] = []
    parse_tasks = filings[:10]

    with ThreadPoolExecutor(max_workers=6) as ex:
        future_map = {
            ex.submit(_parse_form4_xml, f["cik"], f["accession"], f["primary_doc"]): f
            for f in parse_tasks
        }
        for future in as_completed(future_map, timeout=35):
            filing_meta = future_map[future]
            try:
                result = future.result()
                if not result:
                    continue
                for tx in result["transactions"]:
                    insiders.append({
                        "name":          result["reporter"],
                        "role":          result["role"],
                        "is_officer":    result["is_officer"],
                        "type":          tx["direction"],   # "BUY" or "SELL"
                        "tx_code":       tx["tx_code"],
                        "shares":        tx["shares"],
                        "price":         tx["price"],
                        "value":         tx["value"],
                        "open_market":   tx["open_market"],
                        "date":          filing_meta["date"],
                        "period":        result.get("period", filing_meta["date"]),
                        "form":          filing_meta["form"],
                    })
            except Exception:
                pass

    # Sort newest first
    insiders.sort(key=lambda x: x.get("date", ""), reverse=True)

    # Open-market only for signal strength computation
    om = [i for i in insiders if i["open_market"]]
    buys  = [i for i in om if i["type"] == "BUY"]
    sells = [i for i in om if i["type"] == "SELL"]

    all_buys  = [i for i in insiders if i["type"] == "BUY"]
    all_sells = [i for i in insiders if i["type"] == "SELL"]

    buy_value  = sum(i["value"] for i in all_buys)
    sell_value = sum(i["value"] for i in all_sells)

    # Net direction — open-market transactions carry more signal weight
    if len(buys) > len(sells) and buy_value > sell_value * 0.5:
        net_direction = "ACUMULACIÓN"
    elif len(sells) > len(buys) and sell_value > buy_value * 0.5:
        net_direction = "DISTRIBUCIÓN"
    elif buy_value > sell_value * 2:
        net_direction = "ACUMULACIÓN FUERTE"
    elif sell_value > buy_value * 2:
        net_direction = "DISTRIBUCIÓN FUERTE"
    else:
        net_direction = "NEUTRAL"

    return {
        "symbol":   symbol,
        "insiders": insiders[:25],  # cap for display
        "news":     news[:5],
        "price_data": {"name": symbol},
        "stats": {
            "total_buys":         len(all_buys),
            "total_sells":        len(all_sells),
            "open_market_buys":   len(buys),
            "open_market_sells":  len(sells),
            "buy_value":          buy_value,
            "sell_value":         sell_value,
            "net_direction":      net_direction,
            "total_transactions": len(insiders),
        },
        "sec_events": [
            {"form": f["form"], "date": f["date"]}
            for f in filings[:10]
        ],
        "data_source": "SEC EDGAR Form 4 (Live)",
        "cik":         cik,
    }


# ── Aliases expected by master_report.py ─────────────────────────────────────

def compute_forensic_data(symbol: str) -> dict:
    return compute_forensic_single(symbol)


def run_forensic_analysis(symbol: str) -> dict:
    return compute_forensic_single(symbol)


def build_forensic_chart(symbol: str, price_history: list, insiders: list, sec_events: list = None):
    """Returns None — chart generation handled by master_report.py."""
    return None


def _make_forensic_chart_png(symbol: str, price_history: list, insiders: list):
    return None
