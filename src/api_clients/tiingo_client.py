"""Cliente REST para Tiingo API — Fuente primaria de datos para Mango.io.

Soporta:
  - EOD Prices (diarios)
  - Fundamentals (income, balance, cash flow + daily metrics)
  - News (filtrado por ticker, tags, fuentes)
  - Search (tickers, ETFs, crypto)
  - Crypto Prices EOD
  - Metadata de tickers

Free tier limits (~500 req/día EOD, ~1000 fundamentals, ~500 news).
"""

import logging
import os
import threading
import time
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Optional, Callable, Coroutine
from datetime import datetime, timedelta

import httpx
import websockets

logger = logging.getLogger(__name__)

# ── Global rate limiter para Tiingo PRO tier ────────────────────────────────
# En el plan PRO, los límites son mucho más altos (50+ req/sec).
# Se puede sobreescribir via env TIINGO_RL_DELAY para ajustar según el tier.
_RL_LOCK = threading.Lock()
_RL_LAST = 0.0
_RL_MIN_DELAY = float(os.getenv("TIINGO_RL_DELAY", "0.05"))  # 50ms default (20 req/sec)


def _rate_limit():
    global _RL_LAST
    with _RL_LOCK:
        now = time.time()
        elapsed = now - _RL_LAST
        if elapsed < _RL_MIN_DELAY:
            sleep_sec = _RL_MIN_DELAY - elapsed
            time.sleep(sleep_sec)
        _RL_LAST = time.time()


class TiingoClient:
    """Cliente Tiingo con manejo de rate limits y fallbacks silenciosos.

    Los caches de statements, daily metrics y price history son COMPARTIDOS
    entre todas las instancias para evitar requests duplicadas cuando
    DataPipeline, tiingo_adapter y análisis individuales crean clientes distintos.
    """

    BASE_URL = "https://api.tiingo.com"

    # ── Caches de clase (compartidos entre todas las instancias) ─────────
    _GLOBAL_STMT_CACHE: dict[str, list[dict]] = {}
    _GLOBAL_STMT_LOCK = threading.Lock()
    _GLOBAL_DAILY_CACHE: dict[str, list[dict]] = {}
    _GLOBAL_DAILY_LOCK = threading.Lock()
    _GLOBAL_PRICE_CACHE: dict[str, tuple[float, list[dict]]] = {}  # (timestamp, data)
    _GLOBAL_PRICE_LOCK = threading.Lock()
    _GLOBAL_DIV_CACHE: dict[str, list[dict]] = {}
    _GLOBAL_DIV_LOCK = threading.Lock()
    _GLOBAL_META_CACHE: dict[str, dict] = {}
    _GLOBAL_META_LOCK = threading.Lock()
    _PRICE_CACHE_TTL = 300  # 5 minutos

    def __init__(self, api_key: str):
        self.api_key = api_key.strip()
        self._client = httpx.Client(
            base_url=self.BASE_URL,
            timeout=20.0,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Token {self.api_key}",
            },
        )

    # ------------------------------------------------------------------
    # Core helpers
    # ------------------------------------------------------------------

    def _get(self, path: str, params: Optional[dict] = None) -> Any:
        if not self.api_key:
            raise RuntimeError("TIINGO_API_KEY no configurada")
        last_exception = None
        for attempt in range(3):
            try:
                _rate_limit()
                r = self._client.get(path, params=params or {})
                if r.status_code == 429:
                    sleep_sec = 2 ** attempt
                    logger.warning("Tiingo 429 on %s, retrying in %ds...", path, sleep_sec)
                    time.sleep(sleep_sec)
                    continue
                if r.status_code == 404:
                    return None # Silently return None for 404s
                r.raise_for_status()
                return r.json()
            except Exception as e:
                last_exception = e
                if attempt < 2:
                    time.sleep(1)
        raise last_exception if last_exception else RuntimeError("Tiingo request failed")

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # ------------------------------------------------------------------
    # EOD Prices
    # ------------------------------------------------------------------

    def get_eod_prices(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        freq: str = "daily",
    ) -> list[dict]:
        """Precios diarios EOD. Retorna lista ordenada asc de {date,open,high,low,close,volume,adjClose,adjVolume,divCash,splitFactor}.
        Cache global de clase para evitar requests duplicadas entre DataPipeline y tiingo_adapter.
        """
        ticker = ticker.strip().upper()
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if not start_date:
            start_date = (datetime.now() - timedelta(days=730)).strftime("%Y-%m-%d")

        cache_key = f"{ticker}|{start_date}|{end_date}|{freq}"
        with self._GLOBAL_PRICE_LOCK:
            cached = self._GLOBAL_PRICE_CACHE.get(cache_key)
            if cached:
                ts, data = cached
                if (time.time() - ts) < self._PRICE_CACHE_TTL:
                    return data

        params: dict[str, Any] = {"startDate": start_date, "endDate": end_date, "resampleFreq": freq}
        try:
            raw = self._get(f"/tiingo/daily/{ticker}/prices", params)
        except Exception as e:
            # Fallback for crypto
            if (len(ticker) >= 6 and ticker.endswith("USD")) or ticker.lower() in self.get_top_crypto_tickers():
                try:
                    crypto_freq = freq
                    if freq == "daily":
                        crypto_freq = "1day"
                    return self.get_crypto_prices(ticker, start_date, end_date, crypto_freq)
                except:
                    pass
            raise e

        if not raw or not isinstance(raw, list):
            with self._GLOBAL_PRICE_LOCK:
                self._GLOBAL_PRICE_CACHE[cache_key] = (time.time(), [])
            return []
        data = [
            {
                "date": row.get("date", ""),
                "open": float(row.get("open", 0) or 0),
                "high": float(row.get("high", 0) or 0),
                "low": float(row.get("low", 0) or 0),
                "close": float(row.get("close", 0) or 0),
                "volume": int(row.get("volume", 0) or 0),
                "adjClose": float(row.get("adjClose", 0) or 0),
                "adjVolume": int(row.get("adjVolume", 0) or 0),
                "divCash": float(row.get("divCash", 0) or 0),
                "splitFactor": float(row.get("splitFactor", 1) or 1),
            }
            for row in raw
        ]
        with self._GLOBAL_PRICE_LOCK:
            self._GLOBAL_PRICE_CACHE[cache_key] = (time.time(), data)
        return data

    def get_latest_price(self, ticker: str) -> dict:
        """Último precio EOD disponible."""
        prices = self.get_eod_prices(ticker, freq="daily")
        if prices:
            return prices[-1]
        return {}

    # ------------------------------------------------------------------
    # Metadata / Company Info
    # ------------------------------------------------------------------

    def get_metadata(self, ticker: str) -> dict:
        """Retorna metadata del ticker: {ticker,name,description,exchangeCode,sector,industry,startDate,endDate,state,country}."""
        ticker = ticker.strip().upper()
        
        with self._GLOBAL_META_LOCK:
            if ticker in self._GLOBAL_META_CACHE:
                return self._GLOBAL_META_CACHE[ticker]

        # Detect if it's likely a crypto ticker (ends with USD and is common)
        is_crypto = False
        if len(ticker) >= 6 and ticker.endswith("USD"):
            is_crypto = True
            
        if is_crypto:
            try:
                crypto_meta = self.get_crypto_metadata(ticker)
                if crypto_meta:
                    res = {
                        "ticker": ticker,
                        "name": crypto_meta.get("name", ticker),
                        "description": f"Cryptocurrency: {crypto_meta.get('name', ticker)}",
                        "exchangeCode": crypto_meta.get("exchange", "CRYPTO"),
                        "sector": "Technology",
                        "industry": "Cryptocurrency",
                        "startDate": "",
                        "endDate": "",
                        "state": "",
                        "country": "",
                    }
                    with self._GLOBAL_META_LOCK:
                        self._GLOBAL_META_CACHE[ticker] = res
                    return res
            except:
                pass

        try:
            raw = self._get(f"/tiingo/daily/{ticker}")
            if not raw:
                # Fallback for crypto if not detected before
                try:
                    crypto_meta = self.get_crypto_metadata(ticker)
                    if crypto_meta:
                        res = {
                            "ticker": ticker,
                            "name": crypto_meta.get("name", ticker),
                            "description": f"Cryptocurrency: {crypto_meta.get('name', ticker)}",
                            "exchangeCode": crypto_meta.get("exchange", "CRYPTO"),
                            "sector": "Technology",
                            "industry": "Cryptocurrency",
                            "startDate": "", "endDate": "", "state": "", "country": "",
                        }
                        with self._GLOBAL_META_LOCK:
                            self._GLOBAL_META_CACHE[ticker] = res
                        return res
                except: pass
                return {"ticker": ticker, "name": ticker}

            res = {
                "ticker": raw.get("ticker", ticker),
                "name": raw.get("name", ""),
                "description": raw.get("description", ""),
                "exchangeCode": raw.get("exchangeCode", ""),
                "sector": raw.get("sector", ""),
                "industry": raw.get("industry", ""),
                "startDate": raw.get("startDate", ""),
                "endDate": raw.get("endDate", ""),
                "state": raw.get("state", ""),
                "country": raw.get("countryCode", ""),
            }
            with self._GLOBAL_META_LOCK:
                self._GLOBAL_META_CACHE[ticker] = res
            return res
        except Exception as e:
            logger.warning("Tiingo metadata failed for %s: %s", ticker, e)
            return {"ticker": ticker, "name": ticker, "error": str(e)}

    def get_bulk_metadata(self, tickers: list[str]) -> dict[str, dict]:
        """Fetch metadata for multiple tickers efficiently.

        Uses the Tiingo fundamentals/meta bulk endpoint first (single HTTP
        request for ALL tickers), then falls back to individual get_metadata
        calls in parallel for any tickers not found.
        """
        results = {}
        missing = []
        
        with self._GLOBAL_META_LOCK:
            for t in tickers:
                t_up = t.upper()
                if t_up in self._GLOBAL_META_CACHE:
                    results[t_up] = self._GLOBAL_META_CACHE[t_up]
                else:
                    missing.append(t_up)
        
        if not missing:
            return results

        # Try bulk fundamentals/meta endpoint first (single request)
        try:
            raw = self._get("/tiingo/fundamentals/meta", params={"tickers": ",".join(missing)})
            if isinstance(raw, list):
                for item in raw:
                    ticker = (item.get("ticker") or "").upper()
                    if ticker:
                        res = {
                            "ticker": ticker,
                            "name": item.get("name", ""),
                            "description": "",
                            "exchangeCode": "",
                            "sector": item.get("sector", ""),
                            "industry": item.get("industry", ""),
                            "startDate": "",
                            "endDate": "",
                            "state": "",
                            "country": item.get("location", ""),
                        }
                        with self._GLOBAL_META_LOCK:
                            self._GLOBAL_META_CACHE[ticker] = res
                        results[ticker] = res
        except Exception as e:
            logger.debug("Bulk fundamentals/meta failed: %s", e)

        # Fallback: parallel individual fetch for still-missing tickers
        still_missing = [t for t in missing if t not in results]
        if still_missing:
            with ThreadPoolExecutor(max_workers=min(len(still_missing), 20)) as pool:
                futures = {pool.submit(self.get_metadata, t): t for t in still_missing}
                for future in as_completed(futures):
                    t = futures[future]
                    try:
                        results[t] = future.result()
                    except:
                        results[t] = {"ticker": t, "name": t}
        
        return results


    # ------------------------------------------------------------------
    # Fundamentals (optimizados para minimizar requests HTTP)
    # ------------------------------------------------------------------

    def _fetch_all_statements(self, ticker: str) -> list[dict]:
        """Obtiene TODOS los statements (income, balance, cash) en UN SOLO request.
        Utiliza cache GLOBAL de clase para evitar duplicados entre instancias.
        """
        ticker = ticker.strip().upper()
        with self._GLOBAL_STMT_LOCK:
            if ticker in self._GLOBAL_STMT_CACHE:
                return self._GLOBAL_STMT_CACHE[ticker]
        try:
            raw = self._get(f"/tiingo/fundamentals/{ticker}/statements", {"asReported": "false", "format": "json"})
            if not isinstance(raw, list):
                raw = []
            with self._GLOBAL_STMT_LOCK:
                self._GLOBAL_STMT_CACHE[ticker] = raw
            return raw
        except Exception as e:
            logger.warning("Tiingo all-statements failed for %s: %s", ticker, e)
            with self._GLOBAL_STMT_LOCK:
                self._GLOBAL_STMT_CACHE[ticker] = []
            return []

    def _parse_statements(self, raw: list[dict], statement_type: str, frequency: str | None = None) -> list[dict]:
        """Parsea la respuesta cruda de statements filtrando por tipo.
        NOTA: Mantenemos compatibilidad con el comportamiento previo donde
        no se filtraba por frequency (annual/quarterly) porque el consumidor
        usa el campo 'quarter' para distinguir.
        """
        _TIINGO_STMT_KEYS = {
            "income_statement": "incomeStatement",
            "balance_sheet": "balanceSheet",
            "cash_flow": "cashFlow",
        }
        tiingo_key = _TIINGO_STMT_KEYS.get(statement_type, statement_type)
        results = []
        for entry in raw:
            q = entry.get("quarter", 0)
            year = entry.get("year", 0)
            sd = entry.get("statementData", {})
            data = sd.get(tiingo_key, [])
            if not data:
                continue
            flat = {
                "year": year,
                "quarter": q,
                "date": f"{year}-Q{q}" if q else str(year),
            }
            for line in data:
                label = line.get("dataCode", "")
                val = line.get("value")
                if label and val is not None:
                    flat[label] = val
            results.append(flat)
        return results

    def get_fundamentals_statements(
        self,
        ticker: str,
        statement_type: str = "income_statement",
        frequency: str = "annual",
    ) -> list[dict]:
        """Estados financieros detallados. Retorna lista de dicts por periodo."""
        ticker = ticker.strip().upper()
        raw = self._fetch_all_statements(ticker)
        if not raw:
            return []
        return self._parse_statements(raw, statement_type, frequency)

    def get_fundamentals_daily(self, ticker: str) -> list[dict]:
        """Métricas diarias (marketCap, peRatio, pbRatio, eps, etc.)."""
        ticker = ticker.strip().upper()
        with self._GLOBAL_DAILY_LOCK:
            if ticker in self._GLOBAL_DAILY_CACHE:
                return self._GLOBAL_DAILY_CACHE[ticker]
        try:
            raw = self._get(f"/tiingo/fundamentals/{ticker}/daily")
            if not isinstance(raw, list):
                with self._GLOBAL_DAILY_LOCK:
                    self._GLOBAL_DAILY_CACHE[ticker] = []
                return []
            parsed = [
                {
                    "date": row.get("date", ""),
                    "marketCap": float(row.get("marketCap", 0) or 0),
                    "enterpriseValue": float(row.get("enterpriseValue", 0) or 0),
                    "peRatio": float(row.get("peRatio", 0) or 0),
                    "pbRatio": float(row.get("pbRatio", 0) or 0),
                    "psRatio": float(row.get("psRatio", 0) or 0),
                    "eps": float(row.get("eps", 0) or 0),
                    "dividendYield": float(row.get("dividendYield", 0) or 0),
                    "roe": float(row.get("roe", 0) or 0),
                    "roa": float(row.get("roa", 0) or 0),
                    "grossMargin": float(row.get("grossMargin", 0) or 0),
                    "operatingMargin": float(row.get("operatingMargin", 0) or 0),
                    "netMargin": float(row.get("netMargin", 0) or 0),
                    "debtToEquity": float(row.get("debtToEquity", 0) or 0),
                    "currentRatio": float(row.get("currentRatio", 0) or 0),
                    "quickRatio": float(row.get("quickRatio", 0) or 0),
                    "assetTurnover": float(row.get("assetTurnover", 0) or 0),
                    "inventoryTurnover": float(row.get("inventoryTurnover", 0) or 0),
                    "receivablesTurnover": float(row.get("receivablesTurnover", 0) or 0),
                    "revenueGrowth": float(row.get("revenueGrowth", 0) or 0),
                    "earningsGrowth": float(row.get("earningsGrowth", 0) or 0),
                }
                for row in raw
            ]
            with self._GLOBAL_DAILY_LOCK:
                self._GLOBAL_DAILY_CACHE[ticker] = parsed
            return parsed
        except Exception as e:
            logger.warning("Tiingo fundamentals daily failed for %s: %s", ticker, e)
            with self._GLOBAL_DAILY_LOCK:
                self._GLOBAL_DAILY_CACHE[ticker] = []
            return []

    def get_fundamentals_bundle(self, ticker: str) -> dict:
        """Paquete completo de fundamentales para CAN SLIM.
        Optimizado: un solo request HTTP para statements + uno para daily.
        """
        ticker = ticker.strip().upper()
        raw_statements = self._fetch_all_statements(ticker)
        daily = self.get_fundamentals_daily(ticker)
        return {
            "ticker": ticker,
            "income_statement_annual": self._parse_statements(raw_statements, "income_statement", "annual"),
            "income_statement_quarterly": self._parse_statements(raw_statements, "income_statement", "quarterly"),
            "balance_sheet_annual": self._parse_statements(raw_statements, "balance_sheet", "annual"),
            "balance_sheet_quarterly": self._parse_statements(raw_statements, "balance_sheet", "quarterly"),
            "cash_flow_annual": self._parse_statements(raw_statements, "cash_flow", "annual"),
            "cash_flow_quarterly": self._parse_statements(raw_statements, "cash_flow", "quarterly"),
            "daily_metrics": daily,
        }

    # ------------------------------------------------------------------
    # News
    # ------------------------------------------------------------------

    def get_news(
        self,
        tickers: Optional[list[str]] = None,
        tags: Optional[list[str]] = None,
        sources: Optional[list[str]] = None,
        limit: int = 20,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> list[dict]:
        """Noticias filtradas por tickers, tags o fuentes."""
        params: dict[str, Any] = {"limit": limit}
        if tickers:
            params["tickers"] = ",".join([t.strip().upper() for t in tickers])
        if tags:
            params["tags"] = ",".join(tags)
        if sources:
            params["sources"] = ",".join(sources)
        if start_date:
            params["startDate"] = start_date
        if end_date:
            params["endDate"] = end_date

        try:
            raw = self._get("/tiingo/news", params)
            if not isinstance(raw, list):
                return []
            return [
                {
                    "title": row.get("title", ""),
                    "description": row.get("description", ""),
                    "url": row.get("url", ""),
                    "publishedDate": row.get("publishedDate", ""),
                    "source": row.get("source", ""),
                    "tickers": row.get("tickers", []),
                    "tags": row.get("tags", []),
                    "sentiment": row.get("sentiment", {}),
                    "crawlDate": row.get("crawlDate", ""),
                }
                for row in raw
            ]
        except Exception as e:
            logger.warning("Tiingo news failed: %s", e)
            return []

    # ------------------------------------------------------------------
    # Corporate Actions
    # ------------------------------------------------------------------

    def get_dividends_corporate_actions(self, tickers: list[str], start_date: Optional[str] = None, end_date: Optional[str] = None) -> list[dict]:
        """Obtiene datos de dividendos del endpoint de Corporate Actions con cache."""
        tickers_str = ",".join(sorted([t.lower() for t in tickers]))
        cache_key = f"{tickers_str}|{start_date}|{end_date}"
        
        with self._GLOBAL_DIV_LOCK:
            if cache_key in self._GLOBAL_DIV_CACHE:
                return self._GLOBAL_DIV_CACHE[cache_key]
                
        params = {"tickers": tickers_str}
        if start_date:
            params["startDate"] = start_date
        if end_date:
            params["endDate"] = end_date
            
        try:
            # Endpoint actualizado de 'dividends' a 'distributions' para bulk
            raw = self._get("/tiingo/corporate-actions/distributions", params)
            if not isinstance(raw, list):
                return []
            
            results = []
            for row in raw:
                results.append({
                    "ticker": row.get("ticker", "").upper(),
                    "date": row.get("date", ""),
                    "declarationDate": row.get("declarationDate", ""),
                    "exDate": row.get("exDate", ""),
                    "recordDate": row.get("recordDate", ""),
                    "paymentDate": row.get("paymentDate", ""),
                    "amount": float(row.get("amount", 0) or 0),
                    "yield": float(row.get("yield", 0) or 0),
                })
            
            with self._GLOBAL_DIV_LOCK:
                self._GLOBAL_DIV_CACHE[cache_key] = results
            return results
        except Exception as e:
            logger.warning("Tiingo corporate actions dividends failed: %s", e)
            return []


    def get_bulk_eod_prices(self, tickers: list[str], start_date: str, end_date: str) -> dict[str, list[dict]]:
        """Fetch historical prices for multiple tickers in parallel using ThreadPoolExecutor."""
        if not tickers:
            return {}
        
        results = {}
        # Max concurrent for history depends on Tiingo tier, but 20 is safe for PRO
        with ThreadPoolExecutor(max_workers=20) as executor:
            future_to_ticker = {
                executor.submit(self.get_eod_prices, t, start_date, end_date): t 
                for t in tickers
            }
            for future in as_completed(future_to_ticker):
                ticker = future_to_ticker[future]
                try:
                    results[ticker] = future.result()
                except Exception as e:
                    logger.warning(f"Failed to fetch bulk EOD for {ticker}: {e}")
                    results[ticker] = []
        return results

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search_tickers(
        self, 
        query: str, 
        limit: int = 10, 
        columns: Optional[list[str]] = None,
        exact_ticker_match: bool = False,
        include_delisted: bool = False
    ) -> list[dict]:
        """Búsqueda avanzada de tickers, ETFs, cryptos.
        Usa parámetros optimizados para velocidad y profundidad de datos.
        """
        query = query.strip()
        if not query and not exact_ticker_match:
            return []
            
        params: dict[str, Any] = {"query": query}
        if limit: params["limit"] = limit
        if exact_ticker_match: params["exactTickerMatch"] = "true"
        if include_delisted: params["includeDelisted"] = "true"
        
        # Columnas soportadas por Tiingo Search API (Utilities)
        # Se removieron 'exchangeCode' y 'priceCurrency' que causaban 400 Bad Request
        if not columns:
            columns = ["ticker", "name", "assetType", "isActive", "permaTicker", "openFIGI"]
        
        params["columns"] = ",".join(columns)

        try:
            raw = self._get("/tiingo/utilities/search", params)
            if not isinstance(raw, list):
                return []
                
            results = []
            for item in raw:
                results.append({
                    "ticker": item.get("ticker", ""),
                    "name": item.get("name", ""),
                    "assetType": item.get("assetType", ""),
                    "isActive": item.get("isActive", True),
                    "permaTicker": item.get("permaTicker"),
                    "openFIGI": item.get("openFIGI"),
                })
            return results
        except Exception as e:
            logger.warning("Tiingo advanced search failed for '%s': %s", query, e)
            return []

    def get_china_prices(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        resample_freq: str = "daily"
    ) -> list[dict]:
        """Obtiene historial de precios para acciones de China (SSE/SZSE)."""
        ticker = ticker.strip().lower()
        params = {"resampleFreq": resample_freq}
        if start_date:
            params["startDate"] = start_date
        if end_date:
            params["endDate"] = end_date
            
        try:
            return self._get(f"/tiingo/china/{ticker}/prices", params)
        except Exception as e:
            logger.warning("Tiingo China prices failed for %s: %s", ticker, e)
            return []

    # ------------------------------------------------------------------
    # Forex (FX)
    # ------------------------------------------------------------------

    def get_fx_top(self, tickers: Optional[list[str]] = None) -> list[dict]:
        """Obtiene las cotizaciones actuales de Forex (FX)."""
        params = {}
        if tickers:
            params["tickers"] = ",".join([t.lower() for t in tickers])
        
        try:
            raw = self._get("/tiingo/fx/top", params)
            if not isinstance(raw, list):
                return []
            
            results = []
            for item in raw:
                results.append({
                    "ticker": item.get("ticker", "").upper(),
                    "quoteTimestamp": item.get("quoteTimestamp"),
                    "bidPrice": float(item.get("bidPrice", 0) or 0),
                    "bidSize": float(item.get("bidSize", 0) or 0),
                    "askPrice": float(item.get("askPrice", 0) or 0),
                    "askSize": float(item.get("askSize", 0) or 0),
                    "midPrice": float(item.get("midPrice", 0) or 0),
                })
            return results
        except Exception as e:
            logger.warning("Tiingo FX top failed: %s", e)
            return []

    def get_fx_prices(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        resample_freq: str = "1day"
    ) -> list[dict]:
        """Obtiene el historial de precios de un par Forex."""
        ticker = ticker.strip().lower()
        params = {"resampleFreq": resample_freq}
        if start_date:
            params["startDate"] = start_date
        if end_date:
            params["endDate"] = end_date
            
        try:
            raw = self._get(f"/tiingo/fx/{ticker}/prices", params)
            if not isinstance(raw, list):
                return []
            
            results = []
            for row in raw:
                results.append({
                    "date": row.get("date", ""),
                    "open": float(row.get("open", 0) or 0),
                    "high": float(row.get("high", 0) or 0),
                    "low": float(row.get("low", 0) or 0),
                    "close": float(row.get("close", 0) or 0),
                })
            return results
        except Exception as e:
            logger.warning("Tiingo FX prices failed for %s: %s", ticker, e)
            return []

    # ------------------------------------------------------------------
    # Crypto
    # ------------------------------------------------------------------

    def get_crypto_prices(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        freq: str = "1day",
    ) -> list[dict]:
        """Precios EOD de crypto. ticker formato 'btcusd'."""
        ticker = ticker.strip().lower()
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

        params: dict[str, Any] = {
            "tickers": ticker,
            "startDate": start_date,
            "endDate": end_date,
            "resampleFreq": freq,
        }
        try:
            raw = self._get("/tiingo/crypto/prices", params)
            # Tiingo retorna lista de dicts con priceData
            if not isinstance(raw, list) or not raw:
                return []
            # Cada entrada tiene "ticker" y "priceData"
            all_prices = []
            for entry in raw:
                price_data = entry.get("priceData", [])
                for row in price_data:
                    all_prices.append({
                        "date": row.get("date", ""),
                        "open": float(row.get("open", 0) or 0),
                        "high": float(row.get("high", 0) or 0),
                        "low": float(row.get("low", 0) or 0),
                        "close": float(row.get("close", 0) or 0),
                        "volume": float(row.get("volume", 0) or 0),
                        "tradesDone": int(row.get("tradesDone", 0) or 0),
                    })
            all_prices.sort(key=lambda x: x["date"])
            return all_prices
        except Exception as e:
            logger.warning("Tiingo crypto prices failed for %s: %s", ticker, e)
            return []

    def get_crypto_metadata(self, ticker: str) -> dict:
        """Metadata de crypto. ticker formato 'btcusd'."""
        ticker = ticker.strip().lower()
        try:
            raw = self._get("/tiingo/crypto", params={"tickers": ticker})
            if isinstance(raw, list) and raw:
                item = raw[0]
                return {
                    "ticker": item.get("ticker", ticker),
                    "name": item.get("name", ""),
                    "baseCurrency": item.get("baseCurrency", ""),
                    "quoteCurrency": item.get("quoteCurrency", ""),
                    "exchange": item.get("exchangeCode", ""),
                }
            return {}
        except Exception as e:
            logger.warning("Tiingo crypto metadata failed for %s: %s", ticker, e)
            return {}

    def get_top_crypto_tickers(self) -> list[str]:
        """Lista hardcodeada de cryptos populares soportadas por Tiingo."""
        return [
            "btcusd",
            "ethusd",
            "solusd",
            "adausd",
            "dotusd",
            "linkusd",
            "xrpusd",
            "ltcusd",
            "bchusd",
            "dogeusd",
            "avaxusd",
            "maticusd",
            "uniusd",
            "aaveusd",
            "snxusd",
        ]

    # ------------------------------------------------------------------
    # Bulk helpers (para screener / quotes)
    # ------------------------------------------------------------------

    def get_bulk_iex_quotes(self, tickers: list[str]) -> dict[str, dict]:
        """Obtiene quotes en tiempo real para múltiples tickers vía IEX en UNA sola request (con chunking interno)."""
        if not tickers:
            return {}
        
        # Tiingo limits URL length. We chunk to 100 tickers per request for safety.
        CHUNK_SIZE = 100
        all_results = {}
        
        for i in range(0, len(tickers), CHUNK_SIZE):
            chunk = tickers[i:i + CHUNK_SIZE]
            try:
                tickers_str = ",".join([t.strip().upper() for t in chunk])
                raw = self._get("/iex/", params={"tickers": tickers_str})
                if not isinstance(raw, list):
                    continue
                
                for item in raw:
                    ticker = item.get("ticker", "").upper()
                    if ticker:
                        # Normalizar a estructura común
                        all_results[ticker] = {
                            "ticker": ticker,
                            "price": item.get("last") or item.get("tngoLast") or 0,
                            "prevClose": item.get("prevClose") or 0,
                            "open": item.get("open") or 0,
                            "high": item.get("high") or 0,
                            "low": item.get("low") or 0,
                            "volume": item.get("volume") or 0,
                            "change": ((item.get("last") or item.get("tngoLast") or 0) - (item.get("prevClose") or 0)) if item.get("prevClose") else 0,
                            "change_percent": (((item.get("last") or item.get("tngoLast") or 0) - (item.get("prevClose") or 0)) / item.get("prevClose") * 100) if item.get("prevClose") else 0,
                            "source": "tiingo_iex"
                        }
            except Exception as e:
                logger.warning("Tiingo bulk IEX chunk failed: %s", e)
                
        return all_results

    def get_bulk_crypto_quotes(self, tickers: list[str]) -> dict[str, dict]:
        """Obtiene quotes para múltiples cryptos en UNA sola request usando el endpoint /top."""
        if not tickers:
            return {}
        try:
            tickers_str = ",".join([t.strip().lower() for t in tickers])
            # Usamos /tiingo/crypto/top para obtener el último precio real sin requerir startDate/endDate
            raw = self._get("/tiingo/crypto/top", params={"tickers": tickers_str})
            if not isinstance(raw, list):
                return {}
            
            results = {}
            for item in raw:
                ticker = item.get("ticker", "").lower()
                if ticker:
                    # El endpoint /top retorna un objeto con 'lastPrice'
                    results[ticker] = {
                        "ticker": ticker,
                        "price": item.get("lastPrice", 0),
                        "volume": 0, # /top no suele traer volumen acumulado diario
                        "change": 0,
                        "change_percent": 0,
                        "source": "tiingo_crypto_top"
                    }
            return results
        except Exception as e:
            logger.warning("Tiingo bulk crypto failed: %s", e)
            return {}

    def get_bulk_quotes(self, tickers: list[str]) -> dict[str, dict]:
        """Obtiene último precio para múltiples tickers usando IEX (más eficiente).
        Cae a paralelo con ThreadPoolExecutor solo si IEX falla o no encuentra el ticker.
        """
        if not tickers:
            return {}
        
        # 1. Intentar IEX primero (bulk — single HTTP request)
        results = self.get_bulk_iex_quotes(tickers)
        
        # 2. Identify tickers missing or with price 0
        missing = [t for t in tickers if not results.get(t) or not results.get(t, {}).get("price") or results.get(t, {}).get("price", 0) <= 0]
        
        if missing:
            # Parallel fallback to EOD for all missing tickers at once
            def _fetch_eod_fallback(ticker: str) -> tuple[str, dict]:
                try:
                    latest = self.get_latest_price(ticker)
                    meta = self.get_metadata(ticker)
                    if latest and latest.get("close"):
                        return ticker, {
                            "ticker": ticker,
                            "price": latest.get("close") or 0,
                            "change": (latest.get("close") or 0) - (latest.get("open") or 0),
                            "change_percent": (((latest.get("close") or 0) - (latest.get("open") or 0)) / latest.get("open") * 100) if latest.get("open") else 0,
                            "volume": latest.get("volume") or 0,
                            "name": meta.get("name", ticker),
                            "sector": meta.get("sector", ""),
                            "exchange": meta.get("exchangeCode", ""),
                            "source": "tiingo_eod"
                        }
                except Exception as e:
                    logger.debug("Bulk fallback failed for %s: %s", ticker, e)
                return ticker, None

            with ThreadPoolExecutor(max_workers=min(len(missing), 20)) as pool:
                futures = {pool.submit(_fetch_eod_fallback, t): t for t in missing}
                for future in as_completed(futures):
                    ticker, data = future.result()
                    if data:
                        results[ticker] = data
                    elif results.get(ticker):
                        pass  # Keep whatever IEX returned (even if price 0)

        # 3. Bulk fetch missing names/sectors from metadata cache
        needs_meta = [t for t, data in results.items() if data and (not data.get("name") or data["name"] == t)]
        if needs_meta:
            meta_map = self.get_bulk_metadata(needs_meta)
            for t in needs_meta:
                m = meta_map.get(t, {})
                if t in results and results[t]:
                    results[t]["name"] = m.get("name", t)
                    results[t]["sector"] = m.get("sector", "")

        return results

    def get_fundamentals_daily_latest(self, ticker: str) -> dict:
        """Última métrica diaria disponible (marketCap, pe, etc.)."""
        metrics = self.get_fundamentals_daily(ticker)
        if metrics:
            return metrics[0]
        return {}

    def get_bulk_fundamentals_daily_latest(self, tickers: list[str], max_concurrent: int = 50) -> dict[str, dict]:
        """Fetch latest daily fundamentals for many tickers using httpx.AsyncClient.

        Bypasses the sync rate limiter and fires up to *max_concurrent*
        requests in parallel via async I/O.  Benchmarked at ~2x faster than
        the ThreadPoolExecutor approach for 376 tickers (10s vs 19s).

        Returns ``{TICKER: {marketCap, peRatio, ...}, ...}``.
        """
        tickers_upper = [t.strip().upper() for t in tickers]

        # 1. Resolve from cache first
        results: dict[str, dict] = {}
        to_fetch: list[str] = []
        with self._GLOBAL_DAILY_LOCK:
            for t in tickers_upper:
                if t in self._GLOBAL_DAILY_CACHE and self._GLOBAL_DAILY_CACHE[t]:
                    results[t] = self._GLOBAL_DAILY_CACHE[t][0]
                else:
                    to_fetch.append(t)

        if not to_fetch:
            return results

        # 2. Async concurrent fetch for cache misses
        async def _fetch_all():
            sem = asyncio.Semaphore(max_concurrent)
            async with httpx.AsyncClient(
                base_url=self.BASE_URL,
                timeout=15.0,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Token {self.api_key}",
                },
                limits=httpx.Limits(
                    max_connections=max_concurrent,
                    max_keepalive_connections=20,
                ),
            ) as aclient:
                async def _one(ticker: str):
                    async with sem:
                        for attempt in range(2):
                            try:
                                r = await aclient.get(f"/tiingo/fundamentals/{ticker}/daily")
                                if r.status_code == 429:
                                    await asyncio.sleep(2 ** attempt)
                                    continue
                                if r.status_code == 200:
                                    raw = r.json()
                                    if isinstance(raw, list) and raw:
                                        parsed = [{
                                            "date": row.get("date", ""),
                                            "marketCap": float(row.get("marketCap", 0) or 0),
                                            "enterpriseValue": float(row.get("enterpriseValue", 0) or 0),
                                            "peRatio": float(row.get("peRatio", 0) or 0),
                                            "pbRatio": float(row.get("pbRatio", 0) or 0),
                                            "psRatio": float(row.get("psRatio", 0) or 0),
                                            "eps": float(row.get("eps", 0) or 0),
                                            "dividendYield": float(row.get("dividendYield", 0) or 0),
                                            "roe": float(row.get("roe", 0) or 0),
                                            "roa": float(row.get("roa", 0) or 0),
                                            "grossMargin": float(row.get("grossMargin", 0) or 0),
                                            "operatingMargin": float(row.get("operatingMargin", 0) or 0),
                                            "netMargin": float(row.get("netMargin", 0) or 0),
                                            "debtToEquity": float(row.get("debtToEquity", 0) or 0),
                                            "currentRatio": float(row.get("currentRatio", 0) or 0),
                                            "quickRatio": float(row.get("quickRatio", 0) or 0),
                                            "assetTurnover": float(row.get("assetTurnover", 0) or 0),
                                            "inventoryTurnover": float(row.get("inventoryTurnover", 0) or 0),
                                            "receivablesTurnover": float(row.get("receivablesTurnover", 0) or 0),
                                            "revenueGrowth": float(row.get("revenueGrowth", 0) or 0),
                                            "earningsGrowth": float(row.get("earningsGrowth", 0) or 0),
                                        } for row in raw]
                                        with self._GLOBAL_DAILY_LOCK:
                                            self._GLOBAL_DAILY_CACHE[ticker] = parsed
                                        return ticker, parsed[0]
                                return ticker, {}
                            except (httpx.ReadTimeout, httpx.ConnectTimeout):
                                if attempt == 0:
                                    await asyncio.sleep(0.5)
                                else:
                                    return ticker, {}
                            except Exception as exc:
                                logger.debug("Bulk fundamentals daily error for %s: %s", ticker, exc)
                                return ticker, {}
                        return ticker, {}

                return await asyncio.gather(*[_one(t) for t in to_fetch])

        # Run the async fetch — works whether called from sync or async context
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fetched = pool.submit(lambda: asyncio.run(_fetch_all())).result()
        else:
            fetched = asyncio.run(_fetch_all())

        for ticker, data in fetched:
            if data:
                results[ticker] = data

        return results

    # ------------------------------------------------------------------
    # Funds & ETFs Holdings
    # ------------------------------------------------------------------

    def get_fund_holdings(self, ticker: str) -> list[dict]:
        """Obtiene las posiciones (holdings) de un ETF o Mutual Fund."""
        ticker = ticker.strip().upper()
        try:
            raw = self._get(f"/tiingo/funds/{ticker}/holdings")
            if not isinstance(raw, list):
                return []
            
            results = []
            for h in raw:
                results.append({
                    "ticker": h.get("ticker", "N/A"),
                    "name": h.get("name", "Unknown"),
                    "weight": float(h.get("percentage", 0) or 0) * 100,
                    "shares": float(h.get("shares", 0) or 0),
                    "value": float(h.get("value", 0) or 0)
                })
            results.sort(key=lambda x: x["weight"], reverse=True)
            return results
        except Exception as e:
            logger.warning("Tiingo fund holdings failed for %s: %s", ticker, e)
            return []

    def get_etf_fees(self, ticker: str) -> dict:
        """Obtiene la estructura de comisiones (Expense Ratio) de un ETF."""
        ticker = ticker.strip().upper()
        try:
            raw = self._get(f"/tiingo/etf/{ticker}/fees")
            if not isinstance(raw, list) or not raw:
                return {}
            # Tiingo retorna una lista, el primero es el más reciente
            return raw[0]
        except Exception as e:
            logger.warning("Tiingo ETF fees failed for %s: %s", ticker, e)
            return {}

    # ------------------------------------------------------------------
    # Market Trending (IEX Top Movers)
    # ------------------------------------------------------------------

    def get_top_iex_movers(self) -> list[dict]:
        """Obtiene los top movers del mercado vía IEX (Tiingo Real-time)."""
        try:
            raw = self._get("/iex/")
            if not isinstance(raw, list):
                return []
            movers = sorted(raw, key=lambda x: x.get("volume", 0) or 0, reverse=True)
            return movers[:15]
        except Exception as e:
            logger.warning("Tiingo IEX movers failed: %s", e)
            return []

    # ------------------------------------------------------------------
    # AllInvestView Logos
    # ------------------------------------------------------------------

    def get_logo_url(self, ticker: str) -> str:
        """Obtiene la URL del logo de AllInvestView vía su CDN."""
        ticker = ticker.strip().upper()
        # Intentar obtener el dominio de la empresa
        domain = self._get_domain_for_ticker(ticker)
        if domain:
            return f"https://cdn.tickerlogos.com/{domain}"
        return ""

    def _get_domain_for_ticker(self, ticker: str) -> Optional[str]:
        """Busca el dominio del sitio web asociado al ticker en AllInvestView. Con cache en memoria."""
        # Cache en memoria para evitar rate limiting
        if not hasattr(self, '_logo_cache'):
            self._logo_cache = {}
        if ticker in self._logo_cache:
            return self._logo_cache[ticker]
        try:
            r = httpx.get(f"https://www.allinvestview.com/api/logo-search/?q={ticker}", timeout=3.0)
            if r.status_code == 429:
                # Rate limited - devolver vacío sin cachear
                return None
            if r.status_code == 200:
                data = r.json()
                domain = None
                if isinstance(data, dict):
                    results = data.get("results")
                    if isinstance(results, list) and len(results) > 0:
                        domain = results[0].get("website")
                    else:
                        domain = data.get("website")
                elif isinstance(data, list) and len(data) > 0:
                    domain = data[0].get("website")
                self._logo_cache[ticker] = domain
                return domain
        except Exception as e:
            logger.debug("Logo search failed for %s: %s", ticker, e)
        self._logo_cache[ticker] = None
        return None

    # ------------------------------------------------------------------
    # Earnings Calendar
    # ------------------------------------------------------------------

    def get_upcoming_earnings(self, ticker: str) -> Optional[str]:
        """Busca la próxima fecha de reporte de ganancias en Tiingo Fundamentals."""
        try:
            daily = self.get_fundamentals_daily_latest(ticker)
            # Tiingo Fundamentals Daily suele incluir 'nextEarningsDate'
            return daily.get("nextEarningsDate")
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Full stock bundle (compatibilidad con YahooFinanceClient)
    # ------------------------------------------------------------------

    def get_full_bundle(self, ticker: str) -> dict:
        """Bundle completo compatible con el pipeline CAN SLIM existente.
        Optimizado: paraleliza requests independientes y elimina duplicados.
        """
        ticker = ticker.strip().upper()
        result: dict[str, Any] = {"symbol": ticker}

        # --- Wave 1: requests independientes en paralelo -----------------
        def _fetch_meta() -> dict:
            return self.get_metadata(ticker)

        def _fetch_prices() -> list[dict]:
            return self.get_eod_prices(ticker)

        def _fetch_daily() -> list[dict]:
            return self.get_fundamentals_daily(ticker)

        def _fetch_statements() -> list[dict]:
            return self._fetch_all_statements(ticker)

        def _fetch_news() -> list[dict]:
            return self.get_news(tickers=[ticker], limit=10)

        tasks = {
            "meta": _fetch_meta,
            "prices": _fetch_prices,
            "daily": _fetch_daily,
            "statements": _fetch_statements,
            "news": _fetch_news,
        }

        fetched: dict[str, Any] = {}
        with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
            futures = {pool.submit(fn): name for name, fn in tasks.items()}
            for future in as_completed(futures):
                name = futures[future]
                try:
                    fetched[name] = future.result()
                except Exception as e:
                    logger.warning("Full bundle fetch failed for %s/%s: %s", ticker, name, e)
                    fetched[name] = [] if name in ("prices", "daily", "news", "statements") else {}

        meta = fetched.get("meta") or {}
        prices = fetched.get("prices") or []
        daily_list = fetched.get("daily") or []
        all_statements = fetched.get("statements") or []
        news = fetched.get("news") or []

        # Latest price derivado del historial (evita request duplicado)
        latest = prices[-1] if prices else {}
        daily = daily_list[-1] if daily_list else {}

        result["name"] = meta.get("name") or ticker
        result["sector"] = meta.get("sector", "")
        result["industry"] = meta.get("industry", "")
        result["exchange"] = meta.get("exchangeCode", "")
        result["country"] = meta.get("country", "")
        result["business_summary"] = meta.get("description", "")
        result["price"] = latest.get("close", 0)
        result["volume"] = latest.get("volume", 0)
        result["marketCap"] = daily.get("marketCap", 0)
        result["pe"] = daily.get("peRatio", 0)
        result["forwardPE"] = 0
        result["eps"] = daily.get("eps", 0)
        result["dividendYield"] = daily.get("dividendYield", 0)
        result["roe"] = daily.get("roe", 0)
        result["roa"] = daily.get("roa", 0)
        result["grossMargin"] = daily.get("grossMargin", 0)
        result["operatingMargin"] = daily.get("operatingMargin", 0)
        result["netMargin"] = daily.get("netMargin", 0)
        result["debtToEquity"] = daily.get("debtToEquity", 0)
        result["currentRatio"] = daily.get("currentRatio", 0)
        result["revenueGrowth"] = daily.get("revenueGrowth", 0)
        result["earningsGrowth"] = daily.get("earningsGrowth", 0)
        result["price_history"] = prices

        # Fundamentals derivados del único batch de statements
        fundamentals = {
            "income_statement_annual": self._parse_statements(all_statements, "income_statement", "annual"),
            "income_statement_quarterly": self._parse_statements(all_statements, "income_statement", "quarterly"),
            "balance_sheet_annual": self._parse_statements(all_statements, "balance_sheet", "annual"),
            "balance_sheet_quarterly": self._parse_statements(all_statements, "balance_sheet", "quarterly"),
            "cash_flow_annual": self._parse_statements(all_statements, "cash_flow", "annual"),
            "cash_flow_quarterly": self._parse_statements(all_statements, "cash_flow", "quarterly"),
            "daily_metrics": daily_list,
        }
        result["income_statement_quarterly"] = fundamentals["income_statement_quarterly"]
        result["income_statement_annual"] = fundamentals["income_statement_annual"]

        result["financial_ratios"] = [
            {
                "date": "current",
                "returnOnEquity": daily.get("roe", 0),
                "returnOnAssets": daily.get("roa", 0),
                "debtEquityRatio": daily.get("debtToEquity", 0),
                "currentRatio": daily.get("currentRatio", 0),
                "priceEarningsRatio": daily.get("peRatio", 0),
                "priceToBookRatio": daily.get("pbRatio", 0),
                "grossProfitMargin": daily.get("grossMargin", 0),
                "operatingProfitMargin": daily.get("operatingMargin", 0),
                "netProfitMargin": daily.get("netMargin", 0),
                "earningsYield": round(1 / daily["peRatio"], 4) if daily.get("peRatio", 0) > 0 else 0,
                "freeCashFlowYield": 0,
                "dividendYield": daily.get("dividendYield", 0),
            }
        ]

        bs = fundamentals["balance_sheet_annual"]
        if bs:
            latest_bs = bs[0]
            result["balance_sheet"] = {
                "totalAssets": latest_bs.get("totalAssets", 0),
                "totalLiabilities": latest_bs.get("totalLiabilities", 0),
                "totalEquity": latest_bs.get("stockholdersEquity", latest_bs.get("totalEquity", 0)),
                "totalDebt": latest_bs.get("totalDebt", 0),
                "cash": latest_bs.get("cashAndCashEquivalents", latest_bs.get("cash", 0)),
                "date": latest_bs.get("date", ""),
            }
        else:
            result["balance_sheet"] = {}

        cf = fundamentals["cash_flow_annual"]
        if cf:
            latest_cf = cf[0]
            result["cash_flow_summary"] = {
                "operatingCashFlow": latest_cf.get("operatingCashFlow", 0),
                "capitalExpenditure": latest_cf.get("capitalExpenditure", latest_cf.get("capex", 0)),
                "freeCashFlow": latest_cf.get("freeCashFlow", 0),
                "date": latest_cf.get("date", ""),
            }
        else:
            result["cash_flow_summary"] = {}

        result["news"] = news
        return result


class TiingoWSClient:
    """Cliente WebSocket para Tiingo. Soporta IEX y Crypto."""

    WSS_IEX = "wss://api.tiingo.com/iex"
    WSS_CRYPTO = "wss://api.tiingo.com/crypto"

    # Reconnect limits to prevent infinite retry storms
    MAX_RETRIES = 5
    CONNECT_TIMEOUT = 15  # seconds for the initial handshake
    BACKOFF_BASE = 2.0
    BACKOFF_MAX = 30.0

    def __init__(self, api_key: str):
        self.api_key = api_key
        self._stop_event = asyncio.Event()

    async def stream_iex(self, tickers: list[str], callback: Callable[[dict], Coroutine]):
        """Stream de quotes IEX en tiempo real."""
        await self._stream(self.WSS_IEX, [t.upper() for t in tickers], callback)

    async def stream_crypto(self, tickers: list[str], callback: Callable[[dict], Coroutine]):
        """Stream de quotes Crypto en tiempo real."""
        await self._stream(self.WSS_CRYPTO, [t.lower() for t in tickers], callback)

    async def _stream(self, url: str, tickers: list[str], callback: Callable[[dict], Coroutine]):
        auth_msg = {
            "eventName": "subscribe",
            "authorization": self.api_key,
            "eventData": {"tickers": tickers}
        }

        attempt = 0
        while attempt < self.MAX_RETRIES and not self._stop_event.is_set():
            ws = None
            try:
                ws = await asyncio.wait_for(
                    websockets.connect(url, open_timeout=self.CONNECT_TIMEOUT),
                    timeout=self.CONNECT_TIMEOUT + 5,
                )
                attempt = 0  # reset on successful connect
                await ws.send(json.dumps(auth_msg))

                async for message in ws:
                    if self._stop_event.is_set():
                        break

                    data = json.loads(message)
                    if isinstance(data, dict) and data.get("message") == "Success":
                        logger.info("Tiingo WS connected successfully")
                        continue

                    if isinstance(data, list) and len(data) >= 4:
                        msg_type = data[0]
                        if msg_type in ("Q", "T", "A"):
                            parsed = {
                                "type": msg_type,
                                "ticker": data[1],
                                "timestamp": data[2],
                                "price": data[4] if msg_type == "Q" else data[5],
                                "size": data[5] if msg_type == "Q" else data[4],
                            }
                            await callback(parsed)

                if self._stop_event.is_set():
                    break

            except (asyncio.TimeoutError, OSError) as e:
                attempt += 1
                delay = min(self.BACKOFF_BASE ** attempt, self.BACKOFF_MAX)
                logger.warning(
                    "Tiingo WS connect failed (attempt %d/%d): %s — retrying in %.1fs",
                    attempt, self.MAX_RETRIES, e, delay,
                )
                await asyncio.sleep(delay)
            except websockets.ConnectionClosed:
                attempt += 1
                logger.warning("Tiingo WS connection closed, reconnecting (attempt %d/%d)...", attempt, self.MAX_RETRIES)
            except Exception as e:
                attempt += 1
                logger.error("Tiingo WS error (attempt %d/%d): %s", attempt, self.MAX_RETRIES, e)
                await asyncio.sleep(min(self.BACKOFF_BASE ** attempt, self.BACKOFF_MAX))
            finally:
                if ws is not None:
                    try:
                        await ws.close()
                    except Exception:
                        pass

        if attempt >= self.MAX_RETRIES:
            logger.error("Tiingo WS exhausted %d retries for %s — giving up.", self.MAX_RETRIES, url)

    def stop(self):
        self._stop_event.set()
