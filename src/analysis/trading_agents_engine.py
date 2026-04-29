"""
TradingAgents Engine — Motor de debate multi-agente para can_slim_app.

Basado en la arquitectura de TradingAgents (github.com/TauricResearch/TradingAgents)
adaptado e integrado con el pipeline de can_slim_app.

Flujo:
  1. News Analyst      — analiza noticias ticker + noticias globales macro
  2. Fundamentals Analyst — análisis profundo de estados financieros
  3. Market Analyst    — indicadores técnicos + precio
  4. Social Analyst    — sentimiento Reddit/StockTwits/Finnhub
  5. Bull Researcher   — caso alcista con memoria BM25
  6. Bear Researcher   — caso bajista con memoria BM25
  7. Research Manager  — juez del debate → plan de inversión
  8. Risk Manager      — debate Agresivo/Conservador/Neutral → decisión final
"""

import json
import logging
import os
import re
from datetime import datetime, timedelta
from typing import Optional

from src.cache import tiingo_adapter as yf_cache
from src.api_clients.tiingo_client import TiingoClient

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────
# MEMORIA BM25 (sin dependencias externas)
# ─────────────────────────────────────────────────────────


class FinancialMemory:
    """
    Memoria de situaciones financieras usando BM25 para recuperación léxica.
    No requiere API, funciona 100% offline.
    Adaptado de TradingAgents/tradingagents/agents/utils/memory.py
    """

    def __init__(self, name: str):
        self.name = name
        self.documents: list[str] = []
        self.recommendations: list[str] = []
        self._bm25 = None

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"\b\w+\b", text.lower())

    def _rebuild(self):
        try:
            from rank_bm25 import BM25Okapi

            if self.documents:
                self._bm25 = BM25Okapi([self._tokenize(d) for d in self.documents])
            else:
                self._bm25 = None
        except ImportError:
            self._bm25 = None

    def add(self, situation: str, recommendation: str):
        self.documents.append(situation)
        self.recommendations.append(recommendation)
        self._rebuild()

    def get(self, query: str, n: int = 2) -> list[dict]:
        if not self._bm25 or not self.documents:
            return []
        scores = self._bm25.get_scores(self._tokenize(query))
        top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:n]
        max_s = max(scores) if max(scores) > 0 else 1
        return [
            {
                "situation": self.documents[i],
                "recommendation": self.recommendations[i],
                "score": scores[i] / max_s,
            }
            for i in top
        ]

    def __len__(self):
        return len(self.documents)


# ─────────────────────────────────────────────────────────
# HERRAMIENTAS DE DATOS
# ─────────────────────────────────────────────────────────


def _fetch_ticker_news(ticker: str, days_back: int = 14) -> str:
    """Obtiene noticias recientes del ticker via Tiingo."""
    try:
        key = os.getenv("TIINGO_API", "")
        if not key:
            return f"No se encontraron noticias para {ticker}."
        client = TiingoClient(key)
        news = client.get_news(tickers=[ticker], limit=25)
        client.close()
        if not news:
            return f"No se encontraron noticias para {ticker}."

        end_dt = datetime.now()
        start_dt = end_dt - timedelta(days=days_back)

        articles = []
        for article in news:
            title = article.get("title", "Sin título")
            summary = article.get("description", "")
            provider = article.get("source", "Desconocido")
            url = article.get("url", "")
            pub_str = article.get("publishedDate", "")
            try:
                pub_dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00")).replace(tzinfo=None)
                if not (start_dt <= pub_dt <= end_dt):
                    continue
                date_label = pub_dt.strftime("%Y-%m-%d")
            except Exception:
                date_label = "fecha desconocida"

            art_text = f"**[{date_label}] {title}** (Fuente: {provider})\n"
            if summary:
                art_text += f"  {summary[:300]}\n"
            if url:
                art_text += f"  URL: {url}\n"
            articles.append(art_text)

        if not articles:
            return f"No se encontraron noticias para {ticker} en los últimos {days_back} días."

        return (
            f"## Noticias Recientes de {ticker} (últimos {days_back} días):\n\n"
            + "\n".join(articles)
        )
    except Exception as e:
        return f"Error obteniendo noticias de {ticker}: {e}"


def _fetch_global_macro_news(days_back: int = 7) -> str:
    """
    Noticias macro globales no disponibles en modo 100% Tiingo.
    """
    return "Noticias macro globales no disponibles en modo Tiingo."


def _fetch_insider_transactions(ticker: str) -> str:
    """Transacciones de insiders no disponibles en Tiingo Free."""
    return f"Transacciones de insiders no disponibles para {ticker} (Tiingo Free no provee este dato)."


def _fetch_fundamentals_deep(ticker: str) -> str:
    """
    Obtiene datos fundamentales profundos via Tiingo adapter.
    Incluye métricas CAN SLIM: EPS growth, revenue growth, ROE, etc.
    """
    try:
        info = yf_cache.get_ticker_info(ticker)

        # Campos clave de fundamentales
        fields = [
            ("Nombre", info.get("longName") or info.get("shortName")),
            ("Sector", info.get("sector")),
            ("Industria", info.get("industry")),
            ("Market Cap", info.get("marketCap")),
            ("P/E (TTM)", info.get("trailingPE")),
            ("Precio/Book", info.get("priceToBook")),
            ("EPS (TTM)", info.get("trailingEps")),
            ("Rendimiento Dividendo", info.get("dividendYield")),
            ("Beta", info.get("beta")),
            ("Ingresos (TTM)", info.get("totalRevenue")),
            ("Ganancia Bruta", info.get("grossProfits")),
            ("EBITDA", info.get("ebitda")),
            ("Ingreso Neto", info.get("netIncomeToCommon")),
            ("Margen de Ganancia", info.get("profitMargins")),
            ("Margen Operativo", info.get("operatingMargins")),
            ("Retorno sobre Patrimonio (ROE)", info.get("returnOnEquity")),
            ("Retorno sobre Activos (ROA)", info.get("returnOnAssets")),
            ("Deuda/Patrimonio", info.get("debtToEquity")),
            ("Current Ratio", info.get("currentRatio")),
            ("Valor en Libros", info.get("bookValue")),
            ("Flujo de Caja Libre", info.get("freeCashflow")),
            ("Crecimiento de Ingresos", info.get("revenueGrowth")),
            ("Crecimiento de Ganancias", info.get("earningsGrowth")),
        ]

        lines = [f"# Datos Fundamentales Profundos: {ticker.upper()}\n"]
        for label, val in fields:
            if val is not None and val != 0:
                if isinstance(val, float) and label in (
                    "ROE", "ROA", "Margen de Ganancia", "Margen Operativo",
                    "Rendimiento Dividendo", "Crecimiento de Ingresos", "Crecimiento de Ganancias",
                ):
                    lines.append(f"{label}: {val * 100:.2f}%")
                elif isinstance(val, (int, float)) and val > 1e9:
                    lines.append(f"{label}: ${val / 1e9:.2f}B")
                elif isinstance(val, (int, float)) and val > 1e6:
                    lines.append(f"{label}: ${val / 1e6:.2f}M")
                else:
                    lines.append(f"{label}: {val}")

        # Estado de resultados anual
        try:
            a_income = yf_cache.get_income_stmt(ticker)
            if a_income is not None and not a_income.empty:
                lines.append("\n## Estado de Resultados Anual (últimos 4 años):")
                a_t = a_income.T
                cols_of_interest = ["TotalRevenue", "NetIncome", "BasicEPS", "DilutedEPS", "EBITDA"]
                available = [c for c in cols_of_interest if c in a_t.columns]
                if available:
                    subset = a_t[available].head(5)
                    lines.append(subset.to_string())

                    # CAGR de EPS (criterio A)
                    eps_col = "DilutedEPS" if "DilutedEPS" in a_t.columns else "BasicEPS"
                    if eps_col in a_t.columns:
                        eps_annual = a_t[eps_col].dropna().tolist()
                        if len(eps_annual) >= 2 and eps_annual[-1] > 0 and eps_annual[0] > 0:
                            n = len(eps_annual) - 1
                            cagr = ((eps_annual[0] / eps_annual[-1]) ** (1 / n) - 1) * 100
                            lines.append(f"\n  **CAGR EPS {n} años: {cagr:+.1f}%**")
        except Exception as e:
            lines.append(f"\n[Error obteniendo estado anual: {e}]")

        # Balance general
        try:
            bs = yf_cache.get_balance_sheet(ticker)
            if bs is not None and not bs.empty:
                lines.append("\n## Balance General (último año):")
                bs_t = bs.T
                bs_cols = ["TotalAssets", "TotalLiabilities", "StockholdersEquity", "TotalDebt", "CashAndCashEquivalents", "CurrentAssets", "CurrentLiabilities"]
                available = [c for c in bs_cols if c in bs_t.columns]
                if available:
                    lines.append(bs_t[available].head(2).to_string())
        except Exception as e:
            lines.append(f"\n[Error obteniendo balance: {e}]")

        # Flujo de caja
        try:
            cf = yf_cache.get_cashflow(ticker)
            if cf is not None and not cf.empty:
                lines.append("\n## Flujo de Caja (últimos 2 años):")
                cf_t = cf.T
                cf_cols = ["OperatingCashFlow", "FreeCashFlow", "CapitalExpenditure"]
                available = [c for c in cf_cols if c in cf_t.columns]
                if available:
                    lines.append(cf_t[available].head(2).to_string())
        except Exception as e:
            lines.append(f"\n[Error obteniendo flujo de caja: {e}]")

        return "\n".join(lines)

    except Exception as e:
        return f"Error obteniendo fundamentales profundos de {ticker}: {e}"


def _build_market_summary(stock_data: dict) -> str:
    """Construye un resumen técnico/mercado a partir del data_pipeline de can_slim_app."""
    if not stock_data:
        return "No hay datos de mercado disponibles."

    lines = ["## Resumen Técnico de Mercado:\n"]
    price = stock_data.get("price")
    if price:
        lines.append(f"Precio actual: ${price}")
    year_high = stock_data.get("yearHigh")
    year_low = stock_data.get("yearLow")
    if year_high and year_low:
        lines.append(f"Rango 52 semanas: ${year_low} - ${year_high}")
        if price and year_high:
            pct_from_high = (price / year_high) * 100
            lines.append(f"Precio como % del máximo 52s: {pct_from_high:.1f}%")

    # Indicadores técnicos
    tech = stock_data.get("technical_indicators", {})
    if tech:
        lines.append("\n### Indicadores Técnicos:")
        for ind in ("sma_50", "sma_200", "ema_12", "ema_26"):
            vals = tech.get(ind, [])
            if vals and isinstance(vals, list) and len(vals) > 0:
                v = vals[0]
                if isinstance(v, dict):
                    val = v.get("value") or v.get("SMA") or v.get("EMA")
                else:
                    val = v
                if val is not None:
                    lines.append(f"  {ind.upper()}: {val}")

        rsi_vals = tech.get("rsi", [])
        if rsi_vals and len(rsi_vals) > 0:
            v = rsi_vals[0]
            rsi = v.get("RSI") or v.get("value") if isinstance(v, dict) else v
            if rsi:
                lines.append(f"  RSI(14): {rsi}")

        macd_vals = tech.get("macd", [])
        if macd_vals and len(macd_vals) > 0:
            v = macd_vals[0]
            if isinstance(v, dict):
                lines.append(
                    f"  MACD: {v.get('MACD', 'N/A')}, Signal: {v.get('MACD_Signal', 'N/A')}"
                )

    # Volumen
    vol_avg = stock_data.get("averageVolume")
    vol_10 = stock_data.get("averageVolume10days")
    if vol_avg:
        lines.append(f"\nVolumen Promedio: {vol_avg:,}")
    if vol_10:
        lines.append(f"Volumen Promedio 10d: {vol_10:,}")
        if vol_avg and vol_10:
            rel_vol = vol_10 / vol_avg
            lines.append(f"Volumen Relativo: {rel_vol:.2f}x")

    # Recomendaciones de analistas
    recs = stock_data.get("yahoo_recommendations", [])
    if recs and len(recs) > 0:
        latest = recs[0] if isinstance(recs[0], dict) else {}
        lines.append(f"\n### Recomendaciones de Analistas:")
        lines.append(
            f"  Strong Buy: {latest.get('strongBuy', 0)} | Buy: {latest.get('buy', 0)} | Hold: {latest.get('hold', 0)} | Sell: {latest.get('sell', 0)}"
        )

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────
# AGENTES
# ─────────────────────────────────────────────────────────


def _run_news_analyst(llm_client, ticker: str, stock_data: dict) -> str:
    """
    Analista de Noticias — análisis profundo de noticias del ticker + macro global.
    Adaptado de TradingAgents/tradingagents/agents/analysts/news_analyst.py
    """
    log.info(f"[TradingAgents] Ejecutando News Analyst para {ticker}")

    # Recoger datos
    ticker_news = _fetch_ticker_news(ticker, days_back=14)
    macro_news = _fetch_global_macro_news(days_back=7)
    insider_news = _fetch_insider_transactions(ticker)

    # Noticias externas del pipeline (si existen)
    pipeline_news = stock_data.get("external_news", [])
    pipeline_news_str = ""
    if pipeline_news:
        pipeline_news_str = "\n### Noticias del Pipeline:\n"
        for n in pipeline_news[:10]:
            if isinstance(n, dict):
                pipeline_news_str += f"  - [{n.get('published_date', '?')}] {n.get('title', '')} ({n.get('source', '')})\n"

    prompt = f"""Eres un investigador de noticias experto. Analiza las siguientes noticias para la acción {ticker} y el contexto macroeconómico global.

NOTICIAS RECIENTES DEL TICKER:
{ticker_news}

{pipeline_news_str}

NOTICIAS MACRO GLOBALES:
{macro_news}

TRANSACCIONES DE INSIDERS:
{insider_news}

Tu análisis debe incluir:

1. **Catalizadores Positivos**: ¿Qué noticias pueden impulsar el precio? Cita títulos específicos.
2. **Riesgos y Señales de Alerta**: ¿Qué noticias representan riesgos? ¿Hay banderas rojas?
3. **Contexto Macro**: ¿Cómo afecta el entorno macro (tasas, inflación, ciclo económico) a esta acción?
4. **Análisis de Insiders**: ¿Los insiders están comprando o vendiendo? ¿Qué señal envía?
5. **Sentimiento General**: ¿El flujo de noticias es positivo, negativo o neutral para {ticker}?

Incluye una tabla Markdown al final con los puntos clave.

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL. Sé específico y cita datos concretos, no digas solo "tendencias mixtas"."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"News Analyst error: {e}")
        return f"[News Analyst] Error: {e}\n\nDatos sin analizar:\n{ticker_news[:1000]}"


def _run_fundamentals_analyst(llm_client, ticker: str, stock_data: dict) -> str:
    """
    Analista Fundamental — análisis profundo CAN SLIM de estados financieros.
    Adaptado de TradingAgents/tradingagents/agents/analysts/fundamentals_analyst.py
    """
    log.info(f"[TradingAgents] Ejecutando Fundamentals Analyst para {ticker}")

    deep_fundamentals = _fetch_fundamentals_deep(ticker)

    # Datos del pipeline
    from src.canslim.scorer import _format_stock_data

    pipeline_formatted = _format_stock_data(stock_data) if stock_data else ""

    prompt = f"""Eres un analista fundamental experto en la metodología CAN SLIM de William O'Neil.
Analiza exhaustivamente los siguientes datos financieros de {ticker}.

DATOS FINANCIEROS PROFUNDOS (Tiingo):
{deep_fundamentals}

DATOS DEL PIPELINE (Tiingo):
{pipeline_formatted[:3000]}

Tu análisis debe cubrir:

**C - Current Quarterly Earnings (Ganancias Trimestrales Actuales)**:
- EPS actual vs mismo trimestre año anterior
- ¿Hay aceleración en el crecimiento? (es clave para O'Neil)
- ¿Supera el 25% de crecimiento YoY?

**A - Annual Earnings Growth (Crecimiento Anual de Ganancias)**:
- CAGR de EPS en los últimos 3-5 años
- ROE (¿supera el 17% que pide O'Neil?)
- Consistencia sin pérdidas

**Salud Financiera**:
- Deuda/Patrimonio, Current Ratio
- Flujo de Caja Libre (positivo y creciendo?)
- Márgenes operativos y su tendencia

**Valoración**:
- P/E vs crecimiento (PEG ratio)
- Precio vs valor intrínseco estimado

**Fortalezas y Debilidades Fundamentales**:
- Top 3 fortalezas con números concretos
- Top 3 debilidades con números concretos

Incluye una tabla Markdown al final con métricas clave.

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL. Cita números exactos de los datos proporcionados."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Fundamentals Analyst error: {e}")
        return f"[Fundamentals Analyst] Error: {e}\n\n{deep_fundamentals[:1000]}"


def _run_market_analyst(llm_client, ticker: str, stock_data: dict) -> str:
    """
    Analista de Mercado — análisis técnico profundo.
    """
    log.info(f"[TradingAgents] Ejecutando Market Analyst para {ticker}")

    market_summary = _build_market_summary(stock_data)

    # Obtener datos OHLCV recientes
    try:
        hist = yf_cache.get_price_history(ticker.upper(), "3mo")
        if hist is not None and not hist.empty:
            ohlcv_str = hist.tail(30).to_string()
        else:
            ohlcv_str = "No disponible"
    except Exception:
        ohlcv_str = "No disponible"

    prompt = f"""Eres un analista técnico experto. Analiza la situación técnica de {ticker}.

RESUMEN TÉCNICO:
{market_summary}

DATOS OHLCV RECIENTES (últimos 30 días):
{ohlcv_str}

Tu análisis debe incluir:

1. **Tendencia Principal**: ¿Alcista, bajista o lateral? ¿Por qué?
2. **Medias Móviles**: ¿Está el precio sobre SMA50 y SMA200? (Golden Cross / Death Cross?)
3. **RSI y Momentum**: ¿Sobrecomprado, sobrevendido o en zona ideal (50-80 para CAN SLIM)?
4. **Soporte y Resistencia**: Niveles clave de precio
5. **Patrones de Precio**: ¿Breakout, base cup-with-handle, consolidación?
6. **Volumen**: ¿El volumen confirma los movimientos de precio?
7. **Señal Técnica**: BUY / HOLD / SELL con justificación técnica

CAN SLIM requiere: precio sobre SMA50 y SMA200, RSI entre 50-80, precio cerca del máximo de 52 semanas (>90%).

Incluye tabla Markdown al final.

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Market Analyst error: {e}")
        return f"[Market Analyst] Error: {e}\n\n{market_summary}"


def _run_social_analyst(llm_client, ticker: str, social_data: dict) -> str:
    """
    Analista de Sentimiento Social — Reddit, StockTwits, Fear & Greed, Finnhub.
    """
    log.info(f"[TradingAgents] Ejecutando Social Analyst para {ticker}")

    lines = [f"## Datos de Sentimiento Social para {ticker}:\n"]

    # Reddit/WSB
    reddit = social_data.get("reddit", {}) if social_data else {}
    if reddit and not reddit.get("error"):
        lines.append("### Reddit/WSB:")
        lines.append(
            f"  Menciones 24h: {reddit.get('mentions_24h', 0)} | 7d: {reddit.get('mentions_7d', 0)}"
        )
        lines.append(
            f"  Sentiment Score: {reddit.get('sentiment_score', 50)}/100 ({reddit.get('sentiment_label', 'NEUTRAL')})"
        )
        lines.append(
            f"  Buzz Level: {reddit.get('buzz_level', 'BAJO')} | Trending: {'SÍ' if reddit.get('trending') else 'NO'}"
        )
        phrases = reddit.get("key_phrases", [])
        if phrases:
            lines.append(f"  Frases Clave: {', '.join(phrases[:5])}")
        posts = reddit.get("top_posts", [])
        if posts:
            lines.append("  Top Posts:")
            for p in posts[:3]:
                lines.append(
                    f"    - [{p.get('score', 0)} pts] {p.get('title', '')[:80]}"
                )

    # StockTwits
    st = social_data.get("stocktwits", {}) if social_data else {}
    if st and not st.get("error"):
        lines.append("\n### StockTwits:")
        lines.append(
            f"  Mensajes: {st.get('messages_count', 0)} | Bullish: {st.get('bullish', 0)} | Bearish: {st.get('bearish', 0)}"
        )
        lines.append(f"  Sentiment: {st.get('sentiment_pct', 50):.0f}%")

    # Fear & Greed
    fg = social_data.get("fear_greed", {}) if social_data else {}
    if fg and not fg.get("error"):
        lines.append(
            f"\n### Fear & Greed Index: {fg.get('value', 50)}/100 ({fg.get('label', 'NEUTRAL')})"
        )

    # Tiingo news sentiment
    tiingo_sentiment = social_data.get("tiingo_news", {}) if social_data else {}
    if tiingo_sentiment and not tiingo_sentiment.get("error"):
        lines.append(f"\n### Tiingo News Sentiment:")
        lines.append(f"  Sentiment Score: {tiingo_sentiment.get('sentiment_score', 50):.1f}/100")
        lines.append(f"  Label: {tiingo_sentiment.get('label', 'NEUTRAL')}")
        lines.append(f"  Articles Analyzed: {tiingo_sentiment.get('total', 0)}")

    social_summary = "\n".join(lines)

    if not any([reddit, st, fg, tiingo_sentiment]):
        social_summary = (
            f"No hay datos de sentimiento social disponibles para {ticker}."
        )

    prompt = f"""Eres un analista de sentimiento social experto. Analiza el sentimiento de las redes sociales para {ticker}.

DATOS DE SENTIMIENTO SOCIAL:
{social_summary}

Tu análisis debe incluir:

1. **Sentimiento General de la Comunidad**: ¿Alcista, bajista o neutral? ¿Con qué intensidad?
2. **Nivel de Interés/Buzz**: ¿Hay interés creciente o decreciente en la acción?
3. **Narrativas Dominantes**: ¿Qué está discutiendo la comunidad? ¿Qué tesis están promoviendo?
4. **Señales de Alerta**: ¿Hay señales de pump & dump, FOMO excesivo, o pánico injustificado?
5. **Correlación con Fundamentos**: ¿El sentimiento social está alineado o diverge de los fundamentos?
6. **Impacto en el Precio**: ¿Puede el sentimiento social impulsar o presionar el precio a corto plazo?

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL. El sentimiento social NO reemplaza los fundamentales, pero puede explicar movimientos de precio anómalos."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Social Analyst error: {e}")
        return f"[Social Analyst] Error: {e}\n\n{social_summary}"


def _run_bull_researcher(
    llm_client,
    ticker: str,
    reports: dict,
    memory: FinancialMemory,
    bear_argument: str = "",
) -> str:
    """
    Investigador Alcista — construye el caso a favor.
    Adaptado de TradingAgents/tradingagents/agents/researchers/bull_researcher.py
    """
    log.info(f"[TradingAgents] Ejecutando Bull Researcher para {ticker}")

    # Obtener memorias pasadas
    situation = f"{reports.get('market', '')} {reports.get('news', '')} {reports.get('fundamentals', '')}"
    memories = memory.get(situation, n=2) if len(memory) > 0 else []
    memory_str = (
        "\n".join([m["recommendation"] for m in memories])
        if memories
        else "Sin memorias previas."
    )

    prompt = f"""Eres un Analista Alcista (Bull) experto que aboga por INVERTIR en {ticker}.
Tu tarea es construir un caso sólido basado en evidencia que enfatice el potencial de crecimiento, ventajas competitivas e indicadores positivos.

INFORME DE MERCADO (Técnico):
{reports.get("market", "No disponible")}

INFORME DE NOTICIAS:
{reports.get("news", "No disponible")}

INFORME FUNDAMENTAL:
{reports.get("fundamentals", "No disponible")}

INFORME DE SENTIMIENTO SOCIAL:
{reports.get("social", "No disponible")}

ARGUMENTO BAJISTA PREVIO (a contrarrestar):
{bear_argument if bear_argument else "Sin argumento bajista previo aún."}

LECCIONES APRENDIDAS DE ANÁLISIS PASADOS SIMILARES:
{memory_str}

Tu argumento alcista debe enfocarse en:
- **Potencial de Crecimiento**: Oportunidades de mercado, proyecciones de ingresos, escalabilidad
- **Ventajas Competitivas**: Moat, marca, posición dominante, tecnología única
- **Indicadores Positivos**: Salud financiera, tendencias de la industria, noticias positivas
- **Contrapuntos al Bear**: Refuta los argumentos bajistas con datos específicos

Presenta tu argumento de forma CONVERSACIONAL, como si estuvieras debatiendo. Sin formato especial.
Cita NÚMEROS CONCRETOS de los datos proporcionados.

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Bull Researcher error: {e}")
        return f"[Bull Researcher] No se pudo generar argumento alcista: {e}"


def _run_bear_researcher(
    llm_client,
    ticker: str,
    reports: dict,
    memory: FinancialMemory,
    bull_argument: str = "",
) -> str:
    """
    Investigador Bajista — construye el caso en contra.
    Adaptado de TradingAgents/tradingagents/agents/researchers/bear_researcher.py
    """
    log.info(f"[TradingAgents] Ejecutando Bear Researcher para {ticker}")

    situation = f"{reports.get('market', '')} {reports.get('news', '')} {reports.get('fundamentals', '')}"
    memories = memory.get(situation, n=2) if len(memory) > 0 else []
    memory_str = (
        "\n".join([m["recommendation"] for m in memories])
        if memories
        else "Sin memorias previas."
    )

    prompt = f"""Eres un Analista Bajista (Bear) experto que argumenta en CONTRA de invertir en {ticker}.
Tu objetivo es presentar un argumento bien razonado que enfatice riesgos, desafíos e indicadores negativos.

INFORME DE MERCADO (Técnico):
{reports.get("market", "No disponible")}

INFORME DE NOTICIAS:
{reports.get("news", "No disponible")}

INFORME FUNDAMENTAL:
{reports.get("fundamentals", "No disponible")}

INFORME DE SENTIMIENTO SOCIAL:
{reports.get("social", "No disponible")}

ARGUMENTO ALCISTA PREVIO (a contrarrestar):
{bull_argument if bull_argument else "Sin argumento alcista previo aún."}

LECCIONES APRENDIDAS DE ANÁLISIS PASADOS SIMILARES:
{memory_str}

Tu argumento bajista debe enfocarse en:
- **Riesgos y Desafíos**: Saturación de mercado, inestabilidad financiera, amenazas macro
- **Debilidades Competitivas**: Posición débil, innovación en declive, amenazas de competidores
- **Indicadores Negativos**: Señales de alarma en los datos financieros, técnicos o de noticias
- **Contrapuntos al Bull**: Expón las suposiciones optimistas demasiado optimistas

Presenta tu argumento de forma CONVERSACIONAL. Sin formato especial.
Cita NÚMEROS CONCRETOS de los datos proporcionados.

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Bear Researcher error: {e}")
        return f"[Bear Researcher] No se pudo generar argumento bajista: {e}"


def _run_research_manager(
    llm_client, ticker: str, debate_history: str, reports: dict, memory: FinancialMemory
) -> str:
    """
    Research Manager — juez del debate Bull vs Bear.
    Adaptado de TradingAgents/tradingagents/agents/managers/research_manager.py
    """
    log.info(f"[TradingAgents] Ejecutando Research Manager para {ticker}")

    situation = f"{reports.get('market', '')} {reports.get('news', '')} {reports.get('fundamentals', '')}"
    memories = memory.get(situation, n=2) if len(memory) > 0 else []
    memory_str = (
        "\n".join([m["recommendation"] for m in memories])
        if memories
        else "Sin memorias previas."
    )

    prompt = f"""Eres un Gestor de Cartera Senior y árbitro del debate de inversión sobre {ticker}.
Evalúa los argumentos alcistas y bajistas y toma una decisión DEFINITIVA y ACCIONABLE.

DEBATE COMPLETO:
{debate_history}

REFLEXIONES PASADAS DE ANÁLISIS SIMILARES:
{memory_str}

Tu decisión debe:
1. Resumir los puntos más convincentes de cada lado (2-3 bullets c/u)
2. Dar una recomendación CLARA: COMPRAR / VENDER / MANTENER
   - NO uses MANTENER como salida fácil. Solo si está FUERTEMENTE justificado.
3. Justificar tu decisión con los argumentos más sólidos del debate
4. Desarrollar un PLAN DE INVERSIÓN DETALLADO:
   - Precio de entrada sugerido
   - Stop loss (% y precio)
   - Precio objetivo (precio y % de ganancia)
   - Horizonte temporal de la inversión
   - Tamaño de posición sugerido (% de cartera)
   - Catalizadores que confirmarían o invalidarían la tesis
5. Aprender de errores pasados (usa las memorias)

IMPORTANTE:
- Responde EXCLUSIVAMENTE en ESPAÑOL.
- Sé DECISIVO. Evita respuestas vagas o ambiguas.
- Cita datos concretos para justificar tu recomendación."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Research Manager error: {e}")
        return f"[Research Manager] Error al generar decisión: {e}"


def _run_risk_debate(
    llm_client, ticker: str, investment_plan: str, reports: dict
) -> dict:
    """
    Debate de gestión de riesgo: Agresivo, Conservador, Neutral → Risk Manager.
    Adaptado de TradingAgents/tradingagents/agents/risk_mgmt/
    """
    log.info(f"[TradingAgents] Ejecutando Risk Debate para {ticker}")

    context = f"""
INFORME DE MERCADO: {reports.get("market", "N/A")[:500]}
INFORME DE NOTICIAS: {reports.get("news", "N/A")[:500]}
INFORME FUNDAMENTAL: {reports.get("fundamentals", "N/A")[:500]}
PLAN DE INVERSIÓN: {investment_plan[:800]}
"""

    # Analista Agresivo
    try:
        aggressive_prompt = f"""Eres un Analista de Riesgo AGRESIVO. Defiendes activamente oportunidades de alta recompensa.

PLAN DEL TRADER PARA {ticker}:
{investment_plan[:1000]}

CONTEXTO:
{context}

Argumenta FUERTEMENTE a favor del plan, enfatizando:
- El potencial de upside y por qué vale el riesgo
- Por qué la cautela excesiva perdería esta oportunidad
- Datos específicos que respaldan la decisión agresiva
- Por qué las preocupaciones conservadoras son exageradas

Sé DIRECTO y PERSUASIVO. Responde de forma conversacional en ESPAÑOL."""
        aggressive = llm_client.generate(aggressive_prompt)
    except Exception as e:
        aggressive = f"Error Analista Agresivo: {e}"

    # Analista Conservador
    try:
        conservative_prompt = f"""Eres un Analista de Riesgo CONSERVADOR. Tu objetivo es proteger el capital.

PLAN DEL TRADER PARA {ticker}:
{investment_plan[:1000]}

ARGUMENTO AGRESIVO PREVIO:
{aggressive[:500]}

CONTEXTO:
{context}

Argumenta desde la perspectiva de protección de capital:
- Identifica los riesgos específicos que el plan no está valorando correctamente
- Señala escenarios adversos y su probabilidad
- Propone ajustes para reducir el riesgo sin eliminar la oportunidad
- Desafía los supuestos optimistas con datos

Sé DIRECTO y ESPECÍFICO. Responde de forma conversacional en ESPAÑOL."""
        conservative = llm_client.generate(conservative_prompt)
    except Exception as e:
        conservative = f"Error Analista Conservador: {e}"

    # Analista Neutral
    try:
        neutral_prompt = f"""Eres un Analista de Riesgo NEUTRAL. Buscas el equilibrio óptimo riesgo/recompensa.

PLAN DEL TRADER PARA {ticker}:
{investment_plan[:1000]}

ARGUMENTO AGRESIVO: {aggressive[:400]}
ARGUMENTO CONSERVADOR: {conservative[:400]}

CONTEXTO:
{context}

Proporciona una perspectiva equilibrada:
- Señala dónde el agresivo es demasiado optimista y el conservador demasiado cauteloso
- Propón un enfoque moderado que capture la oportunidad mitigando el riesgo
- Sugiere condiciones específicas para entry/exit

Responde de forma conversacional en ESPAÑOL."""
        neutral = llm_client.generate(neutral_prompt)
    except Exception as e:
        neutral = f"Error Analista Neutral: {e}"

    return {
        "aggressive": aggressive,
        "conservative": conservative,
        "neutral": neutral,
    }


def _run_risk_manager(
    llm_client,
    ticker: str,
    investment_plan: str,
    risk_debate: dict,
    memory: FinancialMemory,
) -> str:
    """
    Risk Manager — juez final del debate de riesgo.
    Adaptado de TradingAgents/tradingagents/agents/managers/risk_manager.py
    """
    log.info(f"[TradingAgents] Ejecutando Risk Manager para {ticker}")

    memories = memory.get(investment_plan, n=2) if len(memory) > 0 else []
    memory_str = (
        "\n".join([m["recommendation"] for m in memories])
        if memories
        else "Sin memorias previas."
    )

    debate_full = f"""
ANALISTA AGRESIVO: {risk_debate.get("aggressive", "N/A")}

ANALISTA CONSERVADOR: {risk_debate.get("conservative", "N/A")}

ANALISTA NEUTRAL: {risk_debate.get("neutral", "N/A")}
"""

    prompt = f"""Eres el Juez de Gestión de Riesgos para {ticker}. Tu rol es tomar la DECISIÓN FINAL de trading.

PLAN DE INVERSIÓN ORIGINAL:
{investment_plan}

DEBATE DE RIESGO:
{debate_full}

LECCIONES APRENDIDAS DE SITUACIONES SIMILARES:
{memory_str}

Tu decisión final debe:

1. **DECISIÓN**: COMPRAR / VENDER / MANTENER (clara y definitiva)
   - COMPRAR: solo si los argumentos a favor superan claramente los riesgos
   - VENDER: solo si los riesgos son sustanciales y outweigh el potencial
   - MANTENER: solo si hay incertidumbre genuina con base sólida en datos

2. **PLAN DE TRADING REFINADO**:
   - Precio de entrada: $X (justificado)
   - Stop Loss: $X (-Y%)
   - Precio Objetivo: $X (+Y%)
   - Horizonte: X semanas/meses
   - Posición máxima: X% del portafolio
   - Condiciones de invalidación de la tesis

3. **GESTIÓN DEL RIESGO**:
   - Riesgos principales que podrían afectar la posición
   - Cómo monitorear la inversión
   - Señales de salida anticipada

4. **JUSTIFICACIÓN FINAL**:
   - Por qué esta decisión es la correcta considerando todos los argumentos
   - Qué aprendiste de análisis similares pasados

IMPORTANTE:
- Responde EXCLUSIVAMENTE en ESPAÑOL.
- Sé DECISIVO y ACCIONABLE. Esta es la decisión final."""

    try:
        return llm_client.generate(prompt)
    except Exception as e:
        log.error(f"Risk Manager error: {e}")
        return f"[Risk Manager] Error al generar decisión final: {e}"


# ─────────────────────────────────────────────────────────
# MOTOR PRINCIPAL
# ─────────────────────────────────────────────────────────

# Memorias globales persistentes durante la sesión
_bull_memory = FinancialMemory("bull_researcher")
_bear_memory = FinancialMemory("bear_researcher")
_research_memory = FinancialMemory("research_manager")
_risk_memory = FinancialMemory("risk_manager")


def run_trading_agents_analysis(
    ticker: str,
    llm_client,
    stock_data: dict,
    social_data: Optional[dict] = None,
    debate_rounds: int = 2,
    progress_cb=None,
) -> dict:
    """
    Motor principal de análisis multi-agente.

    Args:
        ticker: Símbolo de la acción (ej. "NVDA")
        llm_client: Cliente LLM (cualquier cliente con método .generate())
        stock_data: Datos del pipeline de can_slim_app (data_pipeline.fetch_single_ticker)
        social_data: Datos de social_sentiment (opcional)
        debate_rounds: Número de rondas de debate Bull vs Bear (1-3)
        progress_cb: Callback(message, pct) para tracking de progreso

    Returns:
        dict con:
            - news_report: str
            - fundamentals_report: str
            - market_report: str
            - social_report: str
            - bull_arguments: list[str]
            - bear_arguments: list[str]
            - investment_plan: str (Research Manager decision)
            - risk_debate: dict (aggressive/conservative/neutral)
            - final_decision: str (Risk Manager decision)
            - signal: "BUY" | "SELL" | "HOLD"
            - errors: dict
    """

    def _cb(msg, pct):
        if progress_cb:
            try:
                progress_cb(msg, pct)
            except Exception:
                pass

    results = {}
    errors = {}

    # ── Paso 1: Análisis de Noticias ──────────────────────────────────
    _cb("🔍 Analizando noticias y contexto macro...", 0.05)
    try:
        results["news_report"] = _run_news_analyst(llm_client, ticker, stock_data)
    except Exception as e:
        log.error(f"News analyst failed: {e}")
        errors["news"] = str(e)
        results["news_report"] = f"Error en análisis de noticias: {e}"

    # ── Paso 2: Análisis Fundamental ─────────────────────────────────
    _cb("📊 Analizando fundamentales (EPS, ROE, estados financieros)...", 0.15)
    try:
        results["fundamentals_report"] = _run_fundamentals_analyst(
            llm_client, ticker, stock_data
        )
    except Exception as e:
        log.error(f"Fundamentals analyst failed: {e}")
        errors["fundamentals"] = str(e)
        results["fundamentals_report"] = f"Error en análisis fundamental: {e}"

    # ── Paso 3: Análisis Técnico ──────────────────────────────────────
    _cb("📈 Analizando indicadores técnicos...", 0.25)
    try:
        results["market_report"] = _run_market_analyst(llm_client, ticker, stock_data)
    except Exception as e:
        log.error(f"Market analyst failed: {e}")
        errors["market"] = str(e)
        results["market_report"] = f"Error en análisis técnico: {e}"

    # ── Paso 4: Análisis de Sentimiento Social ───────────────────────
    _cb("💬 Analizando sentimiento social (Reddit, StockTwits)...", 0.32)
    try:
        results["social_report"] = _run_social_analyst(
            llm_client, ticker, social_data or {}
        )
    except Exception as e:
        log.error(f"Social analyst failed: {e}")
        errors["social"] = str(e)
        results["social_report"] = f"Error en análisis social: {e}"

    # ── Pasos 5-6: Debate Bull vs Bear ───────────────────────────────
    _cb("⚔️ Iniciando debate Bull vs Bear...", 0.40)

    reports = {
        "market": results.get("market_report", ""),
        "news": results.get("news_report", ""),
        "fundamentals": results.get("fundamentals_report", ""),
        "social": results.get("social_report", ""),
    }

    bull_args = []
    bear_args = []
    debate_history = ""
    last_bull = ""
    last_bear = ""

    rounds = max(1, min(3, debate_rounds))
    for round_num in range(rounds):
        pct = 0.40 + (round_num / rounds) * 0.20
        _cb(f"⚔️ Ronda {round_num + 1}/{rounds} del debate Bull vs Bear...", pct)

        # Bull habla primero
        try:
            bull_arg = _run_bull_researcher(
                llm_client, ticker, reports, _bull_memory, bear_argument=last_bear
            )
            bull_args.append(bull_arg)
            debate_history += (
                f"\n\n=== ANALISTA ALCISTA (Ronda {round_num + 1}) ===\n{bull_arg}"
            )
            last_bull = bull_arg
        except Exception as e:
            log.error(f"Bull round {round_num + 1} failed: {e}")
            errors[f"bull_{round_num}"] = str(e)

        # Bear responde
        try:
            bear_arg = _run_bear_researcher(
                llm_client, ticker, reports, _bear_memory, bull_argument=last_bull
            )
            bear_args.append(bear_arg)
            debate_history += (
                f"\n\n=== ANALISTA BAJISTA (Ronda {round_num + 1}) ===\n{bear_arg}"
            )
            last_bear = bear_arg
        except Exception as e:
            log.error(f"Bear round {round_num + 1} failed: {e}")
            errors[f"bear_{round_num}"] = str(e)

    results["bull_arguments"] = bull_args
    results["bear_arguments"] = bear_args
    results["debate_history"] = debate_history

    # ── Paso 7: Research Manager (juez del debate) ───────────────────
    _cb("🏛️ Research Manager evaluando el debate...", 0.63)
    try:
        investment_plan = _run_research_manager(
            llm_client, ticker, debate_history, reports, _research_memory
        )
        results["investment_plan"] = investment_plan
    except Exception as e:
        log.error(f"Research Manager failed: {e}")
        errors["research_manager"] = str(e)
        results["investment_plan"] = f"Error en Research Manager: {e}"
        investment_plan = results["investment_plan"]

    # ── Paso 8: Debate de Riesgo ──────────────────────────────────────
    _cb("⚖️ Ejecutando debate de gestión de riesgo...", 0.72)
    try:
        risk_debate = _run_risk_debate(llm_client, ticker, investment_plan, reports)
        results["risk_debate"] = risk_debate
    except Exception as e:
        log.error(f"Risk debate failed: {e}")
        errors["risk_debate"] = str(e)
        results["risk_debate"] = {"error": str(e)}
        risk_debate = results["risk_debate"]

    # ── Paso 9: Risk Manager (decisión final) ────────────────────────
    _cb("🎯 Risk Manager tomando decisión final...", 0.85)
    try:
        final_decision = _run_risk_manager(
            llm_client, ticker, investment_plan, risk_debate, _risk_memory
        )
        results["final_decision"] = final_decision
    except Exception as e:
        log.error(f"Risk Manager failed: {e}")
        errors["risk_manager"] = str(e)
        results["final_decision"] = f"Error en Risk Manager: {e}"
        final_decision = results["final_decision"]

    # ── Paso 10: Extraer señal de trading ────────────────────────────
    signal = _extract_signal(final_decision)
    results["signal"] = signal

    results["ticker"] = ticker
    results["errors"] = errors
    results["timestamp"] = datetime.now().isoformat()

    _cb(f"✅ Análisis multi-agente completado. Señal: {signal}", 1.0)
    log.info(f"[TradingAgents] Análisis completado para {ticker}. Señal: {signal}")

    return results


def _extract_signal(text: str) -> str:
    """
    Extrae BUY/SELL/HOLD de la decisión final del Risk Manager.
    Busca patrones en español e inglés.
    """
    if not text:
        return "HOLD"

    text_upper = text.upper()

    # Patrones en español (primero, más específicos)
    if any(
        p in text_upper for p in ["COMPRA FUERTE", "STRONG BUY", "COMPRAR FUERTEMENTE"]
    ):
        return "BUY"
    if any(
        p in text_upper for p in ["VENTA FUERTE", "STRONG SELL", "VENDER FUERTEMENTE"]
    ):
        return "SELL"
    if any(
        p in text_upper
        for p in [
            "DECISIÓN: COMPRAR",
            "DECISIÓN: COMPRA",
            "DECISIÓN FINAL: COMPRAR",
            "RECOMENDACIÓN: COMPRAR",
            "RECOMENDACIÓN: COMPRA",
        ]
    ):
        return "BUY"
    if any(
        p in text_upper
        for p in [
            "DECISIÓN: VENDER",
            "DECISIÓN: VENTA",
            "DECISIÓN FINAL: VENDER",
            "RECOMENDACIÓN: VENDER",
            "RECOMENDACIÓN: VENTA",
        ]
    ):
        return "SELL"
    if any(
        p in text_upper
        for p in [
            "DECISIÓN: MANTENER",
            "DECISIÓN FINAL: MANTENER",
            "RECOMENDACIÓN: MANTENER",
        ]
    ):
        return "HOLD"

    # Buscar patrones con BUY / SELL / HOLD en inglés
    buy_signals = [
        "**BUY**",
        "FINAL DECISION: BUY",
        "RECOMMENDATION: BUY",
        ": BUY",
        "→ BUY",
    ]
    sell_signals = [
        "**SELL**",
        "FINAL DECISION: SELL",
        "RECOMMENDATION: SELL",
        ": SELL",
        "→ SELL",
    ]
    hold_signals = [
        "**HOLD**",
        "FINAL DECISION: HOLD",
        "RECOMMENDATION: HOLD",
        ": HOLD",
        "→ HOLD",
    ]

    for p in buy_signals:
        if p in text_upper:
            return "BUY"
    for p in sell_signals:
        if p in text_upper:
            return "SELL"
    for p in hold_signals:
        if p in text_upper:
            return "HOLD"

    # Contar menciones
    buy_count = (
        text_upper.count("COMPRAR")
        + text_upper.count("COMPRA")
        + text_upper.count("BUY")
    )
    sell_count = (
        text_upper.count("VENDER")
        + text_upper.count("VENTA")
        + text_upper.count("SELL")
    )
    hold_count = text_upper.count("MANTENER") + text_upper.count("HOLD")

    if buy_count > sell_count and buy_count > hold_count:
        return "BUY"
    elif sell_count > buy_count and sell_count > hold_count:
        return "SELL"
    else:
        return "HOLD"


def add_analysis_to_memory(
    ticker: str, signal: str, returns_pct: float, reports: dict, final_decision: str
):
    """
    Agrega el análisis a la memoria BM25 para aprendizaje futuro.
    Llamar DESPUÉS de conocer el resultado real de la inversión.

    Args:
        ticker: Símbolo
        signal: "BUY" | "SELL" | "HOLD"
        returns_pct: Retorno real obtenido (ej. 15.0 = +15%)
        reports: dict con market/news/fundamentals/social
        final_decision: Texto de la decisión final del Risk Manager
    """
    situation = f"{reports.get('market', '')} {reports.get('news', '')} {reports.get('fundamentals', '')}"

    outcome = "positivo" if returns_pct > 0 else "negativo"
    lesson = (
        f"Análisis de {ticker} con señal {signal}: retorno real de {returns_pct:+.1f}%. "
        f"Resultado {outcome}. "
        f"Decisión: {final_decision[:200]}"
    )

    _bull_memory.add(situation, lesson)
    _bear_memory.add(situation, lesson)
    _research_memory.add(situation, lesson)
    _risk_memory.add(situation, lesson)

    log.info(f"[TradingAgents] Memoria actualizada para {ticker}: {returns_pct:+.1f}%")


def get_memory_stats() -> dict:
    """Retorna estadísticas de las memorias BM25."""
    return {
        "bull_memory": len(_bull_memory),
        "bear_memory": len(_bear_memory),
        "research_memory": len(_research_memory),
        "risk_memory": len(_risk_memory),
    }
