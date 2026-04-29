from concurrent.futures import ThreadPoolExecutor, as_completed
import config

# ── Constantes ────────────────────────────────────────────────────────
CANSLIM_SYSTEM_PROMPT = """IMPORTANTE: Debes responder EXCLUSIVAMENTE en ESPAÑOL. Todos los análisis, explicaciones y textos deben estar en español.

Eres un analista financiero experto en la metodología CAN SLIM de William O'Neil.
Evalúa cada acción según los 7 criterios CAN SLIM usando los DATOS CONCRETOS proporcionados.

## Rúbrica de Scoring (0-10 por criterio):

1. **C** (Current Quarterly Earnings):
   - Usa "Quarterly Earnings" para comparar EPS actual vs mismo trimestre año anterior.
   - >25% YoY growth = 8-10 | 15-25% = 6-7 | 0-15% = 3-5 | Negativo = 0-2
   - ACELERACIÓN: Si el crecimiento QoQ está ACELERANDO (Q1>Q2>Q3 en %) suma +1 al score.
   - CLAVE de O'Neil: La aceleración del crecimiento de EPS es MÁS importante que el nivel absoluto.
   - Si hay datos de "EPS Acceleration" en los datos, úsalos directamente.

2. **A** (Annual Earnings Growth):
   - Usa "Annual Earnings" y el CAGR si está disponible.
   - CAGR >25% con consistencia 5 años = 8-10 | 15-25% = 6-7 | <15% o irregular = 3-5 | Pérdidas = 0-2
   - ROE >17% = excelente para O'Neil. ROE >25% = excepcional.
   - También considera: ¿el crecimiento anual es CONSISTENTE (sin años de pérdidas)?

3. **N** (New Products/Management/Price Highs):
   - Precio cerca de yearHigh (>90% del máximo de 52 semanas) = catalizador de breakout.
   - 8-K filings recientes (>3) sugieren eventos corporativos relevantes.
   - Nuevos productos, contratos, expansiones de mercado mencionados en noticias.
   - >90% de high + múltiples 8-K = 8-10 | Cerca de high = 6-7 | Lejos = 0-5.

4. **S** (Supply & Demand):
   - Volumen alto vs promedio en subidas = demanda fuerte.
   - Volumen Relativo > 1.5x en días alcistas = ideal.
   - Float pequeño (<50M shares) + volumen alto = explosivo.
   - Volume surge + precio subiendo = 8-10 | Normal = 5 | Bajo volumen en subidas = 0-3.

5. **L** (Leader/Laggard):
   - Precio por encima de SMA 50 Y SMA 200 = líder.
   - RSI 50-80 = fuerza sin sobrecompra. RSI >80 = sobrecomprado = peligro.
   - RS Rating estimado: si el precio sube más que el mercado en últimos 12 meses = líder.
   - Sobre SMA 200 + RSI 50-80 + fuerza relativa = 8-10 | Sobre SMA 50 = 6-7 | Debajo = 0-5.

6. **I** (Institutional Sponsorship):
   - Usa "Institutional Holdings" si está disponible.
   - >100 holders institucionales con ownership creciente = 9-10.
   - >50 holders = 7-8 | 20-50 = 5-6 | <20 = 3-4.
   - Presencia de Fidelity, T. Rowe Price, BlackRock, Vanguard = señal positiva adicional.
   - Si NO hay datos, asigna 5 (neutral).

7. **M** (Market Direction):
   - Consenso analista "Buy/Strong Buy" + SMA 200 alcista = mercado favorable.
   - Strong Buy consensus + tendencia alcista del S&P500 = 7-10 | Mixed = 5-6 | Bearish = 0-4.
   - Considera también el sector: ¿el sector está en rotación favorable?

## REGLAS IMPORTANTES:
- Si NO hay datos para un criterio, asigna 5 (neutral), NUNCA 0.
- Basa tus puntajes en DATOS CONCRETOS. Cita números específicos en la justificación.
- La justificación DEBE mencionar: EPS YoY%, aceleración QoQ, CAGR, ROE, RSI, precio vs SMA, holders si disponibles.
- EPS Acceleration es el criterio más importante para O'Neil — si está acelerando, refleja eso.
- Total = suma de los 7 scores (máximo 70).

## FORMATO DE RESPUESTA OBLIGATORIO (JSON):
{
  "symbol": "TICKER",
  "scores": {"C": X, "A": X, "N": X, "S": X, "L": X, "I": X, "M": X},
  "total": XX,
  "eps_acceleration": "Acelerando / Desacelerando / Estable / Sin datos",
  "canslim_grade": "A+ / A / B+ / B / C / D / F",
  "justification": "Análisis detallado de 3-4 líneas citando datos concretos (EPS YoY%, aceleración QoQ, CAGR, ROE, RSI, holders, precio vs SMA)"
}

Responde SOLO con el JSON, sin texto adicional."""


class CANSLIMScorer:
    """Puntua acciones segun CAN SLIM usando un LLM local."""

    def __init__(self, llm_client, model_name: str):
        self.llm_client = llm_client
        self.model_name = model_name

    def score_stock(self, symbol: str, stock_data: dict) -> dict:
        """Puntua una accion individual."""
        prompt = f"""Analiza la siguiente accion con la metodologia CAN SLIM:

IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL. Todos los análisis, explicaciones y textos deben estar en español.

Simbolo: {symbol}
Datos:
{_format_stock_data(stock_data)}

Genera tu evaluacion CAN SLIM en formato JSON."""

        raw = self.llm_client.generate(prompt=prompt, system=CANSLIM_SYSTEM_PROMPT)
        return _parse_score_response(raw, symbol)

    def rank_stocks(
        self, stocks_data: list[dict], progress_callback=None
    ) -> list[dict]:
        """Puntua y rankea una lista de acciones. Devuelve ordenado desc por total.

        Uses ThreadPoolExecutor to run LLM scoring calls in parallel.
        LLM_PARALLEL_WORKERS controls concurrency (default 2 — safe for local Ollama).

        Args:
            stocks_data: lista de dicts con datos de acciones.
            progress_callback: opcional, callable(current, total, result) llamado tras cada evaluacion.
        """
        total_count = len(stocks_data)
        max_workers = getattr(config, "LLM_PARALLEL_WORKERS", 2)

        def _score_one(args: tuple) -> tuple[int, dict]:
            idx, stock = args
            symbol = stock.get("symbol", "???")
            try:
                score = self.score_stock(symbol, stock)
                score["enriched"] = stock
            except Exception as e:
                score = {
                    "symbol": symbol,
                    "scores": {},
                    "total": 0,
                    "justification": f"Error al evaluar: {e}",
                    "enriched": stock,
                }
            return idx, score

        results_map: dict[int, dict] = {}
        completed = 0

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_idx = {
                executor.submit(_score_one, (i, stock)): i
                for i, stock in enumerate(stocks_data)
            }
            for future in as_completed(future_to_idx):
                completed += 1
                try:
                    idx, score = future.result()
                except Exception as e:
                    idx = future_to_idx[future]
                    stock = stocks_data[idx]
                    score = {
                        "symbol": stock.get("symbol", "???"),
                        "scores": {},
                        "total": 0,
                        "justification": f"Error al evaluar: {e}",
                        "enriched": stock,
                    }
                results_map[idx] = score
                if progress_callback:
                    progress_callback(completed, total_count, score)

        results = [results_map[i] for i in range(total_count) if i in results_map]
        results.sort(key=lambda x: int(x.get("total", 0) or 0), reverse=True)
        return results


# Keys complejas que se manejan en secciones dedicadas
_COMPLEX_KEYS = frozenset(
    {
        "sentiment_data",
        "technical_indicators",
        "financial_ratios",
        "income_statement_annual",
        "income_statement_quarterly",
        "institutional_holders",
        "sec_filings",
        "finnhub_quote",
        "company_info",
        "balance_sheet",
        "cash_flow_summary",
        "earnings_estimates",
        "price_history",
        "yahoo_recommendations",
        "external_news",
    }
)


def _format_stock_data(data: dict) -> str:
    """Formatea datos de una accion para el prompt, incluyendo datos multi-fuente."""
    lines = []

    # Campos basicos (escalares)
    for key, value in data.items():
        if key in _COMPLEX_KEYS:
            continue
        if isinstance(value, (list, dict)):
            continue
        lines.append(f"- {key}: {value}")

    # --- Quarterly Earnings (criterio C) ---
    quarterly = data.get("income_statement_quarterly", [])
    if quarterly and isinstance(quarterly, list):
        lines.append("\nQuarterly Earnings (C - Current Earnings):")
        for q in quarterly[:5]:
            period = q.get("date", q.get("period", "?"))
            eps = q.get("eps", q.get("epsdiluted", "N/A"))
            revenue = q.get("revenue", "N/A")
            net_income = q.get("netIncome", "N/A")
            lines.append(
                f"  {period}: EPS={eps}, Revenue={revenue}, NetIncome={net_income}"
            )

        # YoY EPS growth si hay 5+ trimestres
        if len(quarterly) >= 5:
            try:
                cur = float(
                    quarterly[0].get("eps", quarterly[0].get("epsdiluted", 0)) or 0
                )
                ago = float(
                    quarterly[4].get("eps", quarterly[4].get("epsdiluted", 0)) or 0
                )
                if ago == 0:
                    if cur > 0:
                        lines.append(
                            "  -> YoY Quarterly EPS Growth: Infinite (from zero EPS)"
                        )
                    elif cur < 0:
                        lines.append(
                            "  -> YoY Quarterly EPS Growth: Infinite Negative (from zero EPS)"
                        )
                    else:
                        lines.append(
                            "  -> YoY Quarterly EPS Growth: 0.0% (EPS remained zero)"
                        )
                else:
                    growth = ((cur - ago) / abs(ago)) * 100
                    if abs(ago) < 0.01 and abs(growth) > 1000:
                        lines.append(
                            f"  -> YoY Quarterly EPS Growth: {growth:+.1f}% (Extreme due to small base EPS of {ago:+.4f})"
                        )
                    else:
                        lines.append(f"  -> YoY Quarterly EPS Growth: {growth:+.1f}%")
            except (ValueError, TypeError):
                pass

        # ── ACELERACIÓN DE EPS (clave para O'Neil) ──────────────────────
        # Compara el crecimiento YoY de los últimos 3 trimestres para detectar aceleración
        if len(quarterly) >= 8:
            try:
                eps_vals = []
                for q in quarterly[:8]:
                    v = q.get("eps", q.get("epsdiluted"))
                    eps_vals.append(float(v) if v is not None else None)

                # Calcular YoY growth para los últimos 3 trimestres
                yoy_growths = []
                for i in range(min(3, len(quarterly) - 4)):
                    cur_eps = eps_vals[i]
                    yr_ago_eps = eps_vals[i + 4]
                    if (
                        cur_eps is not None
                        and yr_ago_eps is not None
                        and yr_ago_eps != 0
                    ):
                        g = ((cur_eps - yr_ago_eps) / abs(yr_ago_eps)) * 100
                        yoy_growths.append(round(g, 1))

                if len(yoy_growths) >= 2:
                    lines.append(
                        f"\n  EPS YoY Growth (Q1→Q3): {' → '.join([f'{g:+.1f}%' for g in yoy_growths])}"
                    )
                    # Determinar si está acelerando
                    if len(yoy_growths) >= 2:
                        if (
                            yoy_growths[0] > yoy_growths[1]
                        ):  # Q más reciente > Q anterior
                            lines.append(
                                "  -> *** EPS ACCELERATION DETECTED *** (criterio clave de O'Neil)"
                            )
                        elif yoy_growths[0] < yoy_growths[1]:
                            lines.append(
                                "  -> EPS Deceleration detected (señal de alerta)"
                            )
                        else:
                            lines.append("  -> EPS Growth Stable")
            except (ValueError, TypeError):
                pass

        # ── QoQ EPS GROWTH (secuencial) ──────────────────────────────────
        if len(quarterly) >= 3:
            try:
                q_eps = []
                for q in quarterly[:4]:
                    v = q.get("eps", q.get("epsdiluted"))
                    q_eps.append(float(v) if v is not None else None)

                qoq_growths = []
                for i in range(len(q_eps) - 1):
                    if (
                        q_eps[i] is not None
                        and q_eps[i + 1] is not None
                        and q_eps[i + 1] != 0
                    ):
                        g = ((q_eps[i] - q_eps[i + 1]) / abs(q_eps[i + 1])) * 100
                        qoq_growths.append(f"{g:+.1f}%")
                if qoq_growths:
                    lines.append(f"  EPS QoQ (secuencial): {' → '.join(qoq_growths)}")
            except (ValueError, TypeError):
                pass

    # --- Annual Earnings (criterio A) ---
    annual = data.get("income_statement_annual", [])
    if annual and isinstance(annual, list):
        lines.append("\nAnnual Earnings (A - Annual Growth):")
        for a in annual[:5]:
            period = a.get("date", a.get("calendarYear", "?"))
            eps = a.get("eps", a.get("epsdiluted", "N/A"))
            revenue = a.get("revenue", "N/A")
            net_income = a.get("netIncome", "N/A")
            lines.append(
                f"  {period}: EPS={eps}, Revenue={revenue}, NetIncome={net_income}"
            )

        # CAGR de EPS si hay 2+ anos
        if len(annual) >= 2:
            try:
                recent = float(
                    annual[0].get("eps", annual[0].get("epsdiluted", 0)) or 0
                )
                oldest = float(
                    annual[-1].get("eps", annual[-1].get("epsdiluted", 0)) or 0
                )
                years = len(annual) - 1
                if oldest > 0 and recent > 0 and years > 0:
                    cagr = ((recent / oldest) ** (1 / years) - 1) * 100
                    lines.append(f"  -> {years}-Year EPS CAGR: {cagr:+.1f}%")
            except (ValueError, TypeError):
                pass

    # --- Financial Ratios ---
    ratios = data.get("financial_ratios", [])
    if ratios and isinstance(ratios, list) and ratios:
        latest = ratios[0] if isinstance(ratios[0], dict) else {}
        if latest:
            lines.append("\nFinancial Ratios (Latest):")
            ratio_fields = [
                ("returnOnEquity", "ROE"),
                ("returnOnAssets", "ROA"),
                ("debtEquityRatio", "Debt/Equity"),
                ("currentRatio", "Current Ratio"),
                ("priceEarningsRatio", "P/E"),
                ("priceToBookRatio", "P/B"),
                ("grossProfitMargin", "Gross Margin"),
                ("operatingProfitMargin", "Operating Margin"),
                ("netProfitMargin", "Net Margin"),
            ]
            for ratio_key, label in ratio_fields:
                val = latest.get(ratio_key)
                if val is not None:
                    try:
                        lines.append(f"  {label}: {float(val):.3f}")
                    except (ValueError, TypeError):
                        lines.append(f"  {label}: {val}")

    # --- Institutional Holdings (criterio I) ---
    holders = data.get("institutional_holders", [])
    if holders and isinstance(holders, list):
        lines.append(
            f"\nInstitutional Holdings (I - Sponsorship): {len(holders)} holders"
        )
        for h in holders[:5]:
            name = h.get("holder", h.get("investorName", "Unknown"))
            shares = h.get("shares", h.get("totalShares", "N/A"))
            lines.append(f"  - {name}: {shares} shares")

    # --- SEC Filings (criterio N - catalizadores) ---
    sec = data.get("sec_filings", {})
    if sec and isinstance(sec, dict):
        lines.append("\nSEC Filings (N - Catalysts):")
        if sec.get("latest_10k"):
            lines.append(f"  Latest 10-K: {sec['latest_10k'].get('filedAt', 'N/A')}")
        if sec.get("latest_10q"):
            lines.append(f"  Latest 10-Q: {sec['latest_10q'].get('filedAt', 'N/A')}")
        lines.append(f"  Recent 8-K count: {sec.get('recent_8k_count', 0)}")

    # --- News Sentiment (Tiingo API) ---
    sentiment = data.get("sentiment_data", {})
    if sentiment:
        lines.append("\nNews Sentiment (Tiingo API):")
        consensus = sentiment.get("analyst_consensus", "N/A")
        lines.append(f"  Consensus: {consensus}")
        target = sentiment.get("price_target", {})
        if target:
            if target.get("targetMean"):
                lines.append(f"  Price Target Mean: ${target['targetMean']}")
            if target.get("targetHigh"):
                lines.append(f"  Price Target High: ${target['targetHigh']}")
            if target.get("targetLow"):
                lines.append(f"  Price Target Low: ${target['targetLow']}")
        recs = sentiment.get("recommendations", [])
        if recs:
            latest = recs[0]
            lines.append(
                f"  Latest Rec: Buy={latest.get('buy', 0)} Hold={latest.get('hold', 0)} "
                f"Sell={latest.get('sell', 0)} StrongBuy={latest.get('strongBuy', 0)}"
            )

    # --- Indicadores tecnicos ---
    tech = data.get("technical_indicators", {})
    if tech:
        lines.append("\nTechnical Indicators:")
        for ind_key in ("sma_20", "sma_50", "sma_200", "ema_12", "ema_26"):
            vals = tech.get(ind_key, [])
            if vals and isinstance(vals, list) and len(vals) > 0:
                latest = vals[0] if isinstance(vals[0], dict) else {}
                val = latest.get("value") or latest.get("SMA") or latest.get("EMA")
                if val is not None:
                    lines.append(f"  {ind_key}: {val}")
        # RSI
        rsi_vals = tech.get("rsi", [])
        if rsi_vals and isinstance(rsi_vals, list) and len(rsi_vals) > 0:
            latest = rsi_vals[0] if isinstance(rsi_vals[0], dict) else {}
            rsi_val = latest.get("value") or latest.get("RSI")
            if rsi_val is not None:
                lines.append(f"  RSI(14): {rsi_val}")
        # MACD
        macd_vals = tech.get("macd", [])
        if macd_vals and isinstance(macd_vals, list) and len(macd_vals) > 0:
            latest = macd_vals[0] if isinstance(macd_vals[0], dict) else {}
            macd_v = latest.get("MACD") or latest.get("macd")
            signal_v = latest.get("MACD_Signal") or latest.get("signal")
            if macd_v is not None:
                lines.append(f"  MACD: {macd_v}, Signal: {signal_v}")

    # --- Company Profile (Tiingo API) ---
    info = data.get("company_info", {})
    if info and isinstance(info, dict):
        lines.append("\nCompany Profile (Tiingo API):")
        if info.get("sector"):
            lines.append(f"  Sector: {info['sector']}")
        if info.get("industry"):
            lines.append(f"  Industry: {info['industry']}")
        if info.get("fullTimeEmployees"):
            lines.append(f"  Employees: {info['fullTimeEmployees']:,}")
        beta = info.get("beta")
        if beta:
            lines.append(f"  Beta: {beta:.2f}")
        short_ratio = info.get("shortRatio")
        if short_ratio:
            lines.append(f"  Short Ratio: {short_ratio:.2f}")
        insiders = info.get("heldPercentInsiders")
        if insiders:
            lines.append(f"  Insider Ownership: {insiders * 100:.1f}%")
        institutions = info.get("heldPercentInstitutions")
        if institutions:
            lines.append(f"  Institutional Ownership: {institutions * 100:.1f}%")
        # Float shares (importante para criterio S)
        float_shares = info.get("floatShares")
        if float_shares:
            if float_shares < 1e9:
                lines.append(f"  Float Shares: {float_shares / 1e6:.1f}M")
            else:
                lines.append(f"  Float Shares: {float_shares / 1e9:.2f}B")
        # Short % Float
        short_float = info.get("shortPercentOfFloat")
        if short_float:
            lines.append(f"  Short % Float: {short_float * 100:.1f}%")
        # Crecimiento trimestral de ingresos (de yfinance)
        rev_growth_q = info.get("revenueQuarterlyGrowth")
        if rev_growth_q:
            lines.append(f"  Revenue QoQ Growth: {rev_growth_q * 100:.1f}%")
        earnings_growth_q = info.get("earningsQuarterlyGrowth")
        if earnings_growth_q:
            lines.append(f"  Earnings QoQ Growth: {earnings_growth_q * 100:.1f}%")

    # --- RS Rating Estimado (Relative Strength — Criterio L) ---
    current_price = data.get("price")
    year_high = data.get("yearHigh")
    year_low = data.get("yearLow")
    if current_price and year_high and year_low:
        lines.append("\nPrice Strength Analysis (L - Leader/Laggard):")
        pct_from_high = current_price / year_high * 100
        lines.append(f"  Current Price % of 52W High: {pct_from_high:.1f}%")
        if pct_from_high >= 90:
            lines.append(
                "  -> *** NEAR 52W HIGH — Breakout candidate (O'Neil ideal) ***"
            )
        elif pct_from_high >= 75:
            lines.append("  -> Recovering from high — watch for base building")
        else:
            lines.append("  -> FAR from 52W HIGH — laggard signal")

    # --- Earnings Estimates (Tiingo API) ---
    estimates = data.get("earnings_estimates", {})
    if estimates and isinstance(estimates, dict):
        lines.append("\nEarnings Estimates (Analyst Consensus):")
        if estimates.get("currentEPS"):
            lines.append(f"  Trailing EPS: {estimates['currentEPS']}")
        if estimates.get("forwardEPS"):
            lines.append(f"  Forward EPS: {estimates['forwardEPS']}")
        eg = estimates.get("earningsGrowth")
        if eg:
            lines.append(f"  Earnings Growth: {float(eg) * 100:.1f}%")
        rg = estimates.get("revenueGrowth")
        if rg:
            lines.append(f"  Revenue Growth: {float(rg) * 100:.1f}%")
        peg = estimates.get("pegRatio")
        if peg:
            lines.append(f"  PEG Ratio: {peg:.2f}")
        if estimates.get("targetMeanPrice"):
            lines.append(f"  Analyst Target Mean: ${estimates['targetMeanPrice']}")
        if estimates.get("numberOfAnalystOpinions"):
            lines.append(f"  Analyst Opinions: {estimates['numberOfAnalystOpinions']}")
        if (
            estimates.get("recommendationKey")
            and estimates["recommendationKey"] != "N/A"
        ):
            lines.append(f"  Yahoo Recommendation: {estimates['recommendationKey']}")

    # --- Cash Flow (Tiingo API) ---
    cash_flow = data.get("cash_flow_summary", {})
    if cash_flow and isinstance(cash_flow, dict):
        lines.append("\nCash Flow Summary:")
        ocf = cash_flow.get("operatingCashFlow")
        if ocf:
            lines.append(f"  Operating Cash Flow: ${ocf:,.0f}")
        fcf = cash_flow.get("freeCash Flow")
        if fcf:
            lines.append(f"  Free Cash Flow: ${fcf:,.0f}")
        capex = cash_flow.get("capitalExpenditure")
        if capex:
            lines.append(f"  Capital Expenditure: ${capex:,.0f}")

    # --- Balance Sheet (Tiingo API) ---
    balance = data.get("balance_sheet", {})
    if balance and isinstance(balance, dict):
        lines.append("\nBalance Sheet Summary:")
        ta = balance.get("totalAssets")
        if ta:
            lines.append(f"  Total Assets: ${ta:,.0f}")
        te = balance.get("totalEquity")
        if te:
            lines.append(f"  Total Equity: ${te:,.0f}")
        td = balance.get("totalDebt")
        if td:
            lines.append(f"  Total Debt: ${td:,.0f}")
        cash = balance.get("cash")
        if cash:
            lines.append(f"  Cash & Equivalents: ${cash:,.0f}")

    # --- External News ---
    news_articles = data.get("external_news", [])
    if news_articles:
        lines.append("\nRecent News Articles:")
        for article in news_articles[:3]:  # Limit to top 3 news articles for brevity
            title = article.get("title", "No Title")
            source = article.get("source", "Unknown Source")
            published = article.get("published_date", "No Date")
            lines.append(f"  - {title} (Source: {source}, Published: {published})")

    return "\n".join(lines)


def _sanitize_scores(parsed: dict, symbol: str) -> dict:
    """Asegura que todos los puntajes sean int, no str. Fallback a 0."""
    parsed["symbol"] = parsed.get("symbol", symbol)

    scores = parsed.get("scores", {})
    for key in ("C", "A", "N", "S", "L", "I", "M"):
        try:
            scores[key] = max(0, min(10, int(scores.get(key, 0) or 0)))
        except (ValueError, TypeError):
            scores[key] = 0
    parsed["scores"] = scores

    try:
        parsed["total"] = max(0, min(70, int(parsed.get("total", 0) or 0)))
    except (ValueError, TypeError):
        parsed["total"] = sum(scores.values())

    if "justification" not in parsed:
        parsed["justification"] = ""

    return parsed


def _parse_score_response(raw: str, symbol: str) -> dict:
    """Extrae el JSON de la respuesta del LLM."""
    import json

    # Intentar parsear directamente
    try:
        return _sanitize_scores(json.loads(raw), symbol)
    except json.JSONDecodeError:
        pass

    # Buscar JSON dentro de la respuesta (entre { y })
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start != -1 and end > start:
        try:
            return _sanitize_scores(json.loads(raw[start:end]), symbol)
        except json.JSONDecodeError:
            pass

    # Fallback
    return {
        "symbol": symbol,
        "scores": {},
        "total": 0,
        "justification": f"No se pudo parsear la respuesta del modelo: {raw[:200]}",
    }
