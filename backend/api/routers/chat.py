from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool
import asyncio
import logging
import re
import os
import json
from datetime import datetime, timedelta
from typing import List, Optional
from backend.api.schemas import ChatRequest, ChatResponse, ChatMessage
from backend.api.services.ai_clients import get_best_available_client
from src.data_pipeline import DataPipeline

logger = logging.getLogger(__name__)

router = APIRouter()

# Instanciar servicios
pipeline = DataPipeline()

ai_client = get_best_available_client()

MANGO_AI_SYSTEM_PROMPT = """Eres Mango AI, analista financiero institucional de la plataforma Mango.

REGLAS:
1. NO saludes. Empieza directo con datos.
2. Usa cifras exactas del contexto. Si no hay dato, pon "N/D".
3. Usa markdown: ## para secciones, **negrita** para métricas clave, bullets con -.
4. Genera 1-2 gráficos por análisis usando este formato EXACTO:

```chart:bar
{"title":"Título","data":[{"label":"A","value":10},{"label":"B","value":20}],"color":"#FF8C00"}
```

Tipos: bar (comparaciones), area (tendencias), radar (scores multidimensionales).

5. Para tablas usa markdown:

| Métrica | Valor |
|---------|-------|
| P/E | 15.4x |

ESTRUCTURA DE ANÁLISIS:
## 📊 [TICKER] | ANÁLISIS
(tabla snapshot con métricas clave)
(gráfico de tendencia o comparación)
## 🎯 FUNDAMENTAL
- bullets con datos y su implicación
## 📈 TÉCNICO
- tendencia, RSI, soportes, resistencias
## 🏆 VEREDICTO
**Rating:** BUY/SELL/HOLD | **Target:** $XXX | **Riesgo:** Alto/Medio/Bajo
"""

def get_system_prompt(lang: str = "es") -> str:
    if lang == "en":
        return """You are Mango AI, institutional financial analyst for the Mango platform.

RULES:
1. NO greetings. Start directly with data.
2. Use exact figures from context. If missing, say "N/A".
3. Use markdown: ## for sections, **bold** for key metrics, bullets with -.
4. Generate 1-2 charts per analysis using this EXACT format:

```chart:bar
{"title":"Title","data":[{"label":"A","value":10},{"label":"B","value":20}],"color":"#FF8C00"}
```

Types: bar (comparisons), area (trends), radar (multidimensional scores).

5. For tables use markdown:

| Metric | Value |
|--------|-------|
| P/E | 15.4x |

ANALYSIS STRUCTURE:
## 📊 [TICKER] | ANALYSIS
(snapshot table with key metrics)
(trend or comparison chart)
## 🎯 FUNDAMENTAL
- bullets with data and implications
## 📈 TECHNICAL
- trend, RSI, support, resistance
## 🏆 VERDICT
**Rating:** BUY/SELL/HOLD | **Target:** $XXX | **Risk:** High/Medium/Low
"""
    return MANGO_AI_SYSTEM_PROMPT

def extract_tickers(text: str) -> List[str]:
    """Extrae todos los tickers mencionados: stocks (1-5 letras) y crypto (btcusd, ethusd, etc)."""
    text_clean = re.sub(r'[^\w\s]', ' ', text)
    found = []
    
    # Crypto pattern: btcusd, ethusd, solusd
    crypto_matches = re.findall(r'\b(btc|eth|sol|ada|dot|link|xrp|ltc|doge|avax|matic|uni|aave|snx)(usd)?\b', text_clean, re.IGNORECASE)
    for m in crypto_matches:
        ticker = (m[0] + "usd").lower()
        if ticker not in found:
            found.append(ticker)
    
    # Stock pattern
    stock_matches = re.findall(r'\b([A-Z]{1,5})\b', text_clean)
    for s in stock_matches:
        if s not in ["EL", "LA", "LOS", "LAS", "POR", "CON", "PARA", "ESTA", "USD", "AI", "MANGO", "NEXUS", "QUANTUM", "NEURAL", "CORE", "I", "ME", "THE", "AND", "FOR", "NOT", "ARE", "HAS", "HAD", "TOP", "ALL", "NEW", "HOW", "WHY", "DAY", "LOW", "HIGH", "MAX", "MIN", "AVG"] and s not in found:
            found.append(s.upper())
    
    # Explicit mentions
    explicit = re.findall(r'(?:ticker|accion|empresa|balance|precio|de|sobre|en|analiza|compara)\s+([a-zA-Z]{1,5})', text, re.IGNORECASE)
    for e in explicit:
        eu = e.upper()
        if eu not in found and eu not in ["EL", "LA", "LOS", "LAS", "POR", "CON", "PARA", "ESTA"]:
            found.append(eu)
    
    return found[:5]  # Max 5 tickers

def format_ticker_bundle(ticker: str, data: dict) -> str:
    """Genera bundle enriquecido con daily metrics para un ticker."""
    if not data or data.get("error"):
        return f"SISTEMA: Error al obtener datos para {ticker}."

    output = f"\n=== BUNDLE: {ticker} ===\n"
    output += f"PERFIL: {data.get('name')} | {data.get('sector')} | {data.get('industry', '')}\n"
    output += f"PRECIO: ${data.get('price')} | Mkt Cap: ${data.get('marketCap', 0):,.0f}\n"
    
    # Daily metrics enriquecidos
    daily = data.get("financial_ratios", [{}])[0] if data.get("financial_ratios") else {}
    if daily:
        output += f"METRICAS: PE={daily.get('priceEarningsRatio','N/D')} | PB={daily.get('priceToBookRatio','N/D')} | "
        output += f"ROE={daily.get('returnOnEquity','N/D')} | ROA={daily.get('returnOnAssets','N/D')} | "
        output += f"MargenNeto={daily.get('netProfitMargin','N/D')} | MargenBruto={daily.get('grossProfitMargin','N/D')} | "
        output += f"Deuda/Equity={daily.get('debtEquityRatio','N/D')} | CurrentRatio={daily.get('currentRatio','N/D')}\n"
    
    # Growth metrics
    dm = data.get("daily_metrics", [])
    if dm and len(dm) > 0:
        latest_dm = dm[0]
        output += f"CRECIMIENTO: RevenueGrowth={latest_dm.get('revenueGrowth','N/D')} | EarningsGrowth={latest_dm.get('earningsGrowth','N/D')}\n"
    
    # Comparativa (top 3 peers)
    peers = data.get("peers", [])[:3]
    if peers:
        output += "\n--- PEERS ---\n"
        for p in peers:
            output += f"- {p.get('symbol','?')}: ${p.get('price','N/D')} | MargenNeto={p.get('netMargin',0)*100:.1f}%\n"

    # Trimestrales (últimos 4)
    q_inc = data.get("income_statement_quarterly", [])[:4]
    if q_inc:
        output += "\n--- TRIMESTRALES ---\n"
        for q in q_inc:
            output += f"- {q.get('date','?')}: Rev=${q.get('revenue', 0):,.0f} | EPS=${q.get('eps', 0):.2f} | NetInc=${q.get('netIncome',0):,.0f}\n"

    # Salud
    bs = data.get("balance_sheet", {})
    if bs:
        output += f"\n--- SALUD ---\n"
        output += f"Caja: ${bs.get('cash', 0):,.0f} | Deuda: ${bs.get('totalDebt', 0):,.0f} | Activos: ${bs.get('totalAssets',0):,.0f}\n"
    
    # Cash Flow
    cf = data.get("cash_flow_summary", {})
    if cf:
        output += f"FCF: ${cf.get('freeCashFlow',0):,.0f} | OpCF: ${cf.get('operatingCashFlow',0):,.0f}\n"

    # Técnicos
    prices = data.get("price_history", [])
    if prices:
        sampled = prices[-10:]
        output += "\n--- PRECIO (ÚLTIMAS 10 SESIONES) ---\n"
        for p in sampled:
            output += f"{p.get('date','')}: ${p.get('close',0)} V={p.get('volume',0)} | "

    ind = data.get("technical_indicators", {})
    if ind:
        output += f"\n\nINDICADORES: RSI={ind.get('rsi','N/D')} | SMA50={ind.get('sma_50','N/D')} | SMA200={ind.get('sma_200','N/D')}\n"

    # Noticias (3 para contexto)
    news = data.get("external_news", [])
    if news:
        output += "\n--- NEWS ---\n"
        for n in news[:3]:
            sentiment = n.get('sentiment', {})
            score = sentiment.get('sentimentScore', 'N/D') if isinstance(sentiment, dict) else 'N/D'
            output += f"- {n.get('title','')} (Sent: {score})\n"
    
    return output

def format_crypto_bundle(ticker: str, signals: dict) -> str:
    """Formatea señales crypto para el LLM."""
    if not signals:
        return f"SISTEMA: Sin datos crypto para {ticker}."
    
    ind = signals.get("indicators", {})
    sentiment = signals.get("sentiment", {})
    forecast = signals.get("forecast", [])
    
    output = f"\n=== CRYPTO SIGNALS: {ticker.upper()} ===\n"
    output += f"SMA20: {ind.get('sma_20','N/D')} | SMA50: {ind.get('sma_50','N/D')} | RSI: {ind.get('rsi','N/D')} | Tendencia: {ind.get('trend','N/D')}\n"
    output += f"SENTIMENT: {sentiment.get('label','N/D')} (Score: {sentiment.get('score','N/D')}) | Noticias: {sentiment.get('news_count',0)}\n"
    if forecast:
        output += "FORECAST 7D:\n"
        for f in forecast[:7]:
            output += f"  Día {f.get('day')}: ${f.get('price','N/D')}\n"
    output += f"RECOMENDACION: {signals.get('recommendation','N/D')}\n"
    return output

def format_etf_holdings(ticker: str, holdings: list) -> str:
    """Formatea holdings de ETF para el LLM."""
    if not holdings:
        return f"SISTEMA: Sin holdings para {ticker}."
    
    output = f"\n=== ETF HOLDINGS: {ticker} (Top 5) ===\n"
    for h in holdings[:5]:
        output += f"- {h.get('ticker','?')}: {h.get('name','?')} | Peso: {h.get('weight',0):.2f}%\n"
    
    total_weight = sum(h.get('weight',0) for h in holdings[:5])
    output += f"\nConcentracion Top 5: {total_weight:.1f}%\n"
    return output

def format_movers(movers: list) -> str:
    """Formatea top movers para el LLM."""
    if not movers:
        return "SISTEMA: Sin datos de movers."
    
    output = "\n=== TOP MOVERS (Top 5) ===\n"
    for m in movers[:5]:
        ticker = m.get('ticker', '?')
        last = m.get('last', 0) or 0
        prev = m.get('prevClose', 0) or 0
        change_pct = ((last - prev) / prev * 100) if prev else 0
        output += f"- {ticker}: ${last:.2f} | {change_pct:+.2f}%\n"
    return output

def format_portfolio_context(holdings: list) -> str:
    """Formatea portfolio del usuario para el LLM."""
    if not holdings:
        return ""
    
    output = "\n=== PORTFOLIO DEL USUARIO ===\n"
    total_value = sum(h.get('shares',0) * h.get('currentPrice',0) for h in holdings)
    output += f"Valor Total: ${total_value:,.2f} | Posiciones: {len(holdings)}\n"
    for h in holdings:
        ticker = h.get('ticker','?')
        shares = h.get('shares',0)
        price = h.get('currentPrice',0)
        purchase = h.get('purchasePrice',0)
        value = shares * price
        weight = (value / total_value * 100) if total_value else 0
        pnl = ((price - purchase) / purchase * 100) if purchase else 0
        output += f"- {ticker}: {shares} acc @ ${price} | Valor: ${value:,.2f} ({weight:.1f}%) | PnL: {pnl:+.1f}%\n"
    return output

@router.post("/message", response_model=ChatResponse)
async def chat_message(request: ChatRequest):
    if not ai_client:
        raise HTTPException(status_code=500, detail="Ningún cliente IA configurado.")

    last_user_message = next((m.content for m in reversed(request.messages) if m.role == "user"), "")
    msg_lower = last_user_message.lower()
    
    tickers = extract_tickers(last_user_message)
    ticker_data_str = ""
    ticker_context = tickers[0] if tickers else None
    
    # ── ESTRATEGIA DE ENRIQUECIMIENTO CONTEXTUAL ──
    
    context_tasks = []

    # 1. CRYPTO ORACLE
    if any(k in msg_lower for k in ["crypto", "btc", "eth", "sol", "bitcoin", "ethereum"]):
        for t in tickers:
            if t.lower().endswith("usd"):
                async def _fetch_crypto(ticker):
                    try:
                        prices = await run_in_threadpool(pipeline.tiingo.get_crypto_prices, ticker)
                        if prices and len(prices) > 20:
                            closes = [p["close"] for p in prices]
                            sma20 = sum(closes[-20:]) / 20
                            sma50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else closes[-1]
                            current = closes[-1]
                            
                            news = await run_in_threadpool(pipeline.tiingo.get_news, tickers=[ticker], limit=5)
                            scores = [n.get("sentiment", {}).get("sentimentScore", 0) for n in news if isinstance(n.get("sentiment"), dict)]
                            avg_sent = sum(scores) / len(scores) if scores else 0
                            sentiment_label = "Bullish" if avg_sent > 0.2 else "Bearish" if avg_sent < -0.2 else "Neutral"
                            
                            signals_dict = {
                                "ticker": ticker,
                                "indicators": {"sma_20": round(sma20, 2), "sma_50": round(sma50, 2), "rsi": 50, "trend": "Up" if current > sma20 else "Down"},
                                "sentiment": {"score": round(avg_sent, 2), "label": sentiment_label, "news_count": len(news)},
                                "forecast": [],
                                "recommendation": "BUY" if current > sma20 else "SELL"
                            }
                            return format_crypto_bundle(ticker, signals_dict)
                    except Exception as e:
                        logger.error("Error crypto signals for %s: %s", ticker, e)
                    return ""
                context_tasks.append(_fetch_crypto(t))
    
    # 2. ETF X-RAY
    elif any(k in msg_lower for k in ["etf", "holdings", "fondo", "composicion"]):
        for t in tickers:
            if not t.lower().endswith("usd"):
                async def _fetch_etf(ticker):
                    try:
                        holdings = await run_in_threadpool(pipeline.tiingo.get_fund_holdings, ticker)
                        if holdings:
                            return format_etf_holdings(ticker, holdings)
                        else:
                            data = await run_in_threadpool(pipeline.fetch_single_ticker, ticker)
                            if data and data.get("name") and data.get("name") != ticker:
                                return format_ticker_bundle(ticker, data)
                    except Exception as e:
                        logger.error("Error ETF holdings for %s: %s", ticker, e)
                    return ""
                context_tasks.append(_fetch_etf(t))
    
    # 3. ALPHA SCAN / MOVERS
    elif any(k in msg_lower for k in ["movers", "gainers", "alpha scan", "volumen", "mercado", "momentum"]):
        async def _fetch_movers():
            try:
                movers = await run_in_threadpool(pipeline.tiingo.get_top_iex_movers)
                if movers:
                    return format_movers(movers)
            except Exception as e:
                logger.error("Error fetching movers: %s", e)
            return ""
        context_tasks.append(_fetch_movers())
    
    # 4. PORTFOLIO DOCTOR
    elif any(k in msg_lower for k in ["portfolio", "mi cartera", "holdings personales", "doctor"]):
        if request.portfolio:
            ticker_data_str += format_portfolio_context(request.portfolio)
        else:
            ticker_data_str += "\n=== PORTFOLIO ===\nEl usuario no proporcionó datos de portfolio. Da recomendaciones generales de diversificación.\n"
    
    # 5. TICKER GENÉRICO (fallback si no hubo match de intención específica)
    elif tickers:
        for t in tickers:
            if not t.lower().endswith("usd"):
                async def _fetch_ticker(ticker):
                    try:
                        data = await run_in_threadpool(pipeline.fetch_single_ticker, ticker)
                        if data and data.get("name") and data.get("name") != ticker:
                            return format_ticker_bundle(ticker, data)
                    except Exception as e:
                        logger.error("Error fetching ticker data for chat: %s", e)
                    return ""
                context_tasks.append(_fetch_ticker(t))
    
    # 6. NEWS / MACRO (sin ticker específico)
    elif any(word in msg_lower for word in ["noticias", "news", "global", "macro", "sentimiento"]):
        async def _fetch_news():
            try:
                macro_news = await run_in_threadpool(pipeline.tiingo.get_news, limit=10)
                if macro_news:
                    out = "\n=== [GLOBAL MACRO INTELLIGENCE BUNDLE] ===\n"
                    for n in macro_news[:10]:
                        out += f"- {n.get('title')} ({n.get('source')})\n"
                    return out
            except Exception as e:
                logger.error("Error fetching global news: %s", e)
            return ""
        context_tasks.append(_fetch_news())

    # Execute all context gathering concurrently
    if context_tasks:
        results = await asyncio.gather(*context_tasks)
        ticker_data_str += "".join([r for r in results if r])

    # 3. Construir prompt enriquecido
    lang = request.language or "es"
    if ticker_data_str:
        if lang == "en":
            instr = "REAL-TIME DATA:"
            instr2 = "Use ALL data above. Generate charts with real values. Use markdown tables."
        else:
            instr = "DATOS EN TIEMPO REAL:"
            instr2 = "Usa TODOS los datos anteriores. Genera gráficos con valores reales. Usa tablas markdown."
        
        prompt = f"{instr}\n{ticker_data_str}\n\n{instr2}\nQuery: {last_user_message}"
    else:
        prompt = last_user_message

    # 4. Generar respuesta con streaming
    async def response_generator():
        if ticker_context:
            yield f"data: [TICKER_CONTEXT:{ticker_context}]\n\n"
        
        try:
            sys_prompt = get_system_prompt(lang)
            async for chunk in ai_client.generate_stream(prompt, system=sys_prompt):
                if chunk:
                    rendered = json.dumps({"content": chunk})
                    yield f"data: {rendered}\n\n"
        except Exception as e:
            err = json.dumps({"content": f"\n❌ Streaming Error: {str(e)}"})
            yield f"data: {err}\n\n"

    return StreamingResponse(response_generator(), media_type="text/event-stream")
