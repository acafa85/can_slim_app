"""Generador de informes PDF profesionales con fpdf2 - Estilo WarrenAI."""

import io
from datetime import datetime

from fpdf import FPDF


def _safe_text(text: str) -> str:
    """Reemplaza caracteres Unicode no soportados por Helvetica."""
    replacements = {
        "\u2014": "-",   # em-dash
        "\u2013": "-",   # en-dash
        "\u2018": "'",   # left single quote
        "\u2019": "'",   # right single quote
        "\u201c": '"',   # left double quote
        "\u201d": '"',   # right double quote
        "\u2026": "...", # ellipsis
        "\u00e9": "e",   # e acute
        "\u00e1": "a",   # a acute
        "\u00ed": "i",   # i acute
        "\u00f3": "o",   # o acute
        "\u00fa": "u",   # u acute
        "\u00f1": "n",   # n tilde
        "\u00c9": "E",   # E acute
        "\u00c1": "A",   # A acute
        "\u00cd": "I",   # I acute
        "\u00d3": "O",   # O acute
        "\u00da": "U",   # U acute
        "\u00d1": "N",   # N tilde
        "\u00fc": "u",   # u diaeresis
        "\u00bf": "?",   # inverted question mark
        "\u00a1": "!",   # inverted exclamation
        "\u2022": "-",   # bullet
        "\u2192": "->",  # right arrow
        "\u2190": "<-",  # left arrow
        "\u2713": "[OK]", # check mark
        "\u2717": "[X]",  # cross mark
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")


CRITERIA = ["C", "A", "N", "S", "L", "I", "M"]
CRITERIA_NAMES = {
    "C": "Current Quarterly Earnings",
    "A": "Annual Earnings Growth",
    "N": "New Products / New Highs",
    "S": "Supply & Demand",
    "L": "Leader or Laggard",
    "I": "Institutional Sponsorship",
    "M": "Market Direction",
}
CRITERIA_DESC = {
    "C": "BPA trimestral vs mismo trimestre ano anterior (>25% ideal).",
    "A": "Crecimiento anual del BPA consistente y acelerado.",
    "N": "Nuevos productos, gerencia o maximos de precio.",
    "S": "Volumen creciente en subidas, Float reducido.",
    "L": "Relative Strength > 80. Lider de sector.",
    "I": "Aumento de participacion institucional.",
    "M": "Mercado general en tendencia alcista.",
}


def _map_score_to_recommendation(total: int) -> str:
    if total >= 60:
        return "Strong Buy"
    elif total >= 50:
        return "Buy"
    elif total >= 40:
        return "Hold"
    elif total >= 30:
        return "Underperform"
    return "Sell"


def _format_market_cap(mcap) -> str:
    try:
        mcap = float(mcap or 0)
    except (ValueError, TypeError):
        return "N/A"
    if mcap >= 1e12:
        return f"${mcap / 1e12:.1f}T"
    elif mcap >= 1e9:
        return f"${mcap / 1e9:.1f}B"
    elif mcap >= 1e6:
        return f"${mcap / 1e6:.0f}M"
    return f"${mcap:,.0f}"


def _get_enriched(stock: dict) -> dict:
    return stock.get("enriched", stock)


def _get_company_name(stock: dict) -> str:
    e = _get_enriched(stock)
    return _safe_text(e.get("name", e.get("companyName", stock.get("symbol", "?"))))


class CANSLIMReport(FPDF):
    """PDF con headers/footers profesionales estilo WarrenAI."""

    BLUE = (33, 150, 243)
    DARK_BLUE = (21, 101, 192)
    DARK = (33, 33, 33)
    GRAY = (120, 120, 120)
    LIGHT_BG = (245, 245, 245)
    WHITE = (255, 255, 255)
    GREEN = (76, 175, 80)
    AMBER = (255, 152, 0)
    RED = (244, 67, 54)

    def __init__(self, mode: str = "free"):
        super().__init__()
        self.mode = mode

    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(*self.GRAY)
        title = "CAN SLIM Pro - Informe Premium" if self.mode == "premium" else "CAN SLIM Pro - Informe de Analisis"
        self.cell(0, 8, _safe_text(title), align="L")
        self.cell(0, 8, datetime.now().strftime("%Y-%m-%d"), align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*self.BLUE)
        self.set_line_width(0.8)
        self.line(10, self.get_y(), self.w - 10, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*self.GRAY)
        self.cell(0, 10, f"Pagina {self.page_no()}/{{nb}}", align="C")


def generate_pdf_report(
    ranked_top10: list[dict],
    price_chart_images: dict[str, bytes] | None = None,
    prediction_chart_images: dict[str, bytes] | None = None,
    predictions_dict: dict | None = None,
    summary_chart_images: dict[str, bytes] | None = None,
    technical_chart_images: dict[str, bytes] | None = None,
    mode: str = "free",
) -> bytes:
    """Genera un informe PDF profesional estilo WarrenAI."""
    pdf = CANSLIMReport(mode=mode)
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    # ── Portada ──────────────────────────────────────────────
    _render_cover_page(pdf, ranked_top10, mode)

    # ── Resumen Ejecutivo con tabla WarrenAI ─────────────────
    _render_summary_page(pdf, ranked_top10, mode)

    # ── Pagina de Graficos Resumen ──────────────────────────
    if summary_chart_images:
        _render_charts_page(pdf, summary_chart_images)

    # ── Desglose CAN SLIM ────────────────────────────────────
    _render_canslim_breakdown_page(pdf, ranked_top10, mode)

    # ── Paginas individuales por accion ──────────────────────
    for rank, stock in enumerate(ranked_top10[:10], 1):
        _render_stock_page(
            pdf, stock, rank,
            price_chart_images=price_chart_images,
            prediction_chart_images=prediction_chart_images,
            predictions_dict=predictions_dict,
            technical_chart_images=technical_chart_images,
            mode=mode,
        )

    # ── Disclaimer ──────────────────────────────────────────
    _render_disclaimer_page(pdf)

    return bytes(pdf.output())


def _render_cover_page(pdf: CANSLIMReport, ranked: list[dict], mode: str) -> None:
    """Portada profesional."""
    pdf.add_page()
    pdf.ln(30)

    # Titulo grande
    pdf.set_font("Helvetica", "B", 36)
    pdf.set_text_color(*CANSLIMReport.BLUE)
    pdf.cell(0, 18, "CAN SLIM", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 22)
    pdf.set_text_color(*CANSLIMReport.DARK)
    subtitle = "Informe Premium de Analisis" if mode == "premium" else "Informe de Analisis de Acciones"
    pdf.cell(0, 14, _safe_text(subtitle), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # Fecha
    pdf.set_font("Helvetica", "", 12)
    pdf.set_text_color(*CANSLIMReport.GRAY)
    pdf.cell(0, 8, datetime.now().strftime("Generado el %d/%m/%Y a las %H:%M"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(15)

    # Stats resumen en caja
    top = ranked[:10]
    if top:
        avg_score = sum(int(s.get("total", 0) or 0) for s in top) / len(top)
        best = top[0]

        pdf.set_fill_color(*CANSLIMReport.LIGHT_BG)
        pdf.set_draw_color(*CANSLIMReport.BLUE)
        x_start = 30
        box_w = pdf.w - 60
        box_h = 35
        pdf.rect(x_start, pdf.get_y(), box_w, box_h, style="DF")

        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
        y_pos = pdf.get_y() + 5
        col_w = box_w / 3

        pdf.set_xy(x_start, y_pos)
        pdf.cell(col_w, 6, "Acciones Analizadas", align="C")
        pdf.cell(col_w, 6, "Score Promedio Top 10", align="C")
        pdf.cell(col_w, 6, "Mejor Accion", align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(*CANSLIMReport.BLUE)
        pdf.set_x(x_start)
        pdf.cell(col_w, 12, str(len(ranked)), align="C")
        pdf.cell(col_w, 12, f"{avg_score:.1f}/70", align="C")
        best_sym = best.get("symbol", "N/A")
        best_total = int(best.get("total", 0) or 0)
        pdf.cell(col_w, 12, f"{best_sym} ({best_total}/70)", align="C")

        pdf.set_y(pdf.get_y() + box_h - 10)

    pdf.ln(15)

    # Descripcion metodologia
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*CANSLIMReport.DARK)
    pdf.multi_cell(0, 6, _safe_text(
        "Este informe presenta el analisis de acciones usando la metodologia CAN SLIM "
        "de William O'Neil. Cada accion se evalua en 7 criterios (C, A, N, S, L, I, M) "
        "con puntajes de 0-10, para un maximo de 70 puntos. Se incluyen graficos de "
        "scores, mapa de calor comparativo, predicciones de tendencia a 30 dias, "
        "y recomendaciones basadas en el puntaje total."
    ))


def _render_summary_page(pdf: CANSLIMReport, ranked: list[dict], mode: str) -> None:
    """Tabla resumen estilo WarrenAI."""
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*CANSLIMReport.BLUE)
    title = "Top 10 CAN SLIM Premium" if mode == "premium" else "Top 10 CAN SLIM Screener"
    pdf.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Definir columnas segun modo
    if mode == "premium":
        col_widths = [8, 16, 32, 10, 10, 10, 10, 10, 10, 10, 12, 20, 22]
        headers = ["#", "Ticker", "Empresa", "C", "A", "N", "S", "L", "I", "M", "Total", "Reco.", "WarrenAI Take"]
    else:
        col_widths = [8, 18, 38, 12, 12, 12, 12, 12, 12, 12, 14, 18]
        headers = ["#", "Ticker", "Empresa", "C", "A", "N", "S", "L", "I", "M", "Total", "Reco."]

    # Header row
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_fill_color(*CANSLIMReport.BLUE)
    pdf.set_text_color(*CANSLIMReport.WHITE)
    for i, h in enumerate(headers):
        pdf.cell(col_widths[i], 7, h, border=1, fill=True, align="C")
    pdf.ln()

    # Data rows
    pdf.set_font("Helvetica", "", 6.5)
    for rank, stock in enumerate(ranked[:10], 1):
        scores = stock.get("scores", {})
        total = int(stock.get("total", 0) or 0)
        reco = _map_score_to_recommendation(total)
        name = _get_company_name(stock)[:20]

        fill = rank % 2 == 0
        if fill:
            pdf.set_fill_color(*CANSLIMReport.LIGHT_BG)

        # Color de texto para recomendacion
        pdf.set_text_color(*CANSLIMReport.DARK)

        if mode == "premium":
            justification = _safe_text(stock.get("justification", "")[:20])
            row_data = [
                str(rank), stock.get("symbol", "?"), name,
                *[str(int(scores.get(c, 0) or 0)) for c in CRITERIA],
                str(total), reco, justification,
            ]
        else:
            row_data = [
                str(rank), stock.get("symbol", "?"), name,
                *[str(int(scores.get(c, 0) or 0)) for c in CRITERIA],
                str(total), reco,
            ]

        for i, val in enumerate(row_data):
            align = "L" if i in (2, len(row_data) - 1) else "C"

            # Colorear celda de recomendacion
            if headers[i] == "Reco.":
                if reco == "Strong Buy":
                    pdf.set_text_color(*CANSLIMReport.GREEN)
                elif reco in ("Hold", "Underperform"):
                    pdf.set_text_color(*CANSLIMReport.AMBER)
                elif reco == "Sell":
                    pdf.set_text_color(*CANSLIMReport.RED)
                pdf.set_font("Helvetica", "B", 6.5)
                pdf.cell(col_widths[i], 6, val, border=1, fill=fill, align=align)
                pdf.set_font("Helvetica", "", 6.5)
                pdf.set_text_color(*CANSLIMReport.DARK)
            else:
                pdf.cell(col_widths[i], 6, val, border=1, fill=fill, align=align)
        pdf.ln()

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*CANSLIMReport.GRAY)
    pdf.multi_cell(0, 5, _safe_text(
        "Nota: La recomendacion se deriva del puntaje total CAN SLIM. "
        "Strong Buy (60-70), Buy (50-59), Hold (40-49), Underperform (30-39), Sell (<30)."
    ))


def _render_charts_page(pdf: CANSLIMReport, summary_chart_images: dict[str, bytes]) -> None:
    """Pagina de graficos resumen."""
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*CANSLIMReport.BLUE)
    pdf.cell(0, 10, "Graficos Clave: Score, Perfil y Criterios", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    available_width = pdf.w - pdf.l_margin - pdf.r_margin

    # Radar chart
    if "radar" in summary_chart_images:
        _embed_image(pdf, summary_chart_images["radar"], "Perfil CAN SLIM - Top 3")

    # Comparison bar
    if "comparison" in summary_chart_images:
        if pdf.get_y() > 180:
            pdf.add_page()
        _embed_image(pdf, summary_chart_images["comparison"], "Ranking por Puntaje Total")

    # Heatmap
    if "heatmap" in summary_chart_images:
        if pdf.get_y() > 160:
            pdf.add_page()
        _embed_image(pdf, summary_chart_images["heatmap"], "Mapa de Calor - Criterios CAN SLIM")


def _render_canslim_breakdown_page(pdf: CANSLIMReport, ranked: list[dict], mode: str) -> None:
    """Pagina de desglose CAN SLIM por criterio."""
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*CANSLIMReport.BLUE)
    pdf.cell(0, 10, "Claves CAN SLIM: Desglose por Criterio", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    top = ranked[:10]

    for criterion in CRITERIA:
        scores_for_c = [(s, int(s.get("scores", {}).get(criterion, 0) or 0)) for s in top]
        avg = sum(v for _, v in scores_for_c) / max(len(scores_for_c), 1)
        best_stock, best_val = max(scores_for_c, key=lambda x: x[1])
        best_sym = best_stock.get("symbol", "?")

        full_name = CRITERIA_NAMES[criterion]
        desc = CRITERIA_DESC[criterion]

        # Titulo del criterio
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
        pdf.cell(0, 7, _safe_text(f"{criterion} - {full_name}"), new_x="LMARGIN", new_y="NEXT")

        # Stats
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*CANSLIMReport.DARK)
        pdf.cell(0, 5, _safe_text(f"Promedio: {avg:.1f}/10 | Lider: {best_sym} ({best_val}/10)"), new_x="LMARGIN", new_y="NEXT")

        # Descripcion
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*CANSLIMReport.GRAY)
        pdf.cell(0, 5, _safe_text(desc), new_x="LMARGIN", new_y="NEXT")

        # Debilidades en modo premium
        if mode == "premium":
            weak_stocks = [s for s, v in scores_for_c if v <= 3]
            if weak_stocks:
                weak_names = ", ".join(s.get("symbol", "?") for s in weak_stocks[:3])
                pdf.set_font("Helvetica", "", 8)
                pdf.set_text_color(*CANSLIMReport.RED)
                pdf.cell(0, 5, _safe_text(f"Debilidad: {weak_names}"), new_x="LMARGIN", new_y="NEXT")

        pdf.ln(3)

    # Consejo WarrenAI
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
    pdf.cell(0, 8, "Consejo WarrenAI", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*CANSLIMReport.DARK)
    pdf.multi_cell(0, 5, _safe_text(
        "Vigila patrones de consolidacion, rupturas en maximos y volumen creciente, "
        "claves para confirmar entradas ideales segun CAN SLIM. "
        "La gestion de riesgo y disciplina de salida son igual de importantes que la seleccion. "
        "Define stops y objetivos antes de entrar."
    ))


def _render_stock_page(
    pdf: CANSLIMReport,
    stock: dict,
    rank: int,
    price_chart_images: dict[str, bytes] | None = None,
    prediction_chart_images: dict[str, bytes] | None = None,
    predictions_dict: dict | None = None,
    technical_chart_images: dict[str, bytes] | None = None,
    mode: str = "free",
) -> None:
    """Pagina individual por accion con datos enriquecidos."""
    pdf.add_page()
    symbol = stock.get("symbol", "?")
    scores = stock.get("scores", {})
    total = int(stock.get("total", 0) or 0)
    justification = _safe_text(stock.get("justification", "Sin justificacion."))
    e = _get_enriched(stock)
    reco = _map_score_to_recommendation(total)

    # Titulo con nombre de empresa
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*CANSLIMReport.BLUE)
    company = _get_company_name(stock)
    pdf.cell(0, 10, f"#{rank}  {symbol}", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 12)
    pdf.set_text_color(*CANSLIMReport.DARK)
    pdf.cell(0, 7, company, new_x="LMARGIN", new_y="NEXT")

    # Score y recomendacion
    pdf.set_font("Helvetica", "B", 12)
    reco_color = CANSLIMReport.GREEN if "Buy" in reco else CANSLIMReport.AMBER if reco == "Hold" else CANSLIMReport.RED
    pdf.set_text_color(*reco_color)
    pdf.cell(0, 8, f"Puntaje: {total}/70 - {reco}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Datos financieros enriquecidos
    price = e.get("price", 0)
    mcap = e.get("marketCap", 0)
    pe = e.get("pe", 0)
    y_low = e.get("yearLow", 0)
    y_high = e.get("yearHigh", 0)

    if price or mcap or pe:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
        pdf.cell(0, 6, "Datos Financieros:", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*CANSLIMReport.DARK)
        metrics = []
        if price:
            metrics.append(f"Precio: ${float(price):,.2f}")
        if mcap:
            metrics.append(f"Market Cap: {_format_market_cap(mcap)}")
        if pe:
            metrics.append(f"P/E: {float(pe):.1f}")
        if y_low and y_high:
            metrics.append(f"Rango 52s: ${float(y_low):,.2f} - ${float(y_high):,.2f}")

        pdf.cell(0, 5, _safe_text("  |  ".join(metrics)), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # Ratios financieros
    ratios = e.get("financial_ratios", [])
    if ratios and isinstance(ratios, list) and ratios:
        latest_ratio = ratios[0] if isinstance(ratios[0], dict) else {}
        if latest_ratio:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
            pdf.cell(0, 6, "Ratios Financieros:", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*CANSLIMReport.DARK)
            ratio_parts = []
            for key, label in [
                ("returnOnEquity", "ROE"),
                ("debtEquityRatio", "D/E"),
                ("currentRatio", "Current"),
                ("grossProfitMargin", "Gross Mgn"),
                ("netProfitMargin", "Net Mgn"),
            ]:
                val = latest_ratio.get(key)
                if val is not None:
                    try:
                        ratio_parts.append(f"{label}: {float(val):.2f}")
                    except (ValueError, TypeError):
                        pass
            if ratio_parts:
                pdf.cell(0, 5, _safe_text("  |  ".join(ratio_parts)), new_x="LMARGIN", new_y="NEXT")
                pdf.ln(1)

    # Crecimiento de ganancias + holders
    computed_growth = e.get("computed_eps_growth")
    holders = e.get("institutional_holders", [])
    growth_parts = []
    if computed_growth is not None:
        growth_parts.append(f"EPS Growth (YoY Q): {computed_growth:+.1f}%")
    if holders and isinstance(holders, list):
        growth_parts.append(f"Institutional Holders: {len(holders)}")
    if growth_parts:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
        pdf.cell(0, 6, "Fundamentales:", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8)
        color = CANSLIMReport.GREEN if (computed_growth or 0) > 25 else CANSLIMReport.DARK
        pdf.set_text_color(*color)
        pdf.cell(0, 5, _safe_text("  |  ".join(growth_parts)), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*CANSLIMReport.DARK)
        pdf.ln(2)

    # Tabla de scores individual
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(*CANSLIMReport.BLUE)
    pdf.set_text_color(*CANSLIMReport.WHITE)
    for c in CRITERIA:
        pdf.cell(22, 7, c, border=1, fill=True, align="C")
    pdf.cell(22, 7, "Total", border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*CANSLIMReport.DARK)
    for c in CRITERIA:
        val = int(scores.get(c, 0) or 0)
        # Color por valor
        if val >= 7:
            pdf.set_fill_color(200, 230, 200)
        elif val >= 4:
            pdf.set_fill_color(255, 240, 200)
        else:
            pdf.set_fill_color(255, 210, 210)
        pdf.cell(22, 7, str(val), border=1, align="C", fill=True)
    pdf.set_fill_color(*CANSLIMReport.LIGHT_BG)
    pdf.cell(22, 7, str(total), border=1, align="C", fill=True)
    pdf.ln(8)

    # Justificacion
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
    pdf.cell(0, 6, "WarrenAI Take:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*CANSLIMReport.DARK)
    pdf.multi_cell(0, 5, justification)
    pdf.ln(3)

    # Grafico de precios
    if price_chart_images and symbol in price_chart_images:
        _embed_image(pdf, price_chart_images[symbol], "Grafico de Precios")

    # Grafico de analisis tecnico (ambos modos)
    if technical_chart_images and symbol in technical_chart_images:
        if pdf.get_y() > 140:
            pdf.add_page()
        ta_title = (
            "Analisis Tecnico Completo (SMA/EMA/RSI/MACD/Bollinger)"
            if mode == "premium"
            else "Analisis Tecnico (SMA 20/50 + Volumen)"
        )
        _embed_image(pdf, technical_chart_images[symbol], ta_title)

    # Grafico de prediccion
    if prediction_chart_images and symbol in prediction_chart_images:
        if pdf.get_y() > 200:
            pdf.add_page()
        pred_title = "Prediccion de Precio - 1 Ano (Min/Avg/Max)" if mode == "premium" else "Prediccion de Precio - 30 Dias"
        _embed_image(pdf, prediction_chart_images[symbol], pred_title)

    # Metricas de prediccion
    if predictions_dict and symbol in predictions_dict:
        pred = predictions_dict[symbol]
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
        pdf.cell(0, 6, "Metricas de Prediccion:", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*CANSLIMReport.DARK)
        pct = pred.get("predicted_pct_change", 0)
        pdf.cell(0, 5, _safe_text(f"  Cambio estimado: {pct:+.1f}%"), new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 5, _safe_text(f"  Tendencia: {pred.get('trend', 'N/A')}"), new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 5, _safe_text(f"  Confianza: {pred.get('confidence', 'N/A')}"), new_x="LMARGIN", new_y="NEXT")

        # Tabla de escenarios (prediccion extendida - premium)
        scenarios = pred.get("scenarios", {})
        if mode == "premium" and scenarios:
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
            pdf.cell(0, 6, "Escenarios de Prediccion (1 ano):", new_x="LMARGIN", new_y="NEXT")

            # Header
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_fill_color(*CANSLIMReport.BLUE)
            pdf.set_text_color(*CANSLIMReport.WHITE)
            col_w = 57
            for label in ["Pesimista", "Esperado", "Optimista"]:
                pdf.cell(col_w, 6, label, border=1, fill=True, align="C")
            pdf.ln()

            # Values
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*CANSLIMReport.DARK)
            for key in ["pessimistic", "expected", "optimistic"]:
                s = scenarios.get(key, {})
                fp = s.get("final_price", 0)
                pc = s.get("pct_change", 0)
                pdf.cell(col_w, 6, f"${fp:,.2f} ({pc:+.1f}%)", border=1, align="C")
            pdf.ln(4)

        # Senales tecnicas
        signals = pred.get("signals", [])
        if signals:
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*CANSLIMReport.DARK_BLUE)
            pdf.cell(0, 5, "Senales Tecnicas:", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*CANSLIMReport.DARK)
            for sig in signals[:5]:
                pdf.cell(0, 4, _safe_text(f"  - {sig}"), new_x="LMARGIN", new_y="NEXT")


def _render_disclaimer_page(pdf: CANSLIMReport) -> None:
    """Pagina de disclaimer final."""
    pdf.add_page()
    pdf.ln(20)

    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(*CANSLIMReport.DARK)
    pdf.cell(0, 10, "Aviso Legal", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    pdf.set_draw_color(*CANSLIMReport.BLUE)
    pdf.set_line_width(0.3)
    pdf.line(30, pdf.get_y(), pdf.w - 30, pdf.get_y())
    pdf.ln(8)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*CANSLIMReport.GRAY)
    pdf.multi_cell(0, 6, _safe_text(
        "Este informe es generado automaticamente con fines exclusivamente informativos "
        "y educativos. No constituye asesoramiento de inversion, recomendacion de compra "
        "o venta de valores, ni oferta o solicitud de transacciones financieras.\n\n"
        "Los puntajes CAN SLIM son calculados mediante modelos de inteligencia artificial "
        "y datos de mercado disponibles publicamente. Los resultados pueden contener "
        "inexactitudes y no garantizan rendimientos futuros.\n\n"
        "Realiza tu propia investigacion y consulta con un asesor financiero profesional "
        "antes de tomar cualquier decision de inversion. El uso de este informe es "
        "bajo tu propio riesgo.\n\n"
        "Las predicciones de precio son estimaciones estadisticas basadas en datos "
        "historicos y no deben interpretarse como garantias de rendimiento futuro."
    ))

    pdf.ln(10)
    pdf.set_draw_color(*CANSLIMReport.BLUE)
    pdf.line(30, pdf.get_y(), pdf.w - 30, pdf.get_y())
    pdf.ln(8)

    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(*CANSLIMReport.BLUE)
    pdf.cell(0, 6, "Generado con CAN SLIM Screener | Motor: Ollama + Yahoo Finance", align="C")


def _embed_image(pdf: FPDF, image_bytes: bytes, title: str) -> None:
    """Inserta una imagen PNG en el PDF desde bytes."""
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(33, 33, 33)
    pdf.cell(0, 6, _safe_text(title), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    img_stream = io.BytesIO(image_bytes)
    img_stream.name = "chart.png"
    available_width = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.image(img_stream, w=available_width)
    pdf.ln(4)
