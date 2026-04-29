"""
Informe Maestro - Orquestador paralelo de todos los analisis.
Ejecuta CAN SLIM + DCF + Risk + Health + Earnings + Predicciones en paralelo,
luego invoca al LLM para generar un veredicto integral con FODA.
"""

import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

import plotly.graph_objects as go
import numpy as np
import pandas as pd

from src.analysis.dcf_valuation import compute_dcf
from src.analysis.risk_lab import compute_risk_metrics
from src.analysis.health_check import compute_health_scores
from src.analysis.earnings_intel import compute_earnings_intel
from src.analysis.buffett_screener import compute_buffett_single
from src.analysis.forensic_intel import (
    compute_forensic_single,
    build_forensic_chart,
    _make_forensic_chart_png,
)
from src.analysis.social_sentiment import analyze_social_sentiment
from src.analysis.institutional_flow import analyze_institutional_flow
from src.analysis.alpha_momentum import compute_alpha_momentum
from src.analysis.institutional_pulse import analyze_institutional_pulse
from src.analysis.valuation_matrix import compute_valuation_matrix
from src.prediction.predictor import PricePredictor
from src.analysis.indicators import compute_indicators_locally
from src.ui.technical_charts import _build_ta_figure

from src.utils.json_parser import parse_json

log = logging.getLogger(__name__)

# ── System prompt para el veredicto maestro ──────────────────────────

MASTER_VERDICT_SYSTEM = """IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL. Solo JSON, sin texto adicional.

Eres un Analista Senior de inversiones. Unifica los datos para dar una conclusion coherente.

REGLAS CLAVE:
- EPS negativo + revenue >25% YoY = empresa en expansion, no fracaso. No recomendes Venta automaticamente.
- DCF Sobrevalorada + tendencia alcista = Story Stock, el mercado paga por crecimiento futuro.
- CAN SLIM bajo por falta de ganancias en empresa de HPC/IA/cloud = mencionalo como contexto, no como veto.
- VENTA FUERTE solo si ventas CAEN + precio bajo SMA200 + sin catalizadores.

RESPONDE EN ESTE JSON EXACTO:
{
  "recommendation": "COMPRA FUERTE|COMPRA|MANTENER|ESPECULATIVO AGRESIVO|VENDER|VENTA FUERTE",
  "confidence": 75,
  "price_target_12m": 0.00,
  "executive_summary": "3-5 lineas concisas sobre la tesis principal.",
  "swot": {
    "fortalezas": ["F1 con dato", "F2", "F3"],
    "oportunidades": ["O1 con horizonte", "O2", "O3"],
    "debilidades": ["D1 con numero", "D2", "D3"],
    "amenazas": ["A1 con probabilidad", "A2", "A3"]
  },
  "key_risks": ["Riesgo 1", "Riesgo 2", "Riesgo 3"],
  "key_catalysts": ["Catalizador 1", "Catalizador 2", "Catalizador 3"],
  "sector_context": "Contexto del sector en 2 oraciones.",
  "competitive_position": "Posicion competitiva en 2 oraciones.",
  "investment_thesis": "Tesis de 2 parrafos incluyendo dualidad riesgo-oportunidad.",
  "bull_case": "Escenario alcista con precio estimado.",
  "bear_case": "Escenario bajista con precio estimado.",
  "company_description_es": "Descripcion breve del negocio en español."
}"""

CANSLIM_EXTREME_SYSTEM = """IMPORTANTE: Debes responder EXCLUSIVAMENTE en ESPAÑOL. Todos los análisis, explicaciones y textos deben estar en español.

Eres un analista de elite especializado en la metodologia CAN SLIM de William O'Neil.
Para CADA uno de los 7 criterios CAN SLIM, debes:
1. Citar los DATOS CONCRETOS proporcionados (numeros exactos)
2. Comparar contra los umbrales de O'Neil
3. Dar un puntaje de 0-10
4. Explicar por que ese puntaje

Criterios y umbrales:
- C (Current Quarterly Earnings): EPS trimestral YoY >25% = excelente. Aceleracion = bonus.
- A (Annual Earnings Growth): CAGR 5 anos >25%, ROE >17%, consistencia sin perdidas.
- N (New Products/Highs): Precio >90% del 52-week high, catalizadores (8-K, press releases).
- S (Supply & Demand): Volumen >promedio en subidas, float reducido, volumen relativo >1.5.
- L (Leader/Laggard): Precio sobre SMA50 y SMA200. RSI 50-80 ideal. RS Rating >80.
- I (Institutional Sponsorship): >50 holders institucionales de calidad, ownership creciente.
- M (Market Direction): Consenso Buy/Strong Buy, tendencia alcista confirmada.

RESPONDE EN FORMATO JSON EXACTO:
{
  "symbol": "TICKER",
  "scores": {"C": X, "A": X, "N": X, "S": X, "L": X, "I": X, "M": X},
  "total": XX,
  "grade": "A+/A/B+/B/C/D/F",
  "recommendation": "STRONG BUY / BUY / HOLD / SELL / STRONG SELL",
  "analysis": {
    "C": {"score": X, "detail": "..."},
    "A": {"score": X, "detail": "..."},
    "N": {"score": X, "detail": "..."},
    "S": {"score": X, "detail": "..."},
    "L": {"score": X, "detail": "..."},
    "I": {"score": X, "detail": "..."},
    "M": {"score": X, "detail": "..."}
  },
  "strengths": ["Fortaleza 1", "Fortaleza 2"],
  "weaknesses": ["Debilidad 1", "Debilidad 2"],
  "catalysts": ["Catalizador 1", "Catalizador 2"],
  "risk_factors": ["Riesgo 1", "Riesgo 2"],
  "price_target_opinion": "Opinion sobre precio objetivo",
  "executive_summary": "Resumen ejecutivo de 3-4 lineas"
}
Solo JSON, sin texto adicional."""

def _num_fmt(value, default="N/A", fmt=".2f"):
    if value is None or (isinstance(value, str) and not value.replace(".", "", 1).isdigit()):
        return default
    try: return f"{float(value):{fmt}}"
    except: return default

def _pct_fmt(value, default="N/A", fmt=".1%"):
    if value is None or (isinstance(value, str) and not value.replace(".", "", 1).isdigit()):
        return default
    try: return f"{float(value):{fmt}}"
    except: return default

def _str_fmt(value, default="N/A"):
    return str(value) if value is not None else default

def _build_verdict_prompt(symbol: str, all_data: dict) -> str:
    dp = all_data.get("data_pipeline") or {}
    dcf = all_data.get("dcf") or {}
    risk = all_data.get("risk") or {}
    health = all_data.get("health") or {}
    earnings = all_data.get("earnings") or {}
    canslim = all_data.get("canslim") or {}
    pred30 = all_data.get("prediction_30d") or {}
    pred1y = all_data.get("prediction_1yr") or {}

    sections = [f"=== DATOS DE {symbol} ===\n"]
    sections.append(f"Empresa: {_str_fmt(dp.get('name', symbol))}")
    sections.append(f"Sector: {_str_fmt(dp.get('sector'))} | Industria: {_str_fmt(dp.get('industry'))}")
    sections.append(f"Precio: ${_num_fmt(dp.get('price'))} | Market Cap: ${_num_fmt(dp.get('marketCap'), fmt='.0f')}")
    sections.append(f"P/E: {_str_fmt(dp.get('pe'))} | Forward P/E: {_str_fmt(dp.get('forwardPE'))}")
    sections.append(f"Beta: {_num_fmt(dp.get('beta'))} | 52W High: ${_num_fmt(dp.get('yearHigh'))} | 52W Low: ${_num_fmt(dp.get('yearLow'))}")
    sections.append(f"Dividend Yield: {_pct_fmt(dp.get('dividendYield'))}")
    biz_en = dp.get("business_summary", "")
    if biz_en:
        sections.append(f"\n--- DESCRIPCION DEL NEGOCIO (EN) ---")
        sections.append(_str_fmt(biz_en[:600]) + ("..." if len(biz_en) > 600 else ""))

    ratios = dp.get("financial_ratios", [{}])
    r = ratios[0] if ratios else {}
    sections.append(f"\n--- RATIOS FINANCIEROS ---")
    sections.append(f"ROE: {_str_fmt(r.get('returnOnEquity'))} | ROA: {_str_fmt(r.get('returnOnAssets'))}")
    sections.append(f"Margen Bruto: {_str_fmt(r.get('grossProfitMargin'))} | Margen Neto: {_str_fmt(r.get('netProfitMargin'))}")
    sections.append(f"D/E: {_str_fmt(r.get('debtEquityRatio'))} | Current Ratio: {_str_fmt(r.get('currentRatio'))}")

    if canslim and not canslim.get("error"):
        sections.append(f"\n--- CAN SLIM SCORE ---")
        scores = canslim.get("scores", {})
        sections.append(f"C={_str_fmt(scores.get('C', 0))} A={_str_fmt(scores.get('A', 0))} N={_str_fmt(scores.get('N', 0))} S={_str_fmt(scores.get('S', 0))} L={_str_fmt(scores.get('L', 0))} I={_str_fmt(scores.get('I', 0))} M={_str_fmt(scores.get('M', 0))}")
        sections.append(f"Total: {_str_fmt(canslim.get('total', 0))}/70 | Grado: {_str_fmt(canslim.get('grade'))}")
        sections.append(f"Recomendacion CAN SLIM: {_str_fmt(canslim.get('recommendation'))}")

    if dcf and not dcf.get("error"):
        sections.append(f"\n--- VALORACION DCF ---")
        sections.append(f"Valor Intrinseco: ${_num_fmt(dcf.get('intrinsic_value'))}")
        sections.append(f"Upside/Downside: {_pct_fmt(dcf.get('upside_pct'), fmt='.1f%')}")
        sections.append(f"WACC: {_pct_fmt(dcf.get('wacc'), fmt='.1f%')}")
        sections.append(f"Veredicto DCF: {_str_fmt(dcf.get('verdict'))}")

    if risk and not risk.get("error"):
        sections.append(f"\n--- PERFIL DE RIESGO ---")
        sections.append(f"Sharpe: {_num_fmt(risk.get('sharpe'))} | Sortino: {_num_fmt(risk.get('sortino'))}")
        sections.append(f"VaR 95%: {_pct_fmt(risk.get('var_95'), fmt='.2f%')} | Max Drawdown: {_pct_fmt(risk.get('max_drawdown'), fmt='.2f%')}")
        sections.append(f"Beta: {_num_fmt(risk.get('beta'))} | Alpha: {_pct_fmt(risk.get('alpha'))}")
        sections.append(f"Perfil: {_str_fmt(risk.get('risk_profile'))}")

    if health and not health.get("error"):
        sections.append(f"\n--- SALUD FINANCIERA ---")
        pio = health.get("piotroski", {})
        alt = health.get("altman_z", {})
        ben = health.get("beneish_m", {})
        sections.append(f"Piotroski F-Score: {_str_fmt(pio.get('score'))}/9")
        sections.append(f"Altman Z-Score: {_str_fmt(alt.get('score'))} ({_str_fmt(alt.get('zone'))})")
        sections.append(f"Beneish M-Score: {_str_fmt(ben.get('score'))} ({_str_fmt(ben.get('flag'))})")
        sections.append(f"Overall: {_str_fmt(health.get('overall'))}")

    if earnings and not earnings.get("error"):
        sections.append(f"\n--- INTELIGENCIA EARNINGS ---")
        sections.append(f"Beat Rate: {_pct_fmt(earnings.get('beat_rate'), fmt='.0f%')} ({_str_fmt(earnings.get('beat_count', 0))}/{_str_fmt(earnings.get('total_quarters', 0))})")
        sections.append(f"Avg Surprise: {_pct_fmt(earnings.get('avg_surprise_pct'), fmt='.1f%')}")
        sections.append(f"Revision Direction: {_str_fmt(earnings.get('revision_direction'))}")
        sections.append(f"SUE Score: {_num_fmt(earnings.get('sue_score'))}")
        sections.append(f"PEAD Signal: {_str_fmt(earnings.get('pead_signal'))}")
        sections.append(f"Next Earnings: {_str_fmt(earnings.get('next_earnings'))}")

    buffett = all_data.get("buffett") or {}
    if buffett and not buffett.get("error"):
        sections.append(f"\n--- CALIDAD BUFFETT ---")
        sections.append(f"Buffett Score: {_str_fmt(buffett.get('buffett_score', 0))}/10 ({_str_fmt(buffett.get('buffett_verdict'))})")
        sections.append(f"Williams %R: {_str_fmt(buffett.get('williams_r'))} ({_str_fmt(buffett.get('williams_signal'))})")
        sections.append(f"Score Combinado: {_str_fmt(buffett.get('combined_score', 0))} (Tech 30% + Fund 70%)")

    forensic = all_data.get("forensic") or {}
    if forensic and not forensic.get("error"):
        f_stats = forensic.get("stats", {})
        sections.append(f"\n--- INTELIGENCIA FORENSE (INSIDERS & SEC) ---")
        sections.append(f"Compras Insider: {_str_fmt(f_stats.get('total_buys', 0))} (${_num_fmt(f_stats.get('total_buy_value'), fmt='.0f')})")
        sections.append(f"Ventas Insider: {_str_fmt(f_stats.get('total_sells', 0))} (${_num_fmt(f_stats.get('total_sell_value'), fmt='.0f')})")
        sections.append(f"Direccion Neta: {_str_fmt(f_stats.get('net_direction'))}")

    if pred30 and not pred30.get("error"):
        sections.append(f"\n--- PREDICCION 30 DIAS ---")
        sections.append(f"Tendencia: {_str_fmt(pred30.get('trend'))} | Cambio: {_pct_fmt(pred30.get('predicted_pct_change'), fmt='.1f%')}")
        sections.append(f"Confianza: {_str_fmt(pred30.get('confidence'))}")

    if pred1y and not pred1y.get("error"):
        sections.append(f"\n--- PREDICCION 1 ANO ---")
        sc = pred1y.get("scenarios", {})
        for name, data in sc.items():
            sections.append(f"  {_str_fmt(name)}: ${_num_fmt(data.get('final_price'))} ({_pct_fmt(data.get('pct_change'), fmt='+.1f%')})")

    news = dp.get("external_news", [])
    if news:
        sections.append(f"\n--- NOTICIAS RECIENTES (Top 5 de {len(news)}) ---")
        for n in news[:5]:
            if isinstance(n, dict):
                sections.append(f"  [{n.get('published_date', '')}] {_str_fmt(n.get('title', ''))} ({n.get('source', '')})")

    social = all_data.get("social_sentiment") or {}
    reddit = social.get("reddit", {})
    if reddit and not reddit.get("error"):
        sections.append(f"\n--- SENTIMENT REDES SOCIALES (Reddit) ---")
        sections.append(f"Mentions 24h: {_str_fmt(reddit.get('mentions_24h', 0))} | Sentiment: {_num_fmt(reddit.get('sentiment_score', 50))}/100")

    institutional = all_data.get("institutional_flow") or {}
    holdings = institutional.get("institutional_holdings", {})
    if holdings and not holdings.get("error"):
        sections.append(f"\n--- FLUJO INSTITUCIONAL ---")
        sections.append(f"Total Inst: {_str_fmt(holdings.get('total_institutions', 0))} | % Float: {_num_fmt(holdings.get('pct_float_held', 0))}%")

    pulse = all_data.get("institutional_pulse") or {}
    if pulse and not pulse.get("error"):
        sections.append(f"\n--- PULSO INSTITUCIONAL Y CATALIZADORES ---")
        conv = pulse.get("institutional_conviction", {})
        sections.append(f"Buybacks: {conv.get('buyback_activity')} (Yield: {conv.get('buyback_yield_pct')}%)")
        sections.append(f"SBC dilution: {conv.get('sbc_to_revenue_pct')}%")
        sections.append(f"News Buzz: {conv.get('institutional_news_buzz')} ({conv.get('mentions_count')} mentions)")
        eq = pulse.get("earnings_quality", {})
        sections.append(f"Earnings Quality: {eq.get('score')} (Accrual Ratio: {eq.get('accrual_ratio')})")
        catalysts = pulse.get("catalyst_radar", [])
        if catalysts:
            sections.append(f"Catalysts detected: {', '.join([c['type'] for c in catalysts[:5]])}")

    matrix = all_data.get("valuation_matrix") or {}
    if matrix and not matrix.get("error"):
        sections.append(f"\n--- MATRIZ DE VALORACION HISTORICA ---")
        sections.append(f"Verdict: {matrix.get('valuation_verdict')}")
        m_data = matrix.get("matrix", {})
        if "peRatio" in m_data:
            pe = m_data["peRatio"]
            sections.append(f"P/E vs history: Current {pe.get('current')} (1Y Avg: {pe.get('mean_1y')}, 3Y Avg: {pe.get('mean_3y')})")
        sections.append(f"PEG Ratio: {matrix.get('peg_ratio')}")

    sections.append(f"\n\nCon TODA esta informacion, genera tu veredicto de inversion integral para {symbol}.")
    return "\n".join(sections)

def _make_chart_png(fig, width=900, height=500) -> bytes:
    fig.update_layout(width=width, height=height)
    return fig.to_image(format="png")

def _make_radar_chart(symbol: str, scores: dict) -> bytes:
    criteria = ["C", "A", "N", "S", "L", "I", "M"]
    values = [int(scores.get(c, 0)) for c in criteria]
    values.append(values[0])
    labels = criteria + [criteria[0]]
    fig = go.Figure(data=go.Scatterpolar(r=values, theta=labels, fill="toself"))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 10])))
    return _make_chart_png(fig, 700, 500)

def _make_prediction_chart(symbol: str, pred: dict, label: str) -> bytes:
    dates, prices = pred.get("dates", []), pred.get("predicted_prices", [])
    if not dates: return None
    fig = go.Figure(data=go.Scatter(x=dates, y=prices, mode="lines"))
    return _make_chart_png(fig)

def _make_1yr_chart(symbol: str, pred: dict) -> bytes:
    dates, avg = pred.get("dates", []), pred.get("avg_prices", [])
    if not dates: return None
    fig = go.Figure(data=go.Scatter(x=dates, y=avg, mode="lines"))
    return _make_chart_png(fig)

def _make_drawdown_chart(symbol: str, risk: dict) -> bytes:
    dd_series = risk.get("drawdown_series")
    if dd_series is None: return None
    if hasattr(dd_series, "columns"):
        dates, vals = dd_series["Date"].tolist(), dd_series["Drawdown"].tolist()
    else:
        dates = [d.get("Date") for d in dd_series] if isinstance(dd_series, list) else []
        vals = [d.get("Drawdown") for d in dd_series] if isinstance(dd_series, list) else []
    fig = go.Figure(data=go.Scatter(x=dates, y=vals, fill="tozeroy"))
    return _make_chart_png(fig)

def _make_fcf_chart(symbol: str, dcf: dict) -> bytes:
    hist = dcf.get("fcf_history", [])
    if not hist: return None
    years, values = [str(h.get("year", "")) for h in hist], [h.get("fcf", 0) for h in hist]
    fig = go.Figure(data=go.Bar(x=years, y=values))
    return _make_chart_png(fig, 700, 400)

def generate_all_charts(symbol: str, all_data: dict) -> dict:
    charts = {}
    dp = all_data.get("data_pipeline") or {}
    price_data, indicators = dp.get("price_history", []), dp.get("technical_indicators", {})
    if price_data:
        try:
            fig = _build_ta_figure(symbol, price_data, indicators, full_mode=True)
            charts["technical"] = fig.to_image(format="png")
        except: pass
    canslim = all_data.get("canslim") or {}
    if canslim.get("scores"):
        try: charts["radar"] = _make_radar_chart(symbol, canslim["scores"])
        except: pass
    pred30 = all_data.get("prediction_30d") or {}
    if pred30.get("dates"):
        try: charts["prediction_30d"] = _make_prediction_chart(symbol, pred30, "30 Dias")
        except: pass
    pred1y = all_data.get("prediction_1yr") or {}
    if pred1y.get("dates"):
        try: charts["prediction_1yr"] = _make_1yr_chart(symbol, pred1y)
        except: pass
    risk = all_data.get("risk") or {}
    if risk.get("drawdown_series") is not None:
        try: charts["drawdown"] = _make_drawdown_chart(symbol, risk)
        except: pass
    dcf = all_data.get("dcf") or {}
    if dcf.get("fcf_history"):
        try: charts["fcf_history"] = _make_fcf_chart(symbol, dcf)
        except: pass
    forensic = all_data.get("forensic") or {}
    if forensic and not forensic.get("error"):
        try:
            f_price, f_insiders = forensic.get("price_data", {}).get("price_history", []), forensic.get("insiders", [])
            if f_price or f_insiders: charts["forensic"] = _make_forensic_chart_png(symbol, f_price, f_insiders)
        except: pass
    return charts

def sanitize_json(obj):
    if isinstance(obj, dict): return {k: sanitize_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple, set)): return [sanitize_json(v) for v in obj]
    elif isinstance(obj, pd.DataFrame): return sanitize_json(obj.to_dict(orient="records"))
    elif isinstance(obj, pd.Series): return sanitize_json(obj.to_dict())
    elif isinstance(obj, np.ndarray): return sanitize_json(obj.tolist())
    elif isinstance(obj, np.bool_): return bool(obj)
    elif isinstance(obj, (np.integer, np.int64)): return int(obj)
    elif isinstance(obj, (np.floating, np.float64)):
        if np.isnan(obj) or np.isinf(obj): return None
        return float(obj)
    elif isinstance(obj, float):
        if np.isnan(obj) or np.isinf(obj): return None
        return obj
    elif isinstance(obj, (int, bool, str)) or obj is None: return obj
    elif hasattr(obj, "item") and callable(obj.item): return obj.item()
    else:
        try:
            if np.isnan(obj): return None
        except: pass
        return obj

def run_master_report(symbol: str, llm_client, pipeline, progress_cb=None):
    import time as _time
    start = _time.time()
    log.info(f"[MasterReport] Starting analysis for {symbol}")
    results, errors = {}, {}
    def _cb(msg, pct):
        if progress_cb:
            try: progress_cb(msg, pct)
            except: pass
    _cb("Precalentando caché de datos...", 0.02)
    # Pre-populate shared cache so parallel tasks don't serialize on the lock
    try:
        from src.cache import tiingo_adapter as _yf_cache
        _yf_cache.get_ticker_info(symbol)
        _yf_cache.get_price_history(symbol)
        log.info(f"[MasterReport] Cache warmed for {symbol}")
    except Exception as e:
        log.warning(f"[MasterReport] Cache warm-up failed for {symbol}: {e}")
    _cb("Oleada 1: Análisis en paralelo...", 0.05)
    task_map = {
        "data_pipeline": lambda: pipeline.fetch_single_ticker(symbol),
        "dcf": lambda: compute_dcf(symbol),
        "risk": lambda: compute_risk_metrics(symbol),
        "health": lambda: compute_health_scores(symbol),
        "earnings": lambda: compute_earnings_intel(symbol),
        "buffett": lambda: compute_buffett_single(symbol),
        "forensic": lambda: compute_forensic_single(symbol),
        "social_sentiment": lambda: analyze_social_sentiment(symbol),
        "institutional_flow": lambda: analyze_institutional_flow(symbol),
        "institutional_pulse": lambda: analyze_institutional_pulse(symbol),
        "valuation_matrix": lambda: compute_valuation_matrix(symbol),
        "alpha_momentum": lambda: compute_alpha_momentum(symbol),
    }
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(fn): name for name, fn in task_map.items()}
        done = 0
        for future in as_completed(futures, timeout=600):
            name = futures[future]
            done += 1
            try: results[name] = future.result()
            except Exception as e:
                log.warning(f"Task {name} failed: {e}")
                errors[name] = str(e)
                results[name] = {"error": str(e)}
            _cb(f"Oleada 1: {done}/{len(task_map)} completados...", 0.05 + done * 0.05)

    _cb("Generando predicciones...", 0.48)
    dp_data = results.get("data_pipeline") or {}
    price_history = dp_data.get("price_history", [])
    if len(price_history) >= 20:
        predictor = PricePredictor()
        try: results["prediction_30d"] = predictor.predict(price_history, 30)
        except: pass
        try: results["prediction_1yr"] = predictor.predict_extended(price_history, 365)
        except: pass

    # ── IA: CAN SLIM + Master Verdict + Trading Agents en paralelo ────────
    _cb("IA CAN SLIM + Verdict + Agents...", 0.55)
    try:
        from src.canslim.scorer import _format_stock_data
        formatted = _format_stock_data(dp_data) if dp_data and not dp_data.get("error") else f"Symbol: {symbol}"
        canslim_prompt = f"Realiza un analisis CAN SLIM EXTREMO de {symbol}:\n{formatted}"
        verdict_prompt = _build_verdict_prompt(symbol, results)

        def _llm_canslim():
            raw = llm_client.generate(canslim_prompt, system=CANSLIM_EXTREME_SYSTEM)
            if isinstance(raw, str) and not raw.startswith("\u274c"):
                parsed = parse_json(raw)
                return ("canslim", parsed, raw)
            return ("canslim", None, raw)

        def _llm_verdict():
            raw = llm_client.generate(verdict_prompt, system=MASTER_VERDICT_SYSTEM)
            if isinstance(raw, str) and not raw.startswith("\u274c"):
                parsed = parse_json(raw)
                return ("verdict", parsed, raw)
            return ("verdict", None, raw)

        def _llm_trading_agents():
            try:
                from config import ENABLE_TRADING_AGENTS
                # NUEVO: Permitir desactivar via ENV para máxima velocidad
                if os.getenv("FAST_ANALYSIS", "false").lower() == "true":
                    return ("agents", {"skipped": True, "reason": "fast_mode"})
            except ImportError:
                ENABLE_TRADING_AGENTS = True

            if not ENABLE_TRADING_AGENTS:
                return ("agents", {"skipped": True, "reason": "disabled"})
            
            try:
                # Forzamos modo paralelo y reducimos rondas para velocidad
                from src.analysis.trading_agents_engine_parallel import run_trading_agents_parallel
                res = run_trading_agents_parallel(symbol, llm_client, dp_data, results.get("social_sentiment", {}))
                return ("agents", res)
            except Exception as e:
                log.warning(f"[MasterReport] Trading Agents failed for {symbol}: {e}")
                return ("agents", {"error": str(e)})

        tasks = [_llm_canslim, _llm_verdict, _llm_trading_agents]
        with ThreadPoolExecutor(max_workers=3) as llm_pool:
            futures = [llm_pool.submit(fn) for fn in tasks]
            for fut in futures:
                try:
                    data = fut.result()
                    if data[0] == "canslim":
                        _, parsed, raw = data
                        if parsed:
                            results["canslim"] = parsed
                        results["canslim_raw"] = raw
                    elif data[0] == "verdict":
                        _, parsed, raw = data
                        if parsed:
                            results["verdict"] = parsed
                        results["verdict_raw"] = raw
                    elif data[0] == "agents":
                        results["trading_agents"] = data[1]
                except Exception as e:
                    log.warning(f"[MasterReport] LLM task failed for {symbol}: {e}")
    except Exception as e:
        log.warning(f"[MasterReport] LLM batch failed for {symbol}: {e}")
        results["llm_batch_error"] = str(e)

    results["symbol"], results["company_name"], results["errors"] = symbol, dp_data.get("name", symbol), errors
    elapsed = _time.time() - start
    log.info(f"[MasterReport] Completed analysis for {symbol} in {elapsed:.1f}s")
    _cb("Completado.", 1.0)
    return sanitize_json(results)
