"""
Informe Maestro - Generador de PDF profesional estilo Goldman Sachs / JP Morgan.
15 secciones: Portada, Resumen Ejecutivo, CAN SLIM, Fundamentales, DCF,
Riesgo, Salud, Buffett, Forense, Earnings, Social Sentiment, Institutional Flow,
Tecnico, Prediccion, FODA, Veredicto, Disclaimer.
"""

import io
from datetime import datetime
from fpdf import FPDF
from src.ui.pdf_report import _safe_text

# ── Color palette ────────────────────────────────────────────────────
NAVY = (12, 35, 64)
NAVY_LIGHT = (20, 50, 90)
GOLD = (186, 155, 71)
DARK = (33, 33, 33)
GRAY = (120, 120, 120)
LIGHT_BG = (245, 245, 250)
WHITE = (255, 255, 255)
GREEN = (39, 119, 63)
GREEN_LIGHT = (232, 245, 233)
RED = (183, 28, 28)
RED_LIGHT = (255, 235, 238)
AMBER = (230, 140, 20)
AMBER_LIGHT = (255, 243, 224)
BLUE = (33, 100, 180)
BLUE_LIGHT = (227, 242, 253)


class MasterReport(FPDF):
    """Professional multi-section PDF report."""

    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=25)
        self._company = ""
        self._symbol = ""

    def header(self):
        if self.page_no() == 1:
            return  # Cover page has no header
        self.set_fill_color(*NAVY)
        self.rect(0, 0, 210, 12, style="F")
        self.set_font("Helvetica", "B", 7)
        self.set_text_color(*WHITE)
        self.set_xy(10, 3)
        self.cell(100, 6, _safe_text(f"INFORME MAESTRO  |  {self._symbol}"), align="L")
        self.set_xy(110, 3)
        self.cell(90, 6, _safe_text(datetime.now().strftime("%d/%m/%Y")), align="R")
        self.set_y(16)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*GRAY)
        self.cell(0, 5, _safe_text(f"Pagina {self.page_no()}/{{nb}}"), align="C")
        self.set_y(-10)
        self.set_font("Helvetica", "I", 6)
        self.cell(0, 5, _safe_text("CONFIDENCIAL - Solo para uso del destinatario"), align="C")


# ── Helpers ──────────────────────────────────────────────────────────

def _s(text) -> str:
    """Shortcut for _safe_text with None handling."""
    if text is None:
        return "N/A"
    return _safe_text(str(text))


def _fmt_num(val, prefix="$", decimals=2):
    """Format a number with optional prefix."""
    try:
        v = float(val)
        if abs(v) >= 1e12:
            return f"{prefix}{v/1e12:,.{decimals}f}T"
        if abs(v) >= 1e9:
            return f"{prefix}{v/1e9:,.{decimals}f}B"
        if abs(v) >= 1e6:
            return f"{prefix}{v/1e6:,.{decimals}f}M"
        return f"{prefix}{v:,.{decimals}f}"
    except (TypeError, ValueError):
        return "N/A"


def _section_title(pdf, title, icon=""):
    """Render a section title with navy underline."""
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 10, _s(f"{icon} {title}" if icon else title), new_x="LMARGIN", new_y="NEXT")
    # Navy underline
    y = pdf.get_y()
    pdf.set_draw_color(*NAVY)
    pdf.set_line_width(0.8)
    pdf.line(10, y, 200, y)
    pdf.ln(4)


def _subsection(pdf, title):
    """Render a subsection title."""
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*NAVY_LIGHT)
    pdf.cell(0, 7, _s(title), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def _render_table(pdf, headers, rows, col_widths, header_color=NAVY):
    """Render a professional table with alternating row colors and word wrap."""
    available = pdf.w - pdf.l_margin - pdf.r_margin
    total_w = sum(col_widths)
    if total_w > available:
        scale = available / total_w
        col_widths = [w * scale for w in col_widths]

    # Header
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.set_fill_color(*header_color)
    pdf.set_text_color(*WHITE)
    for i, h in enumerate(headers):
        pdf.cell(col_widths[i], 7, _s(h), border=1, fill=True, align="C")
    pdf.ln()

    # Data rows with multi-line support
    pdf.set_font("Helvetica", "", 7)
    for row_idx, row in enumerate(rows):
        if pdf.get_y() > 265:
            pdf.add_page()
        
        fill = row_idx % 2 == 0
        if fill:
            pdf.set_fill_color(*LIGHT_BG)
        pdf.set_text_color(*DARK)
        
        # Calculate row height based on content
        max_lines = 1
        for i, val in enumerate(row):
            text = _s(str(val))
            # Estimate lines needed (rough calculation)
            chars_per_line = int(col_widths[i] / 1.8)  # Approximate chars that fit
            if chars_per_line > 0:
                lines_needed = max(1, len(text) // chars_per_line + (1 if len(text) % chars_per_line else 0))
                max_lines = max(max_lines, lines_needed)
        
        row_height = max(6, min(max_lines * 4, 18))  # Min 6, max 18
        
        # Render cells with multi_cell for long text
        x_start = pdf.get_x()
        y_start = pdf.get_y()
        
        for i, val in enumerate(row):
            text = _s(str(val))
            x_pos = x_start + sum(col_widths[:i])
            
            # Draw border
            pdf.rect(x_pos, y_start, col_widths[i], row_height, style="D")
            
            # Fill background
            if fill:
                pdf.set_fill_color(*LIGHT_BG)
                pdf.rect(x_pos, y_start, col_widths[i], row_height, style="F")
            
            # Add text with word wrap
            pdf.set_xy(x_pos + 1, y_start + 1)
            pdf.set_font("Helvetica", "", 6.5)

            # Truncate proportional to column width (~1.4 pts per char at 6.5pt font)
            max_chars = max(20, int(col_widths[i] / 1.4))
            if len(text) > max_chars:
                text = text[:max_chars - 3] + "..."

            # Center align for short text, left for long
            if len(text) < 15:
                pdf.cell(col_widths[i] - 2, row_height - 2, text, align="C")
            else:
                # Use multi_cell for long text
                old_y = pdf.get_y()
                pdf.multi_cell(col_widths[i] - 2, 3.5, text, align="L")
                pdf.set_y(old_y)
        
        pdf.set_xy(x_start, y_start + row_height)
        pdf.ln(0)


def _metric_box(pdf, x, y, w, h, label, value, color=NAVY):
    """Render a Goldman-style metric box with word wrap support."""
    # Header bar
    pdf.set_fill_color(*color)
    pdf.rect(x, y, w, 8, style="F")
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", 6.5)
    pdf.set_text_color(*WHITE)
    
    # Truncate label if too long
    label_text = _s(label)
    if len(label_text) > 20:
        label_text = label_text[:17] + "..."
    pdf.cell(w, 8, label_text, align="C")
    
    # Value area
    pdf.set_fill_color(*LIGHT_BG)
    pdf.rect(x, y + 8, w, h - 8, style="DF")
    pdf.set_xy(x, y + 8)
    
    # Handle long values
    value_text = _s(str(value))
    
    # Adjust font size based on value length
    if len(value_text) > 15:
        pdf.set_font("Helvetica", "B", 8)
    elif len(value_text) > 10:
        pdf.set_font("Helvetica", "B", 9)
    else:
        pdf.set_font("Helvetica", "B", 11)
    
    pdf.set_text_color(*DARK)
    
    # Truncate if still too long
    if len(value_text) > 25:
        value_text = value_text[:22] + "..."
    
    # Use multi_cell for very long values
    if len(value_text) > 15:
        pdf.set_xy(x + 1, y + 9)
        pdf.multi_cell(w - 2, 4, value_text, align="C")
    else:
        pdf.cell(w, h - 8, value_text, align="C")


def _embed_image(pdf, image_bytes, title=""):
    """Embed a PNG image in the PDF."""
    if not image_bytes:
        return
    if pdf.get_y() > 180:
        pdf.add_page()
    img_stream = io.BytesIO(image_bytes)
    img_stream.name = "chart.png"
    available_width = pdf.w - pdf.l_margin - pdf.r_margin
    if title:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*DARK)
        pdf.cell(0, 6, _s(title), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    pdf.image(img_stream, w=available_width)
    pdf.ln(4)


def _rec_color(rec: str):
    """Return color based on recommendation."""
    rec_upper = (rec or "").upper()
    if "COMPRA" in rec_upper or "BUY" in rec_upper:
        return GREEN
    if "VENTA" in rec_upper or "SELL" in rec_upper:
        return RED
    return AMBER


def _score_color(val, good_thresh=7, bad_thresh=4):
    """Return color for a score value."""
    try:
        v = float(val)
        if v >= good_thresh:
            return GREEN
        if v >= bad_thresh:
            return AMBER
        return RED
    except (TypeError, ValueError):
        return GRAY


# ── Section renderers ────────────────────────────────────────────────

def _render_cover(pdf, data):
    """Page 1: Professional cover page with enhanced design."""
    pdf.add_page()
    symbol = data.get("symbol", "")
    name = data.get("company_name", symbol)
    dp = data.get("data_pipeline") or {}
    verdict = data.get("verdict") or {}
    rec = verdict.get("recommendation", "N/A")
    conf = verdict.get("confidence", 0)

    # Navy background block with gradient effect (simulated with rectangles)
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, 120, style="F")
    
    # Lighter navy overlay for depth
    pdf.set_fill_color(20, 50, 90)
    pdf.rect(0, 0, 210, 60, style="F")

    # Gold accent lines (top and bottom)
    pdf.set_fill_color(*GOLD)
    pdf.rect(0, 0, 210, 2, style="F")
    pdf.rect(0, 120, 210, 3, style="F")

    # Title with shadow effect
    pdf.set_xy(10, 23)
    pdf.set_font("Helvetica", "B", 32)
    pdf.set_text_color(0, 0, 0)  # Shadow
    pdf.cell(190, 15, _s("INFORME MAESTRO"), align="C")
    
    pdf.set_xy(10, 22)
    pdf.set_text_color(*WHITE)
    pdf.cell(190, 15, _s("INFORME MAESTRO"), align="C")

    # Subtitle
    pdf.set_xy(10, 40)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*GOLD)
    pdf.cell(190, 6, _s("ANALISIS INTEGRAL DE INVERSION"), align="C")

    # Company name
    pdf.set_xy(10, 52)
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(*WHITE)
    pdf.cell(190, 12, _s(name), align="C")

    # Ticker with box
    pdf.set_xy(10, 68)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*GOLD)
    ticker_w = 60
    ticker_x = (210 - ticker_w) / 2
    # Draw border only (no fill, FPDF doesn't support transparency)
    pdf.set_draw_color(*GOLD)
    pdf.rect(ticker_x, 68, ticker_w, 12, style="D")
    pdf.cell(190, 10, _s(f"{symbol}"), align="C")

    # Recommendation badge with confidence
    rec_col = _rec_color(rec)
    pdf.set_fill_color(*rec_col)
    badge_w = 100
    badge_x = (210 - badge_w) / 2
    pdf.rect(badge_x, 88, badge_w, 18, style="F")
    pdf.set_xy(badge_x, 88)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(*WHITE)
    pdf.cell(badge_w, 9, _s(rec), align="C")
    
    # Confidence bar below recommendation
    pdf.set_xy(badge_x, 97)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(badge_w, 9, _s(f"Confianza: {conf}%"), align="C")

    # Price & date with icons
    pdf.set_xy(10, 110)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(220, 220, 230)
    price = dp.get("price", 0)
    pdf.cell(95, 8, _s(f"$ {price:,.2f}"), align="C")
    
    pdf.set_xy(105, 110)
    pdf.cell(95, 8, _s(datetime.now().strftime('%d %B %Y')), align="C")

    # Below navy block - Enhanced stats grid
    pdf.set_y(130)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*DARK)

    # Quick stats grid with better organization
    sector = dp.get("sector", "N/A")
    industry = dp.get("industry", "N/A")
    mcap = _fmt_num(dp.get("marketCap", 0))
    pe = dp.get("pe", "N/A")
    beta = dp.get("beta", "N/A")
    div_yield = dp.get("dividendYield", 0)
    
    # First row - Company info
    stats_row1 = [
        ("Sector", sector[:20]), 
        ("Industria", industry[:20]),
        ("Exchange", dp.get("exchange", "N/A")),
    ]
    
    # Second row - Valuation metrics
    stats_row2 = [
        ("Market Cap", mcap),
        ("P/E Ratio", str(pe)),
        ("Div. Yield", f"{div_yield*100:.2f}%" if div_yield else "N/A"),
    ]
    
    # Third row - Risk metrics
    stats_row3 = [
        ("Beta", str(beta)),
        ("52W High", f"${dp.get('yearHigh', 0):,.2f}"),
        ("52W Low", f"${dp.get('yearLow', 0):,.2f}"),
    ]

    col_w = 60
    x_start = 15
    y_start = pdf.get_y() + 3
    
    # Render all three rows
    for row_idx, stats_row in enumerate([stats_row1, stats_row2, stats_row3]):
        for col_idx, (label, val) in enumerate(stats_row):
            x = x_start + col_idx * (col_w + 5)
            y = y_start + row_idx * 22
            _metric_box(pdf, x, y, col_w, 20, label, val, NAVY)

    pdf.set_y(y_start + 70)

    # Methodology note with better formatting
    pdf.set_font("Helvetica", "I", 7.5)
    pdf.set_text_color(*GRAY)
    pdf.multi_cell(0, 3.5, _s(
        "Este informe integra motores de analisis avanzados: CAN SLIM, DCF Valuation, Risk Lab, "
        "Financial Health Check, Buffett Quality Screening, Earnings Intelligence, Forensic Analysis, "
        "Social Sentiment, Institutional Flow, Technical Analysis y Price Prediction. "
        "Generado con inteligencia artificial y datos 100% Tiingo API."
    ), align="C")

    # Footer branding with version
    pdf.set_y(-35)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 6, _s("CAN SLIM Pro"), align="C")
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 4, _s("Analisis Profesional de Acciones | v2.0"), align="C")


def _render_table_of_contents(pdf, data):
    """Page 2: Table of Contents."""
    pdf.add_page()
    _section_title(pdf, "TABLA DE CONTENIDOS")
    
    pdf.ln(5)
    
    # Define sections with page numbers (approximate)
    sections = [
        ("1", "Resumen Ejecutivo", "3"),
        ("2", "Perfil de la Empresa", "4"),
        ("3", "Analisis CAN SLIM", "5"),
        ("4", "Analisis Fundamental", "6"),
        ("5", "Valoracion DCF", "7"),
        ("6", "Perfil de Riesgo", "8"),
        ("7", "Salud Financiera", "9"),
        ("8", "Calidad Buffett", "10"),
        ("9", "Inteligencia Forense", "11"),
        ("10", "Inteligencia de Earnings", "12"),
        ("11", "Sentiment Redes Sociales y Noticias", "13"),
        ("12", "Flujo Institucional", "14"),
        ("13", "Analisis Tecnico", "15"),
        ("14", "Prediccion de Precios", "16"),
        ("15", "Analisis FODA", "17"),
        ("16", "Veredicto de Inversion", "18"),
        ("17", "Disclaimer Legal", "19"),
    ]
    
    # Render table of contents
    for num, title, page in sections:
        y = pdf.get_y()
        
        # Number
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*NAVY)
        pdf.set_xy(15, y)
        pdf.cell(10, 8, _s(num), align="L")
        
        # Title
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(*DARK)
        pdf.set_xy(28, y)
        pdf.cell(140, 8, _s(title), align="L")
        
        # Dotted line
        pdf.set_draw_color(*GRAY)
        pdf.set_line_width(0.1)
        for i in range(170, 185, 2):
            pdf.line(i, y + 6, i + 1, y + 6)
        
        # Page number
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*NAVY)
        pdf.set_xy(185, y)
        pdf.cell(10, 8, _s(page), align="R")
        
        pdf.ln(9)
    
    # Add summary box at bottom
    pdf.ln(10)
    pdf.set_fill_color(*LIGHT_BG)
    pdf.rect(15, pdf.get_y(), 180, 35, style="F")
    pdf.set_draw_color(*NAVY)
    pdf.rect(15, pdf.get_y(), 180, 35, style="D")
    
    pdf.set_xy(20, pdf.get_y() + 5)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 5, _s("Resumen del Informe"), new_x="LMARGIN", new_y="NEXT")
    
    pdf.set_xy(20, pdf.get_y())
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*DARK)
    
    verdict = data.get("verdict") or {}
    rec = verdict.get("recommendation", "N/A")
    conf = verdict.get("confidence", 0)
    target = verdict.get("price_target_12m", 0)
    
    summary_text = (
        f"Recomendacion: {rec} (Confianza: {conf}%) | "
        f"Precio Objetivo 12m: ${target:,.2f} | "
        f"Este informe contiene 17 secciones de analisis integral."
    )
    
    pdf.multi_cell(170, 4, _s(summary_text), align="L")


def _render_executive_summary(pdf, data):
    """Page 3: Executive summary with enhanced visual dashboard."""
    pdf.add_page()
    _section_title(pdf, "RESUMEN EJECUTIVO")

    dp = data.get("data_pipeline") or {}
    verdict = data.get("verdict") or {}
    canslim = data.get("canslim") or {}
    dcf = data.get("dcf") or {}
    risk = data.get("risk") or {}
    health = data.get("health") or {}

    # Investment Score Card (visual dashboard)
    pdf.set_fill_color(*LIGHT_BG)
    pdf.rect(10, pdf.get_y(), 190, 45, style="F")
    pdf.set_draw_color(*NAVY)
    pdf.set_line_width(0.5)
    pdf.rect(10, pdf.get_y(), 190, 45, style="D")
    
    y_card = pdf.get_y() + 3
    
    # Title of card
    pdf.set_xy(15, y_card)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 6, _s("INVESTMENT SCORECARD"), new_x="LMARGIN", new_y="NEXT")
    
    y_card += 10

    # Key metrics row with visual indicators
    metrics = [
        ("Precio", f"${dp.get('price', 0):,.2f}", NAVY),
        ("Market Cap", _fmt_num(dp.get('marketCap', 0)), NAVY),
        ("P/E", str(dp.get('pe', 'N/A')), NAVY),
        ("52W Range", f"${dp.get('yearLow', 0):,.0f}-${dp.get('yearHigh', 0):,.0f}", NAVY),
    ]
    box_w = 44
    for i, (label, val, col) in enumerate(metrics):
        _metric_box(pdf, 12 + i * (box_w + 2), y_card, box_w, 20, label, val, col)
    
    y_card += 24

    # Recommendation + confidence row with enhanced visuals
    rec = verdict.get("recommendation", "N/A")
    conf = verdict.get("confidence", 0)
    target = verdict.get("price_target_12m", 0)
    canslim_total = canslim.get("total", 0)

    rec_col = _rec_color(rec)
    _metric_box(pdf, 12, y_card, 46, 22, "Recomendacion", rec, rec_col)
    
    # Confidence with visual bar
    _metric_box(pdf, 60, y_card, 46, 22, "Confianza", f"{conf}%", NAVY)
    
    # Draw confidence bar
    bar_x = 62
    bar_y = y_card + 18
    bar_w = 42
    bar_h = 3
    pdf.set_fill_color(*LIGHT_BG)
    pdf.rect(bar_x, bar_y, bar_w, bar_h, style="F")
    pdf.set_fill_color(*GREEN if conf >= 70 else (AMBER if conf >= 50 else RED))
    pdf.rect(bar_x, bar_y, bar_w * (conf / 100), bar_h, style="F")
    
    _metric_box(pdf, 108, y_card, 46, 22, "Precio Obj. 12m", f"${target:,.2f}" if target else "N/A", BLUE)
    _metric_box(pdf, 156, y_card, 46, 22, "CAN SLIM", f"{canslim_total}/70", NAVY)
    
    pdf.set_y(y_card + 28)

    # Quick scores dashboard with visual indicators
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 6, _s("Scores de Analisis:"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    
    y = pdf.get_y()
    buffett = data.get("buffett") or {}
    pio_score = health.get("piotroski", {}).get("score", "N/A")
    alt_z = health.get("altman_z", {})
    z_val = alt_z.get("score", "N/A")
    z_zone = alt_z.get("zone", "")
    dcf_verdict = dcf.get("verdict", "N/A")
    risk_profile = risk.get("risk_profile", "N/A")
    sharpe = risk.get("sharpe", "N/A")
    b_score = buffett.get("buffett_score", "N/A")

    mini_w = 30
    mini_metrics = [
        ("Piotroski", f"{pio_score}/9", GREEN if (isinstance(pio_score, (int, float)) and pio_score >= 7) else AMBER),
        ("Altman Z", f"{z_val:.1f}" if isinstance(z_val, (int, float)) else "N/A", 
         GREEN if z_zone == "SAFE" else (RED if z_zone == "DISTRESS" else AMBER)),
        ("DCF", dcf_verdict[:8], GREEN if "Infra" in dcf_verdict else (RED if "Sobre" in dcf_verdict else AMBER)),
        ("Sharpe", f"{sharpe:.2f}" if isinstance(sharpe, (int, float)) else "N/A", 
         GREEN if (isinstance(sharpe, (int, float)) and sharpe > 1) else AMBER),
        ("Buffett", f"{b_score}/10" if isinstance(b_score, (int, float)) else "N/A",
         GREEN if (isinstance(b_score, (int, float)) and b_score >= 7) else AMBER),
        ("Riesgo", risk_profile[:8], AMBER),
    ]

    for i, (label, val, col) in enumerate(mini_metrics):
        x = 10 + (i % 6) * (mini_w + 2)
        _metric_box(pdf, x, y, mini_w, 18, label, val, col)
    
    pdf.set_y(y + 22)

    # Executive summary text (shown ONCE, here)
    pdf.ln(3)
    _subsection(pdf, "Resumen Ejecutivo")
    summary = verdict.get("executive_summary", "Analisis no disponible.")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*DARK)
    pdf.multi_cell(0, 5, _s(summary))
    pdf.ln(3)

    # Investment thesis (shown ONCE, here)
    thesis = verdict.get("investment_thesis", "")
    if thesis:
        _subsection(pdf, "Tesis de Inversion")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.multi_cell(0, 4.5, _s(thesis))
        pdf.ln(2)

    # Bull / Bear case summary (quick view)
    bull_text = verdict.get("bull_case", "")
    bear_text = verdict.get("bear_case", "")
    if bull_text or bear_text:
        if pdf.get_y() > 240:
            pdf.add_page()
        pdf.ln(2)
        y_bb = pdf.get_y()
        half = 88
        for bx, header, text, hcol, bgcol in [
            (10,  "ESCENARIO ALCISTA", bull_text, GREEN, GREEN_LIGHT),
            (102, "ESCENARIO BAJISTA", bear_text, RED,   RED_LIGHT),
        ]:
            if text:
                pdf.set_fill_color(*hcol)
                pdf.rect(bx, y_bb, half, 6, style="F")
                pdf.set_xy(bx, y_bb)
                pdf.set_font("Helvetica", "B", 7)
                pdf.set_text_color(*WHITE)
                pdf.cell(half, 6, _s(header), align="C")
                pdf.set_fill_color(*bgcol)
                pdf.rect(bx, y_bb + 6, half, 16, style="F")
                pdf.set_xy(bx + 2, y_bb + 7)
                pdf.set_font("Helvetica", "", 6.5)
                pdf.set_text_color(*DARK)
                preview = _s(text[:140] + "..." if len(str(text)) > 140 else text)
                pdf.multi_cell(half - 4, 3.5, preview)
        pdf.set_y(y_bb + 24)


def _render_company_profile(pdf, data):
    """Page: Company profile — what the company does, key facts, sector, employees."""
    pdf.add_page()
    _section_title(pdf, "PERFIL DE LA EMPRESA")

    dp = data.get("data_pipeline") or {}
    symbol = data.get("symbol", "")
    name = data.get("company_name", dp.get("name", symbol))

    # Company info grid
    sector = dp.get("sector", "N/A")
    industry = dp.get("industry", "N/A")
    country = dp.get("country", "N/A")
    city = dp.get("city", "N/A")
    website = dp.get("website", "N/A")
    employees = dp.get("full_time_employees", 0)
    currency = dp.get("currency", "USD")
    exchange = dp.get("exchange", "N/A")
    mcap = _fmt_num(dp.get("marketCap", 0))

    # Header name box
    pdf.set_fill_color(*NAVY)
    pdf.rect(10, pdf.get_y(), 190, 14, style="F")
    pdf.set_xy(10, pdf.get_y() + 2)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*WHITE)
    pdf.cell(190, 10, _s(f"{name}  ({symbol})"), align="C")
    pdf.ln(18)

    # Info boxes row
    y = pdf.get_y()
    box_w = 44
    info_items = [
        ("Sector", sector[:20] if sector != "N/A" else "N/A"),
        ("Industria", industry[:20] if industry != "N/A" else "N/A"),
        ("Pais", country),
        ("Market Cap", mcap),
    ]
    for i, (label, val) in enumerate(info_items):
        _metric_box(pdf, 10 + i * (box_w + 2), y, box_w, 18, label, val, NAVY)

    pdf.set_y(y + 22)

    y2 = pdf.get_y()
    info_items2 = [
        ("Empleados", f"{int(employees):,}" if employees else "N/A"),
        ("Bolsa", exchange),
        ("Moneda", currency),
        ("Web", website[:20] if website != "N/A" else "N/A"),
    ]
    for i, (label, val) in enumerate(info_items2):
        _metric_box(pdf, 10 + i * (box_w + 2), y2, box_w, 18, label, val, NAVY_LIGHT)

    pdf.set_y(y2 + 22)
    pdf.ln(4)

    # Business description — prefer Spanish translation from LLM verdict
    verdict = data.get("master_verdict") or {}
    biz_summary = (
        verdict.get("company_description_es")
        or dp.get("business_summary", "")
    )
    if biz_summary:
        _subsection(pdf, "Descripcion del Negocio")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(*DARK)
        # Limit to ~1400 chars to avoid huge wall of text
        if len(biz_summary) > 1400:
            biz_summary = biz_summary[:1400] + "..."
        pdf.multi_cell(0, 4.5, _s(biz_summary))
        pdf.ln(4)
    else:
        # Fallback: build minimal description from available fields
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.set_text_color(*GRAY)
        pdf.multi_cell(0, 5, _s(
            f"{name} es una empresa del sector {sector}, industria {industry}, "
            f"con sede en {city}, {country}. Cotiza en {exchange} bajo el simbolo {symbol}."
        ))
        pdf.ln(4)

    # Recent news mini-section
    news = dp.get("external_news") or []
    if news:
        if pdf.get_y() > 210:
            pdf.add_page()
        _subsection(pdf, "Noticias Recientes (Yahoo Finance)")
        headers = ["Fecha", "Fuente", "Titular"]
        rows = []
        for n in news[:8]:
            pub = n.get("published_date", "")[:10] if n.get("published_date") else ""
            title = n.get("title", "")
            rows.append([
                pub,
                _s(n.get("source", ""))[:18],
                _s(title[:80] + "..." if len(title) > 80 else title),
            ])
        _render_table(pdf, headers, rows, [22, 30, 128])


def _render_canslim_section(pdf, data, charts):
    """Pages 3-4: CAN SLIM analysis with radar + breakdown."""
    pdf.add_page()
    _section_title(pdf, "ANALISIS CAN SLIM")

    canslim = data.get("canslim") or {}
    if canslim.get("error") and not canslim.get("scores"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s("Datos CAN SLIM no disponibles"), align="C")
        return

    # Radar chart
    if charts.get("radar"):
        _embed_image(pdf, charts["radar"], "Perfil CAN SLIM")

    # Score table
    scores = canslim.get("scores", {})
    criteria = ["C", "A", "N", "S", "L", "I", "M"]
    criteria_names = {
        "C": "Current Quarterly Earnings", "A": "Annual Earnings Growth",
        "N": "New Products / New Highs", "S": "Supply & Demand",
        "L": "Leader / Laggard", "I": "Institutional Sponsorship",
        "M": "Market Direction",
    }

    _subsection(pdf, "Desglose de Puntuaciones")
    headers = ["Criterio", "Nombre", "Puntuacion", "Nivel"]
    rows = []
    for c in criteria:
        score = int(scores.get(c, 0))
        level = "Excelente" if score >= 8 else ("Bueno" if score >= 6 else ("Regular" if score >= 4 else "Debil"))
        rows.append([c, criteria_names.get(c, c), f"{score}/10", level])
    total = canslim.get("total", 0)
    rows.append(["TOTAL", "Puntuacion Global", f"{total}/70",
                 canslim.get("grade", "N/A")])
    _render_table(pdf, headers, rows, [20, 70, 30, 30])

    # Analysis details
    analysis = canslim.get("analysis", {})
    if analysis:
        pdf.ln(3)
        _subsection(pdf, "Analisis Detallado por Criterio")
        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(*DARK)
        for c in criteria:
            a = analysis.get(c, {})
            detail = a.get("detail", "") if isinstance(a, dict) else str(a)
            if detail:
                if pdf.get_y() > 260:
                    pdf.add_page()
                pdf.set_font("Helvetica", "B", 8)
                pdf.set_text_color(*NAVY)
                pdf.cell(0, 5, _s(f"{c} - {criteria_names.get(c, '')}"), new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("Helvetica", "", 7.5)
                pdf.set_text_color(*DARK)
                pdf.multi_cell(0, 4, _s(detail))
                pdf.ln(2)


def _render_fundamentals_section(pdf, data):
    """Pages: Fundamental analysis - income, ratios, balance, cash flow."""
    pdf.add_page()
    _section_title(pdf, "ANALISIS FUNDAMENTAL")

    dp = data.get("data_pipeline") or {}

    # Financial ratios
    ratios = dp.get("financial_ratios", [{}])
    r = ratios[0] if ratios else {}
    if r:
        _subsection(pdf, "Ratios Financieros Clave")
        headers = ["Metrica", "Valor"]
        rows = [
            ["ROE", f"{r.get('returnOnEquity', 'N/A')}"],
            ["ROA", f"{r.get('returnOnAssets', 'N/A')}"],
            ["Margen Bruto", f"{r.get('grossProfitMargin', 'N/A')}"],
            ["Margen Operativo", f"{r.get('operatingProfitMargin', 'N/A')}"],
            ["Margen Neto", f"{r.get('netProfitMargin', 'N/A')}"],
            ["D/E Ratio", f"{r.get('debtEquityRatio', 'N/A')}"],
            ["Current Ratio", f"{r.get('currentRatio', 'N/A')}"],
            ["P/E", f"{r.get('priceEarningsRatio', 'N/A')}"],
            ["P/B", f"{r.get('priceToBookRatio', 'N/A')}"],
            ["Earnings Yield", f"{r.get('earningsYield', 'N/A')}"],
            ["FCF Yield", f"{r.get('freeCashFlowYield', 'N/A')}"],
        ]
        _render_table(pdf, headers, rows, [60, 50])
        pdf.ln(3)

    # Quarterly income statement
    quarterly = dp.get("income_statement_quarterly", [])
    if quarterly:
        _subsection(pdf, "Estado de Resultados Trimestral")
        headers = ["Periodo", "Revenue", "Net Income", "EPS", "Gross Profit"]
        rows = []
        for q in quarterly[:8]:
            rows.append([
                q.get("date", "N/A"),
                _fmt_num(q.get("revenue", 0)),
                _fmt_num(q.get("netIncome", 0)),
                f"${q.get('eps', 0):,.2f}" if q.get("eps") else "N/A",
                _fmt_num(q.get("grossProfit", 0)),
            ])
        _render_table(pdf, headers, rows, [30, 35, 35, 25, 35])
        pdf.ln(3)

    # Balance sheet
    bs = dp.get("balance_sheet", {})
    if bs:
        _subsection(pdf, "Balance General")
        headers = ["Concepto", "Valor"]
        rows = [
            ["Total Assets", _fmt_num(bs.get("totalAssets", 0))],
            ["Total Equity", _fmt_num(bs.get("totalEquity", 0))],
            ["Total Debt", _fmt_num(bs.get("totalDebt", 0))],
            ["Cash & Equivalents", _fmt_num(bs.get("cash", 0))],
            ["Current Assets", _fmt_num(bs.get("currentAssets", 0))],
            ["Current Liabilities", _fmt_num(bs.get("currentLiabilities", 0))],
        ]
        _render_table(pdf, headers, rows, [60, 50])
        pdf.ln(3)

    # Cash flow
    cf = dp.get("cash_flow_summary", {})
    if cf:
        _subsection(pdf, "Flujo de Efectivo")
        headers = ["Concepto", "Valor"]
        rows = [
            ["Operating Cash Flow", _fmt_num(cf.get("operatingCashFlow", 0))],
            ["Free Cash Flow", _fmt_num(cf.get("freeCashFlow", 0))],
            ["Capital Expenditures", _fmt_num(cf.get("capitalExpenditures", 0))],
        ]
        _render_table(pdf, headers, rows, [60, 50])


def _render_dcf_section(pdf, data, charts):
    """Pages: DCF valuation with sensitivity matrix."""
    pdf.add_page()
    _section_title(pdf, "VALORACION DCF (Flujo de Caja Descontado)")

    dcf = data.get("dcf") or {}
    if dcf.get("error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s(f"DCF no disponible: {dcf.get('error', '')}"), align="C")
        return

    # Key metrics
    y = pdf.get_y()
    price = dcf.get("current_price", 0)
    intrinsic = dcf.get("intrinsic_value", 0)
    upside = dcf.get("upside_pct", 0)
    verdict = dcf.get("verdict", "N/A")

    v_col = GREEN if upside > 0 else RED
    _metric_box(pdf, 10, y, 44, 22, "Precio Actual", f"${price:,.2f}", NAVY)
    _metric_box(pdf, 56, y, 44, 22, "Valor Intrinseco", f"${intrinsic:,.2f}", v_col)
    _metric_box(pdf, 102, y, 44, 22, "Upside/Downside", f"{upside:+.1f}%", v_col)
    _metric_box(pdf, 148, y, 44, 22, "Veredicto", verdict[:14], v_col)
    pdf.set_y(y + 26)

    # WACC breakdown
    _subsection(pdf, "Calculo del WACC")
    wacc = dcf.get("wacc", 0)
    ke = dcf.get("cost_of_equity", 0)
    kd = dcf.get("cost_of_debt_at", 0)
    headers = ["Componente", "Valor"]
    rows = [
        ["WACC", f"{wacc*100:.2f}%"],
        ["Costo de Equity (Ke)", f"{ke*100:.2f}%" if ke else "N/A"],
        ["Costo de Deuda (Kd)", f"{kd*100:.2f}%" if kd else "N/A"],
    ]
    _render_table(pdf, headers, rows, [60, 50])
    pdf.ln(3)

    # FCF chart
    if charts.get("fcf_history"):
        _embed_image(pdf, charts["fcf_history"], "Free Cash Flow Historico")

    # Projections table
    projected = dcf.get("projected", [])
    if projected:
        _subsection(pdf, "Proyeccion 5 Anos")
        headers = ["Ano", "FCF Proyectado", "Factor VP", "Valor Presente"]
        rows = []
        for p in projected:
            rows.append([
                str(p.get("year", "")),
                _fmt_num(p.get("fcf", 0)),
                f"{p.get('pv_factor', 0):.4f}",
                _fmt_num(p.get("pv_fcf", 0)),
            ])
        _render_table(pdf, headers, rows, [25, 40, 35, 40])
        pdf.ln(3)

    # Sensitivity matrix
    sens = dcf.get("sensitivity", {})
    matrix = sens.get("matrix", [])
    wacc_labels = sens.get("wacc_labels", [])
    tg_labels = sens.get("tg_labels", [])
    if matrix and wacc_labels and tg_labels:
        if pdf.get_y() > 200:
            pdf.add_page()
        _subsection(pdf, "Matriz de Sensibilidad (WACC vs Crecimiento Terminal)")
        # Header row
        pdf.set_font("Helvetica", "B", 7)
        cell_w = (pdf.w - 30) / (len(tg_labels) + 1)
        pdf.set_fill_color(*NAVY)
        pdf.set_text_color(*WHITE)
        pdf.cell(cell_w, 6, _s("WACC \\ TG"), border=1, fill=True, align="C")
        for tg in tg_labels:
            pdf.cell(cell_w, 6, _s(str(tg)), border=1, fill=True, align="C")
        pdf.ln()

        # Data rows with color coding
        pdf.set_font("Helvetica", "", 7)
        for i, row in enumerate(matrix):
            if pdf.get_y() > 270:
                pdf.add_page()
            w_label = wacc_labels[i] if i < len(wacc_labels) else ""
            pdf.set_fill_color(*NAVY)
            pdf.set_text_color(*WHITE)
            pdf.cell(cell_w, 6, _s(str(w_label)), border=1, fill=True, align="C")
            for val in row:
                if val is None:
                    pdf.set_fill_color(200, 200, 200)
                    pdf.set_text_color(*DARK)
                    pdf.cell(cell_w, 6, "N/A", border=1, fill=True, align="C")
                else:
                    try:
                        val = float(val)
                    except (TypeError, ValueError):
                        val = 0.0
                    pct = (val - price) / price * 100 if price else 0
                    if pct > 20:
                        pdf.set_fill_color(27, 94, 32)
                        pdf.set_text_color(*WHITE)
                    elif pct > 5:
                        pdf.set_fill_color(56, 142, 60)
                        pdf.set_text_color(*WHITE)
                    elif pct > -5:
                        pdf.set_fill_color(249, 168, 37)
                        pdf.set_text_color(*DARK)
                    elif pct > -20:
                        pdf.set_fill_color(230, 81, 0)
                        pdf.set_text_color(*WHITE)
                    else:
                        pdf.set_fill_color(*RED)
                        pdf.set_text_color(*WHITE)
                    pdf.cell(cell_w, 6, _s(f"${val:,.0f}"), border=1, fill=True, align="C")
            pdf.ln()
        pdf.set_text_color(*DARK)
        pdf.ln(2)
        pdf.set_font("Helvetica", "I", 6.5)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 4, _s("Verde = infravalorada (>5%), Ambar = justa, Rojo = sobrevalorada (<-5%)"), align="C")


def _render_risk_section(pdf, data, charts):
    """Pages: Risk profile with metrics and drawdown chart."""
    pdf.add_page()
    _section_title(pdf, "PERFIL DE RIESGO")

    risk = data.get("risk") or {}
    if risk.get("error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s("Datos de riesgo no disponibles"), align="C")
        return

    # Risk metrics grid
    y = pdf.get_y()
    m = [
        ("Sharpe Ratio", f"{risk.get('sharpe', 0):.2f}", NAVY),
        ("Sortino Ratio", f"{risk.get('sortino', 0):.2f}", NAVY),
        ("VaR 95%", f"{risk.get('var_95', 0):.2%}", RED),
        ("VaR 99%", f"{risk.get('var_99', 0):.2%}", RED),
    ]
    for i, (label, val, col) in enumerate(m):
        _metric_box(pdf, 10 + i * 47, y, 45, 20, label, val, col)
    pdf.set_y(y + 23)

    y = pdf.get_y()
    m2 = [
        ("Max Drawdown", f"{risk.get('max_drawdown', 0):.2%}", RED),
        ("Calmar Ratio", f"{risk.get('calmar', 0):.2f}", NAVY),
        ("Beta", f"{risk.get('beta', 0):.2f}", NAVY),
        ("Alpha", f"{risk.get('alpha', 0):.2%}", GREEN if risk.get('alpha', 0) > 0 else RED),
    ]
    for i, (label, val, col) in enumerate(m2):
        _metric_box(pdf, 10 + i * 47, y, 45, 20, label, val, col)
    pdf.set_y(y + 23)

    # Risk profile badge
    profile = risk.get("risk_profile", "N/A")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 8, _s(f"Perfil de Riesgo: {profile}"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Return stats
    _subsection(pdf, "Estadisticas de Retorno")
    headers = ["Metrica", "Valor"]
    rows = [
        ["Retorno Anualizado", f"{risk.get('annualized_return', 0):.2%}"],
        ["Volatilidad Anualizada", f"{risk.get('annualized_volatility', 0):.2%}"],
        ["Correlacion con SPY", f"{risk.get('correlation_spy', 0):.2f}"],
        ["Win Rate", f"{risk.get('win_rate', 0):.1%}" if risk.get('win_rate') else "N/A"],
        ["Mejor Dia", f"{risk.get('best_day', 0):.2%}" if risk.get('best_day') else "N/A"],
        ["Peor Dia", f"{risk.get('worst_day', 0):.2%}" if risk.get('worst_day') else "N/A"],
        ["CVaR 95%", f"{risk.get('cvar_95', 0):.2%}" if risk.get('cvar_95') else "N/A"],
    ]
    _render_table(pdf, headers, rows, [60, 50])
    pdf.ln(3)

    # Drawdown chart
    if charts.get("drawdown"):
        _embed_image(pdf, charts["drawdown"], "Drawdown Historico")

    # Thresholds interpretation
    thresholds = risk.get("thresholds", {})
    if thresholds:
        _subsection(pdf, "Interpretacion Institucional")
        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(*DARK)
        for key, val in thresholds.items():
            pdf.multi_cell(0, 4, _s(f"  {key}: {val}"))
            pdf.ln(1)


def _render_health_section(pdf, data):
    """Pages: Financial health - Piotroski, Altman Z, Beneish M."""
    pdf.add_page()
    _section_title(pdf, "SALUD FINANCIERA")

    health = data.get("health") or {}
    if health.get("error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s("Datos de salud no disponibles"), align="C")
        return

    # Header scores
    pio = health.get("piotroski", {})
    alt = health.get("altman_z", {})
    ben = health.get("beneish_m", {})

    y = pdf.get_y()
    pio_score = pio.get("score", 0)
    pio_col = GREEN if pio_score >= 7 else (AMBER if pio_score >= 4 else RED)
    _metric_box(pdf, 10, y, 58, 24, "Piotroski F-Score", f"{pio_score}/9", pio_col)

    z_score = alt.get("score", 0)
    z_zone = alt.get("zone", "")
    z_col = GREEN if z_zone == "SEGURO" else (RED if z_zone == "PELIGRO" else AMBER)
    _metric_box(pdf, 72, y, 58, 24, f"Altman Z ({z_zone})", f"{z_score:.2f}" if isinstance(z_score, (int, float)) else "N/A", z_col)

    m_score = ben.get("score", 0)
    m_flag = ben.get("flag", "")
    m_col = GREEN if "SIN" in str(m_flag).upper() else RED
    _metric_box(pdf, 134, y, 58, 24, f"Beneish M", f"{m_score:.2f}" if isinstance(m_score, (int, float)) else "N/A", m_col)
    pdf.set_y(y + 28)

    # Overall
    overall = health.get("overall", "")
    if overall:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 7, _s(f"Diagnostico General: {overall}"), align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    # Piotroski 9 tests
    tests = pio.get("tests", [])
    if tests:
        _subsection(pdf, "Piotroski F-Score: 9 Tests de Solidez")
        headers = ["#", "Test", "Resultado", "Valor"]
        rows = []
        for i, t in enumerate(tests):
            passed = "[OK]" if t.get("passed") else "[X]"
            rows.append([str(i + 1), t.get("name", ""), passed, t.get("value", "")])
        _render_table(pdf, headers, rows, [10, 70, 20, 40])
        pdf.ln(3)

    # Altman Z components
    components = alt.get("components", [])
    if components:
        _subsection(pdf, "Altman Z-Score: Componentes")
        headers = ["Variable", "Valor", "Ponderado"]
        rows = []
        for c in components:
            rows.append([c.get("name", ""), f"{c.get('value', 0):.4f}", f"{c.get('weighted', 0):.4f}"])
        _render_table(pdf, headers, rows, [60, 35, 35])
        pdf.ln(3)

    # Beneish M variables
    variables = ben.get("variables", [])
    if variables:
        _subsection(pdf, "Beneish M-Score: Variables de Deteccion")
        headers = ["Variable", "Valor"]
        rows = [[v.get("name", ""), f"{v.get('value', 0):.4f}"] for v in variables]
        _render_table(pdf, headers, rows, [60, 40])


def _render_buffett_section(pdf, data):
    """Pages: Buffett Quality Analysis."""
    pdf.add_page()
    _section_title(pdf, "CALIDAD BUFFETT (10 Criterios)")

    buffett = data.get("buffett") or {}
    if buffett.get("error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s("Analisis Buffett no disponible"), align="C")
        return

    # Header scores
    y = pdf.get_y()
    score = buffett.get("buffett_score", 0)
    verdict = buffett.get("buffett_verdict", "N/A")
    wr = buffett.get("williams_r", "N/A")
    wr_signal = buffett.get("williams_signal", "N/A")
    combined = buffett.get("combined_score", 0)

    score_col = GREEN if score >= 7 else (AMBER if score >= 4 else RED)
    
    # Usar abreviaturas para evitar cortes en metric boxes
    if wr_signal == "SOBREVENTA":
        wr_display = "Sobreventa"
        wr_col = GREEN
    elif wr_signal == "SOBRECOMPRA":
        wr_display = "Sobrecomp."  # Abreviado
        wr_col = RED
    else:
        wr_display = str(wr_signal)[:12]  # Truncado
        wr_col = NAVY

    _metric_box(pdf, 10, y, 36, 24, "Puntaje Buffett", f"{score}/10", score_col)
    _metric_box(pdf, 48, y, 36, 24, "Calidad", verdict[:14], score_col)
    _metric_box(pdf, 86, y, 36, 24, "Williams %R", f"{wr}" if wr is not None else "N/A", wr_col)
    _metric_box(pdf, 124, y, 36, 24, "Senal WR", wr_display, wr_col)
    _metric_box(pdf, 162, y, 36, 24, "Combinado", f"{combined}", NAVY)
    pdf.set_y(y + 28)

    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 5, _s("Puntaje Combinado = Tecnico (30%) + Fundamental (70%)"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # 10 Tests table
    tests = buffett.get("buffett_tests", [])
    if tests:
        _subsection(pdf, "Los 10 Criterios de Warren Buffett")
        headers = ["#", "Criterio", "Estado", "Valor", "Umbral"]
        rows = []
        for i, t in enumerate(tests):
            status = "[OK]" if t.get("passed") else "[X]"
            rows.append([str(i + 1), t.get("name", ""), status, t.get("value", "N/A"), t.get("threshold", "")])
        _render_table(pdf, headers, rows, [10, 55, 18, 50, 25])
        pdf.ln(3)

    # Interpretation
    _subsection(pdf, "Interpretacion")
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*DARK)
    interp = []
    if score >= 8:
        interp.append("Puntaje Buffett 8+/10: Empresa de CALIDAD EXCEPCIONAL segun criterios de valor.")
    elif score >= 6:
        interp.append(f"Puntaje Buffett {score}/10: Empresa de BUENA CALIDAD fundamental.")
    elif score >= 4:
        interp.append(f"Puntaje Buffett {score}/10: Calidad MODERADA — no cumple todos los criterios de valor.")
    else:
        interp.append(f"Puntaje Buffett {score}/10: Calidad DEBIL segun los 10 criterios de Buffett.")

    if wr_signal == "SOBREVENTA":
        interp.append(f"Williams %R = {wr}: SOBREVENTA. Posible oportunidad de compra si la calidad fundamental es alta.")
    elif wr_signal == "SOBRECOMPRA":
        interp.append(f"Williams %R = {wr}: SOBRECOMPRA. Precaucion - podria haber una correccion.")
    else:
        interp.append(f"Williams %R = {wr}: territorio NEUTRAL.")

    for line in interp:
        pdf.multi_cell(0, 4.5, _s(f"  - {line}"))
        pdf.ln(1)


def _render_forensic_section(pdf, data, charts):
    """Pages: Forensic Intelligence - Insider transactions & news analysis."""
    pdf.add_page()
    _section_title(pdf, "INTELIGENCIA FORENSE (Insiders & Catalizadores)")

    forensic = data.get("forensic") or {}
    if forensic.get("error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s("Intel Forense no disponible"), align="C")
        return

    stats = forensic.get("stats", {})
    insiders = forensic.get("insiders", [])

    # Key metrics
    y = pdf.get_y()
    buys = stats.get("total_buys", 0)
    sells = stats.get("total_sells", 0)
    net_dir = stats.get("net_direction", "NEUTRAL")
    buy_val = stats.get("total_buy_value", 0)
    sell_val = stats.get("total_sell_value", 0)

    net_col = GREEN if net_dir == "COMPRA NETA" else (RED if net_dir == "VENTA NETA" else AMBER)
    _metric_box(pdf, 10, y, 36, 22, "Compras", str(buys), GREEN if buys > 0 else GRAY)
    _metric_box(pdf, 48, y, 36, 22, "Ventas", str(sells), RED if sells > 0 else GRAY)
    _metric_box(pdf, 86, y, 36, 22, "Dir. Neta", net_dir[:14], net_col)
    _metric_box(pdf, 124, y, 36, 22, "Val. Compras", _fmt_num(buy_val), GREEN)
    _metric_box(pdf, 162, y, 36, 22, "Val. Ventas", _fmt_num(sell_val), RED)
    pdf.set_y(y + 26)

    y = pdf.get_y()
    cluster_count = stats.get("cluster_buying", {}).get("count", 0)
    cluster_is = stats.get("cluster_buying", {}).get("is_cluster", False)
    hs_count = stats.get("high_stakes_count", 0)
    sec8k_count = stats.get("sec_8k_events", 0)
    sec_risk_count = stats.get("sec_risk_flags", 0)

    cluster_col = GREEN if cluster_is else AMBER if cluster_count > 0 else GRAY
    sec_risk_col = RED if sec_risk_count > 0 else AMBER if sec8k_count > 0 else GRAY

    _metric_box(pdf, 10, y, 45, 22, "Cluster Buy (30d)", str(cluster_count), cluster_col)
    _metric_box(pdf, 58, y, 45, 22, "High Stakes (>$500k)", str(hs_count), AMBER if hs_count > 0 else GRAY)
    _metric_box(pdf, 106, y, 45, 22, "SEC 8-K Eventos", str(sec8k_count), sec_risk_col)
    _metric_box(pdf, 154, y, 45, 22, "SEC Banderas Riesgo", str(sec_risk_count), sec_risk_col)
    pdf.set_y(y + 26)

    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 5, _s("Solo transacciones Open Market (excluye Grant, Award, Exercise, Conversion)"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Forensic chart
    if charts.get("forensic"):
        _embed_image(pdf, charts["forensic"], "Precio vs Transacciones Insider y Eventos SEC (6 meses)")
    pdf.ln(3)

    # Insider transactions table — buys in green, sells in red
    if insiders:
        _subsection(pdf, "Transacciones Insider Recientes (Open Market)")
        # Header row
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_fill_color(*NAVY)
        pdf.set_text_color(*WHITE)
        col_widths = [25, 55, 20, 28, 30]
        headers_ins = ["Fecha", "Insider / Cargo", "Tipo", "Acciones", "Valor USD"]
        for i, h in enumerate(headers_ins):
            pdf.cell(col_widths[i], 7, _s(h), border=1, fill=True, align="C")
        pdf.ln()
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(*DARK)
        for row_idx, txn in enumerate(insiders[:15]):
            direction = txn.get("direction", "")
            is_buy = "COMPRA" in direction.upper() or "BUY" in direction.upper()
            is_sell = "VENTA" in direction.upper() or "SELL" in direction.upper()
            if is_buy:
                pdf.set_fill_color(*GREEN_LIGHT)
            elif is_sell:
                pdf.set_fill_color(*RED_LIGHT)
            else:
                pdf.set_fill_color(248, 248, 248)
            row_data = [
                txn.get("date", "") or "",
                (txn.get("insider") or "")[:30],
                direction,
                f"{int(txn.get('shares') or 0):,}",
                _fmt_num(txn.get("value") or 0),
            ]
            if pdf.get_y() > 265:
                pdf.add_page()
            for i, val in enumerate(row_data):
                pdf.cell(col_widths[i], 6, _s(str(val)), border=1, fill=True, align="C" if i in (0, 2, 3, 4) else "L")
            pdf.ln()
        # Legend
        pdf.set_font("Helvetica", "I", 6.5)
        pdf.set_text_color(*GRAY)
        pdf.set_fill_color(*GREEN_LIGHT)
        pdf.rect(pdf.get_x(), pdf.get_y() + 1, 8, 4, style="F")
        pdf.set_xy(pdf.get_x() + 10, pdf.get_y())
        pdf.cell(20, 6, _s("= Compra"), align="L")
        pdf.set_fill_color(*RED_LIGHT)
        pdf.rect(pdf.get_x() + 2, pdf.get_y() + 1, 8, 4, style="F")
        pdf.set_xy(pdf.get_x() + 12, pdf.get_y())
        pdf.cell(0, 6, _s("= Venta"), align="L")
        pdf.ln(8)
        pdf.set_text_color(*DARK)

    # SEC 8-K Events table
    sec_events = forensic.get("sec_events", [])
    if sec_events:
        if pdf.get_y() > 220:
            pdf.add_page()
        _subsection(pdf, "Eventos SEC 8-K Recientes")
        headers = ["Fecha", "Tipo", "Descripcion"]
        rows = []
        for evt in sec_events[:8]: # Display up to 8 recent 8-K events
            risk_flag = "[RIESGO]" if evt.get("has_risk_flag") else ""
            summary = evt.get("labels_summary", "")
            desc = (f"{summary} {risk_flag}" if summary else "")
            if len(desc) > 80: # Truncate description for table
                desc = desc[:77] + "..."
            rows.append([
                evt.get("date", ""),
                evt.get("form_type", ""),
                desc,
            ])
        _render_table(pdf, headers, rows, [25, 20, 125])
        pdf.ln(3)

    # Recent news table
    news = forensic.get("news", [])
    if news:
        if pdf.get_y() > 220: # Re-check position after SEC 8-K table
            pdf.add_page()
        _subsection(pdf, "Noticias Consolidadas Recientes")
        headers = ["Fecha", "Tipo", "Fuente", "Titular"]
        rows = []
        for n in news[:10]:
            title = n.get("title", "")
            rows.append([
                n.get("date", ""),
                n.get("type", "general"),
                n.get("publisher", ""),
                (title[:60] + '...') if len(title) > 60 else title
            ])
        _render_table(pdf, headers, rows, [25, 25, 30, 95])
        pdf.ln(3)

    # Interpretation
    _subsection(pdf, "Interpretacion Forense")
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*DARK)
    interp = []

    if cluster_is:
        interp.append(f"CLUSTER BUYING ACTIVO: {cluster_count} ejecutivos C-Level han comprado acciones en los ultimos 30 dias. Esto es una fuerte senal de conviccion interna.")
    elif cluster_count > 0:
        interp.append(f"COMPRAS C-LEVEL: {cluster_count} ejecutivos C-Level han comprado, pero no alcanza el umbral de 'cluster buying' (2+).")
    else:
        interp.append("SIN COMPRAS C-LEVEL RECIENTES: No hay actividad significativa de compra por parte de la alta direccion en el ultimo mes.")

    if hs_count > 0:
        interp.append(f"TRANSACCIONES DE ALTO VALOR: Se detectaron {hs_count} transacciones de insiders superiores a $500k, lo que indica un compromiso financiero significativo por parte de los ejecutivos.")

    if sec_risk_count > 0:
        interp.append(f"BANDERA ROJA SEC: Se identificaron {sec_risk_count} eventos 8-K con banderas de riesgo criticas. Esto requiere una atencion inmediata y un analisis profundo de la naturaleza de los riesgos reportados.")
    elif sec8k_count > 0:
        interp.append(f"EVENTOS SEC 8-K: Se detectaron {sec8k_count} eventos 8-K recientes. Analizar el detalle para entender su impacto potencial.")
    else:
        interp.append("SIN EVENTOS SEC 8-K RECIENTES: No hay reportes 8-K que hayan generado impacto significativo recientemente.")

    if buys > 0 and sells == 0:
        interp.append(f"ACUMULACION PURA: {buys} compras Open Market sin ventas. Senal muy positiva de conviccion interna.")
    elif sells > 0 and buys == 0:
        interp.append(f"DISTRIBUCION PURA: {sells} ventas Open Market sin compras. Senal de precaucion — insiders toman ganancias.")
    elif buys > 0 and sells > 0:
        if buy_val > sell_val * 2:
            interp.append(f"COMPRA NETA DOMINANTE: Valor de compras (${buy_val:,.0f}) supera ampliamente ventas (${sell_val:,.0f}). Senal positiva.")
        elif sell_val > buy_val * 2:
            interp.append(f"VENTA NETA DOMINANTE: Valor de ventas (${sell_val:,.0f}) supera ampliamente compras (${buy_val:,.0f}). Senal de precaucion.")
        else:
            interp.append(f"ACTIVIDAD MIXTA: Compras (${buy_val:,.0f}) y ventas (${sell_val:,.0f}) relativamente equilibradas.")
    else:
        interp.append("SIN ACTIVIDAD INSIDER SIGNIFICATIVA: No se detectaron transacciones Open Market en los ultimos 6 meses o la actividad es neutra.")
        interp.append("Nota: Ausencia de transacciones puede indicar periodo de blackout pre-earnings o incertidumbre interna.")

    news_count = stats.get("total_news", 0)
    pr_count = stats.get("press_releases", 0)
    if pr_count == 0 and news_count > 0:
        interp.append(f"SILENCIO CORPORATIVO: {news_count} noticias consolidadas pero 0 Press Releases. Posible silencio antes de evento material o falta de transparencia activa.")
    elif pr_count > 3:
        interp.append(f"COMUNICACION ACTIVA: {pr_count} Press Releases recientes. La empresa mantiene un flujo informativo normal.")
    else:
        interp.append("FLUJO DE NOTICIAS NORMAL: La actividad noticiosa es consistente con la gestion regular de comunicacion.")

    for line in interp:
        pdf.multi_cell(0, 4.5, _s(f"  - {line}"))
        pdf.ln(1)



def _render_earnings_section(pdf, data):
    """Pages: Earnings intelligence."""
    pdf.add_page()
    _section_title(pdf, "INTELIGENCIA DE EARNINGS")

    earnings = data.get("earnings") or {}
    if earnings.get("error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 10, _s("Datos de earnings no disponibles"), align="C")
        return

    # Key metrics
    y = pdf.get_y()
    beat_rate = earnings.get("beat_rate") or 0
    avg_surprise = earnings.get("avg_surprise_pct") or 0
    sue = earnings.get("sue_score") or 0
    br_col = GREEN if beat_rate >= 0.75 else (AMBER if beat_rate >= 0.5 else RED)
    _metric_box(pdf, 10, y, 36, 20, "Beat Rate", f"{beat_rate:.0%}", br_col)
    _metric_box(pdf, 48, y, 36, 20, "Avg Surprise", f"{avg_surprise:.1f}%", NAVY)
    _metric_box(pdf, 86, y, 36, 20, "Revisiones", earnings.get("revision_direction", "N/A"), NAVY)
    _metric_box(pdf, 124, y, 36, 20, "SUE Score", f"{sue:.2f}", NAVY)
    _metric_box(pdf, 162, y, 36, 20, "PEAD", earnings.get("pead_signal", "N/A"), NAVY)
    pdf.set_y(y + 24)

    next_e = earnings.get("next_earnings", "N/A")
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 7, _s(f"Proximos Earnings: {next_e}"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Surprise history
    surprises = earnings.get("surprises", [])
    if surprises:
        _subsection(pdf, "Historial de Sorpresas de Earnings")
        headers = ["Fecha", "EPS Real", "Estimado", "Sorpresa %", "Beat"]
        rows = []
        for s in surprises[:8]:
            beat_icon = "[OK]" if s.get("beat") else "[X]"
            rows.append([
                s.get("date", ""), f"${s.get('actual', 0):.2f}",
                f"${s.get('estimate', 0):.2f}", f"{s.get('surprise_pct', 0):.1f}%",
                beat_icon,
            ])
        _render_table(pdf, headers, rows, [30, 30, 30, 30, 20])
        pdf.ln(3)

    # Growth estimates
    growth = earnings.get("growth_estimates", {})
    if growth:
        _subsection(pdf, "Estimaciones de Crecimiento")
        headers = ["Periodo", "Metrica", "Valor"]
        rows = []
        for period, metrics in growth.items():
            if isinstance(metrics, dict):
                for metric, val in metrics.items():
                    rows.append([str(period), str(metric), str(val)])
        if rows:
            _render_table(pdf, headers, rows[:12], [40, 50, 40])
            pdf.ln(3)

    # Accruals quality
    accruals = earnings.get("accruals", {})
    if accruals:
        _subsection(pdf, "Calidad de Ganancias (Accruals)")
        headers = ["Metrica", "Valor"]
        rows = [
            ["Net Income", _fmt_num(accruals.get("net_income", 0))],
            ["Operating Cash Flow", _fmt_num(accruals.get("operating_cf", 0))],
            ["Accruals Ratio", f"{accruals.get('accruals_ratio', 0):.4f}"],
            ["Calidad", accruals.get("quality", "N/A")],
        ]
        _render_table(pdf, headers, rows, [60, 50])


def _render_technical_section(pdf, data, charts):
    """Pages: Technical analysis with chart and indicators."""
    pdf.add_page()
    _section_title(pdf, "ANALISIS TECNICO")

    dp = data.get("data_pipeline") or {}
    indicators = dp.get("technical_indicators", {})

    # Technical chart
    if charts.get("technical"):
        _embed_image(pdf, charts["technical"], "Grafico de Analisis Tecnico Completo")

    # Indicator summary
    _subsection(pdf, "Resumen de Indicadores")
    headers = ["Indicador", "Valor", "Senal"]
    rows = []

    # RSI
    rsi_vals = indicators.get("rsi", [])
    if rsi_vals:
        latest_rsi = rsi_vals[-1].get("RSI", 50) if rsi_vals else 50
        # Usar abreviaturas para evitar cortes
        if latest_rsi > 70:
            rsi_signal = "Sobrecomp."  # Abreviado
        elif latest_rsi < 30:
            rsi_signal = "Sobreventa"
        else:
            rsi_signal = "Neutral"
        rows.append(["RSI (14)", f"{latest_rsi:.1f}", rsi_signal])

    # MACD
    macd_vals = indicators.get("macd", [])
    if macd_vals:
        latest = macd_vals[-1] if macd_vals else {}
        macd_v = latest.get("MACD", 0)
        signal_v = latest.get("MACD_Signal", 0)
        rows.append(["MACD", f"{macd_v:.2f}", "Alcista" if macd_v > signal_v else "Bajista"])
        rows.append(["MACD Sig.", f"{signal_v:.2f}", ""])  # Abreviado

    # SMAs
    for sma_key, sma_name in [("sma_20", "SMA 20"), ("sma_50", "SMA 50"), ("sma_200", "SMA 200")]:
        sma_vals = indicators.get(sma_key, [])
        if sma_vals:
            latest_sma = sma_vals[-1].get("SMA", 0) if sma_vals else 0
            price = dp.get("price", 0)
            signal = "Arriba" if price > latest_sma else "Abajo"  # Simplificado
            rows.append([sma_name, f"${latest_sma:.2f}", signal])

    # Bollinger Bands
    bb_vals = indicators.get("bbands", [])
    if bb_vals:
        latest_bb = bb_vals[-1] if bb_vals else {}
        upper = latest_bb.get("upper_band", 0)
        lower = latest_bb.get("lower_band", 0)
        rows.append(["BB Sup.", f"${upper:.2f}", ""])  # Abreviado
        rows.append(["BB Inf.", f"${lower:.2f}", ""])  # Abreviado
        rows.append(["BB Ancho", f"${upper - lower:.2f}", ""])

    if rows:
        _render_table(pdf, headers, rows, [40, 40, 40])


def _render_prediction_section(pdf, data, charts):
    """Pages: Price predictions with charts and scenarios."""
    pdf.add_page()
    _section_title(pdf, "PREDICCION DE PRECIOS (Monte Carlo)")

    pred30 = data.get("prediction_30d") or {}
    pred1y = data.get("prediction_1yr") or {}

    # 30-day prediction
    _subsection(pdf, "Prediccion a 30 Dias")
    if pred30.get("error"):
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 7, _s("Prediccion 30d no disponible"), new_x="LMARGIN", new_y="NEXT")
    else:
        if charts.get("prediction_30d"):
            _embed_image(pdf, charts["prediction_30d"])

        y = pdf.get_y()
        trend = pred30.get("trend", "N/A")
        pct = pred30.get("predicted_pct_change", 0)
        conf = pred30.get("confidence", "N/A")
        trend_col = GREEN if "Alcista" in str(trend) else (RED if "Bajista" in str(trend) else AMBER)
        _metric_box(pdf, 10, y, 58, 18, "Tendencia", trend, trend_col)
        _metric_box(pdf, 72, y, 58, 18, "Cambio Esperado", f"{pct:+.1f}%", trend_col)
        _metric_box(pdf, 134, y, 58, 18, "Confianza", conf, NAVY)
        pdf.set_y(y + 22)

        # Signals
        signals = pred30.get("signals", [])
        if signals:
            pdf.set_font("Helvetica", "", 7.5)
            pdf.set_text_color(*DARK)
            for s in signals[:5]:
                pdf.cell(0, 4, _s(f"  > {s}"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)

    # 1-year prediction
    _subsection(pdf, "Proyeccion a 1 Ano (3 Escenarios)")
    if pred1y.get("error"):
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 7, _s("Prediccion 1yr no disponible"), new_x="LMARGIN", new_y="NEXT")
    else:
        if charts.get("prediction_1yr"):
            _embed_image(pdf, charts["prediction_1yr"])

        scenarios = pred1y.get("scenarios", {})
        if scenarios:
            headers = ["Escenario", "Precio Final", "Cambio %"]
            rows = []
            for name, sc_data in scenarios.items():
                label = {"pessimistic": "Pesimista", "expected": "Esperado", "optimistic": "Optimista"}.get(name, name)
                rows.append([
                    label,
                    f"${sc_data.get('final_price', 0):,.2f}",
                    f"{sc_data.get('pct_change', 0):+.1f}%",
                ])
            _render_table(pdf, headers, rows, [50, 40, 40])


def _render_swot_section(pdf, data):
    """Full-page SWOT 2x2 matrix."""
    pdf.add_page()
    _section_title(pdf, "ANALISIS FODA (SWOT)")

    verdict = data.get("verdict") or {}
    swot = verdict.get("swot", {})
    
    # Si no hay SWOT, intentar generar uno básico desde los datos disponibles
    if not swot or not any(swot.get(k) for k in ["fortalezas", "oportunidades", "debilidades", "amenazas"]):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*AMBER)
        pdf.cell(0, 10, _s("Analisis FODA no disponible - Veredicto no generado correctamente"), align="C")
        pdf.ln(5)
        
        # Intentar mostrar datos básicos si existen
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*GRAY)
        pdf.multi_cell(0, 5, _s(
            "El analisis FODA requiere que el veredicto maestro se genere correctamente. "
            "Esto puede fallar si el prompt es demasiado largo o si hay problemas con el LLM. "
            "Revise la seccion de Veredicto para mas detalles."
        ))
        
        # Mostrar lo que tenemos del veredicto
        if verdict:
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*NAVY)
            pdf.cell(0, 6, _s("Datos parciales disponibles:"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*DARK)
            for key in ["recommendation", "confidence", "price_target_12m"]:
                if key in verdict and verdict[key]:
                    pdf.cell(0, 5, _s(f"  - {key}: {verdict[key]}"), new_x="LMARGIN", new_y="NEXT")
        return

    box_w = 88
    box_h = 85
    gap = 4
    x_left = 10
    x_right = x_left + box_w + gap
    y_top = pdf.get_y() + 3
    y_bottom = y_top + box_h + gap

    quadrants = [
        (x_left, y_top, "FORTALEZAS", swot.get("fortalezas", []), GREEN, GREEN_LIGHT),
        (x_right, y_top, "OPORTUNIDADES", swot.get("oportunidades", []), BLUE, BLUE_LIGHT),
        (x_left, y_bottom, "DEBILIDADES", swot.get("debilidades", []), AMBER, AMBER_LIGHT),
        (x_right, y_bottom, "AMENAZAS", swot.get("amenazas", []), RED, RED_LIGHT),
    ]

    for x, y, title, items, header_col, bg_col in quadrants:
        # Header bar
        pdf.set_fill_color(*header_col)
        pdf.rect(x, y, box_w, 10, style="F")
        pdf.set_xy(x, y)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*WHITE)
        pdf.cell(box_w, 10, _s(title), align="C")

        # Content area
        pdf.set_fill_color(*bg_col)
        pdf.rect(x, y + 10, box_w, box_h - 10, style="F")
        pdf.set_draw_color(*header_col)
        pdf.rect(x, y, box_w, box_h, style="D")

        pdf.set_xy(x + 3, y + 13)
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*DARK)

        # Mostrar items o mensaje de no disponible
        if items and len(items) > 0:
            for item in items[:6]:
                if pdf.get_y() < y + box_h - 6:
                    pdf.set_x(x + 3)
                    pdf.multi_cell(box_w - 6, 4.5, _s(f"  - {item}"))
                    pdf.ln(0.5)
        else:
            pdf.set_xy(x + 3, y + 13)
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(*GRAY)
            pdf.multi_cell(box_w - 6, 4.5, _s("No disponible"))

    pdf.set_y(y_bottom + box_h + 5)


def _render_verdict_section(pdf, data):
    """Final investment verdict page."""
    pdf.add_page()
    _section_title(pdf, "VEREDICTO DE INVERSION")

    verdict = data.get("verdict") or {}
    
    # Check if verdict exists and has data
    has_error = verdict.get("error") or not verdict
    has_recommendation = verdict.get("recommendation") and verdict.get("recommendation") != "N/A"
    
    if has_error and not has_recommendation:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(*RED)
        error_msg = verdict.get("error", "Veredicto no disponible - datos no generados")
        pdf.multi_cell(0, 6, _s(f"ERROR AL GENERAR VEREDICTO"))
        pdf.ln(3)
        
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(0, 5, _s(
            f"Detalles: {error_msg}\n\n"
            "El veredicto maestro requiere que todos los analisis se completen correctamente. "
            "Esto puede fallar si:\n"
            "  - El prompt es demasiado largo para el LLM (limite de tokens)\n"
            "  - Hay problemas de conectividad con el LLM\n"
            "  - El LLM retorna un formato JSON invalido\n\n"
            "Revise las secciones anteriores del informe para ver los analisis individuales."
        ))
        
        # Show what we have
        if verdict and len(verdict) > 1:  # More than just "error" key
            pdf.ln(5)
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*NAVY)
            pdf.cell(0, 6, _s("Datos parciales disponibles:"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*DARK)
            for key, value in verdict.items():
                if key != "error" and value:
                    display_val = str(value)[:100]
                    pdf.cell(0, 5, _s(f"  - {key}: {display_val}"), new_x="LMARGIN", new_y="NEXT")
        return

    # Large recommendation badge
    rec = verdict.get("recommendation", "N/A")
    if not rec or rec == "N/A":
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*AMBER)
        pdf.cell(0, 10, _s("Recomendacion no disponible en el veredicto"), align="C")
        pdf.ln(5)
    else:
        rec_col = _rec_color(rec)
        badge_w = 120
        badge_x = (210 - badge_w) / 2
        y = pdf.get_y()
        pdf.set_fill_color(*rec_col)
        pdf.rect(badge_x, y, badge_w, 18, style="F")
        pdf.set_xy(badge_x, y)
        pdf.set_font("Helvetica", "B", 18)
        pdf.set_text_color(*WHITE)
        pdf.cell(badge_w, 18, _s(rec), align="C")
        pdf.set_y(y + 22)

    # Confidence and target
    y = pdf.get_y()
    conf = verdict.get("confidence", 0)
    target = verdict.get("price_target_12m", 0)
    dp = data.get("data_pipeline") or {}
    price = dp.get("price", 0)
    upside = ((target - price) / price * 100) if price and target else 0

    _metric_box(pdf, 20, y, 50, 22, "Confianza", f"{conf}%", NAVY)
    _metric_box(pdf, 75, y, 55, 22, "Precio Objetivo 12m", f"${target:,.2f}" if target else "N/A", BLUE)
    _metric_box(pdf, 135, y, 50, 22, "Upside Potencial", f"{upside:+.1f}%" if upside else "N/A", GREEN if upside > 0 else RED)
    pdf.set_y(y + 28)

    # Investment thesis
    thesis = verdict.get("investment_thesis", "")
    if thesis:
        _subsection(pdf, "Tesis de Inversion")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(0, 4.5, _s(thesis))
        pdf.ln(4)

    # Bull vs Bear (side by side)
    bull = verdict.get("bull_case", "")
    bear = verdict.get("bear_case", "")
    if bull or bear:
        half_w = 88
        y = pdf.get_y()

        if bull:
            pdf.set_fill_color(*GREEN)
            pdf.rect(10, y, half_w, 8, style="F")
            pdf.set_xy(10, y)
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_text_color(*WHITE)
            pdf.cell(half_w, 8, _s("CASO ALCISTA (Bull)"), align="C")
            pdf.set_fill_color(*GREEN_LIGHT)
            pdf.rect(10, y + 8, half_w, 45, style="F")
            pdf.set_xy(12, y + 10)
            pdf.set_font("Helvetica", "", 7.5)
            pdf.set_text_color(*DARK)
            pdf.multi_cell(half_w - 4, 4, _s(bull))

        if bear:
            pdf.set_fill_color(*RED)
            pdf.rect(102, y, half_w, 8, style="F")
            pdf.set_xy(102, y)
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_text_color(*WHITE)
            pdf.cell(half_w, 8, _s("CASO BAJISTA (Bear)"), align="C")
            pdf.set_fill_color(*RED_LIGHT)
            pdf.rect(102, y + 8, half_w, 45, style="F")
            pdf.set_xy(104, y + 10)
            pdf.set_font("Helvetica", "", 7.5)
            pdf.set_text_color(*DARK)
            pdf.multi_cell(half_w - 4, 4, _s(bear))

        pdf.set_y(y + 57)

    # Key risks
    risks = verdict.get("key_risks", [])
    if risks:
        _subsection(pdf, "Riesgos Clave")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*DARK)
        for r in risks[:5]:
            pdf.cell(0, 5, _s(f"  [!] {r}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    # Key catalysts
    catalysts = verdict.get("key_catalysts", [])
    if catalysts:
        _subsection(pdf, "Catalizadores Clave")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*DARK)
        for c in catalysts[:5]:
            pdf.cell(0, 5, _s(f"  [+] {c}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    # Sector context
    sector = verdict.get("sector_context", "")
    if sector:
        _subsection(pdf, "Contexto Sectorial")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(0, 4.5, _s(sector))

    comp = verdict.get("competitive_position", "")
    if comp:
        pdf.ln(2)
        _subsection(pdf, "Posicion Competitiva")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(0, 4.5, _s(comp))




def _render_disclaimer(pdf):
    """Final disclaimer page."""
    pdf.add_page()
    _section_title(pdf, "DISCLAIMER LEGAL")

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*GRAY)

    disclaimers = [
        "AVISO LEGAL: Este informe es generado automaticamente con fines EXCLUSIVAMENTE informativos "
        "y educativos. NO constituye asesoramiento financiero, recomendacion de inversion, ni "
        "oferta de compra o venta de valores.",

        "INTELIGENCIA ARTIFICIAL: Los analisis y recomendaciones son generados por modelos de IA "
        "(LLM) que pueden contener inexactitudes, sesgos o errores. Los resultados NO deben ser "
        "la unica base para decisiones de inversion.",

        "DATOS: La informacion proviene de fuentes profesionales (Tiingo API) que se "
        "consideran confiables pero cuya exactitud no se garantiza. Los datos pueden estar "
        "desactualizados o ser incompletos.",

        "PREDICCIONES: Las proyecciones de precios se basan en modelos estadisticos (regresion "
        "polinomial) que NO pueden predecir el futuro. El rendimiento pasado NO garantiza "
        "resultados futuros.",

        "VALORACION DCF: El valor intrinseco calculado depende de supuestos (WACC, tasa de "
        "crecimiento terminal) que son estimaciones. Pequenos cambios en los supuestos pueden "
        "producir grandes variaciones en el resultado.",

        "RIESGO: Toda inversion conlleva riesgo de perdida parcial o total del capital. "
        "Consulte a un asesor financiero profesional antes de tomar decisiones de inversion.",
    ]

    for d in disclaimers:
        pdf.multi_cell(0, 4, _s(d))
        pdf.ln(3)

    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 5, _s(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  CAN SLIM Pro - Informe Maestro"), align="C")
    pdf.ln(3)
    pdf.cell(0, 5, _s("Powered by: Ollama + Tiingo API (Fundamentals, EOD, News)"), align="C")


def _render_social_sentiment_section(pdf, data):
    """Pages: Social Sentiment Analysis (Reddit/WSB/StockTwits/Yahoo/Fear&Greed)."""
    pdf.add_page()
    _section_title(pdf, "SENTIMENT EN REDES SOCIALES Y NOTICIAS")

    social = data.get("social_sentiment") or {}
    reddit = social.get("reddit", {}) or {}
    stocktwits = social.get("stocktwits", {}) or {}
    finnhub_news = social.get("finnhub_news", {}) or {}
    yahoo_news = social.get("yahoo_news", {}) or {}
    fear_greed = social.get("fear_greed", {}) or {}

    combined_sentiment = social.get("combined_sentiment", 50)
    combined_label = social.get("combined_label", "NEUTRAL")
    comb_col = GREEN if combined_sentiment >= 60 else (RED if combined_sentiment < 40 else AMBER)

    # ── Bloque 1: Combined Sentiment + Fear & Greed ──────────────────
    y = pdf.get_y()
    fg_val = fear_greed.get("value", "N/A")
    fg_label = fear_greed.get("label", "N/A")
    fg_col = GREEN if isinstance(fg_val, int) and fg_val <= 25 else (RED if isinstance(fg_val, int) and fg_val >= 75 else AMBER)

    _metric_box(pdf, 10, y, 55, 22, "Sentiment Combinado", f"{combined_sentiment:.0f}/100", comb_col)
    _metric_box(pdf, 67, y, 55, 22, "Veredicto", combined_label, comb_col)
    _metric_box(pdf, 124, y, 40, 22, "Fear & Greed", str(fg_val), fg_col)
    _metric_box(pdf, 166, y, 30, 22, "Mercado", fg_label[:10] if fg_label != "N/A" else "N/A", fg_col)
    pdf.set_y(y + 26)

    if fear_greed.get("interpretation") and not fear_greed.get("error"):
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*GRAY)
        pdf.multi_cell(0, 4, _s(f"Indice F&G: {fear_greed['interpretation']}"))
        pdf.ln(2)

    # ── Bloque 2: Reddit / WSB ───────────────────────────────────────
    _subsection(pdf, "Reddit / WallStreetBets")
    if not reddit.get("error") or reddit.get("mentions_7d", 0) > 0:
        mentions_24h = reddit.get("mentions_24h", 0)
        mentions_7d = reddit.get("mentions_7d", 0)
        sentiment_score = reddit.get("sentiment_score", 50)
        buzz_level = reddit.get("buzz_level", "N/A")
        trending = reddit.get("trending", False)
        sent_col = GREEN if sentiment_score >= 60 else (RED if sentiment_score < 40 else AMBER)

        y = pdf.get_y()
        _metric_box(pdf, 10, y, 38, 18, "Mentions 24h", str(mentions_24h), NAVY)
        _metric_box(pdf, 50, y, 38, 18, "Mentions 7d", str(mentions_7d), NAVY)
        _metric_box(pdf, 90, y, 38, 18, "Sentiment", f"{sentiment_score}/100", sent_col)
        _metric_box(pdf, 130, y, 38, 18, "Buzz Level", buzz_level, AMBER)
        _metric_box(pdf, 170, y, 26, 18, "Trending", "SI" if trending else "NO", GREEN if trending else GRAY)
        pdf.set_y(y + 22)

        key_phrases = reddit.get("key_phrases", [])
        if key_phrases:
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*DARK)
            pdf.cell(0, 5, _s("Key phrases: " + ", ".join(key_phrases[:8])), new_x="LMARGIN", new_y="NEXT")

        top_posts = reddit.get("top_posts", [])
        if top_posts:
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_text_color(*NAVY)
            pdf.cell(0, 5, _s(f"Top posts Reddit ({len(top_posts)} encontrados):"), new_x="LMARGIN", new_y="NEXT")
            for i, post in enumerate(top_posts[:4], 1):
                title_raw = post.get("title", "")
                sub = post.get("subreddit", "")
                score = post.get("score", 0)
                comments = post.get("comments", 0)
                created = post.get("created", "")[:10]
                # Truncate title to ~90 chars to fit on one line
                title_disp = (title_raw[:87] + "...") if len(title_raw) > 90 else title_raw
                pdf.set_font("Helvetica", "", 7.5)
                pdf.set_text_color(*DARK)
                pdf.multi_cell(0, 4, _s(f"  {i}. [{sub}] {title_disp}"))
                pdf.set_font("Helvetica", "I", 7)
                pdf.set_text_color(*GRAY)
                pdf.cell(0, 3.5, _s(f"     Score: {score} | Comments: {comments} | {created}"), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(*GRAY)
            pdf.multi_cell(0, 4.5, _s(
                "No se encontraron posts con mencion directa del ticker en Reddit. "
                "Este ticker puede ser de perfil institucional con bajo interes retail."
            ))
    else:
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*GRAY)
        pdf.multi_cell(0, 4.5, _s(
            "Datos de Reddit no disponibles. "
            + (reddit.get("error", "") or "Sin actividad detectada en la ultima semana.")
        ))
    pdf.ln(3)

    # ── Bloque 3: StockTwits ─────────────────────────────────────────
    _subsection(pdf, "StockTwits")
    if stocktwits and not stocktwits.get("error"):
        y = pdf.get_y()
        msgs = stocktwits.get("messages_count", 0)
        bull = stocktwits.get("bullish", 0)
        bear = stocktwits.get("bearish", 0)
        st_pct = stocktwits.get("sentiment_pct", 50)
        st_col = GREEN if st_pct > 60 else (RED if st_pct < 40 else AMBER)
        _metric_box(pdf, 10, y, 44, 18, "Mensajes", str(msgs), NAVY)
        _metric_box(pdf, 56, y, 44, 18, "Alcista", str(bull), GREEN)
        _metric_box(pdf, 102, y, 44, 18, "Bajista", str(bear), RED)
        _metric_box(pdf, 148, y, 44, 18, "Sentiment %", f"{st_pct:.1f}%", st_col)
        pdf.set_y(y + 22)
    else:
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 5, _s("StockTwits: " + (stocktwits.get("error", "Sin datos disponibles") or "Sin datos")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # ── Bloque 5: Tiingo News Sentiment ─────────────────────────────
    tiingo_news = social.get("tiingo_news", {}) or {}
    if tiingo_news and not tiingo_news.get("error"):
        if pdf.get_y() > 230:
            pdf.add_page()
        _subsection(pdf, "Tiingo News Sentiment")
        
        score_100 = tiingo_news.get("sentiment_score", 50)
        label = tiingo_news.get("label", "NEUTRAL")
        total_arts = tiingo_news.get("total", 0)
        
        # Tiingo doesn't provide buzz/bull/bear directly in this format easily, 
        # but we can use what we have.
        t_col = GREEN if score_100 >= 60 else (RED if score_100 < 40 else AMBER)

        y_pos = pdf.get_y()
        _metric_box(pdf, 10, y_pos, 45, 18, "Sentiment Score", f"{score_100:.1f}/100", t_col)
        _metric_box(pdf, 60, y_pos, 45, 18, "Veredicto", label, t_col)
        _metric_box(pdf, 110, y_pos, 45, 18, "Articulos Analizados", str(total_arts), NAVY)
        pdf.set_y(y_pos + 22)

        articles = tiingo_news.get("articles", [])
        if articles:
            pdf.ln(1)
            headers = ["Fecha", "Fuente", "Titular"]
            rows = []
            for n in articles[:5]:
                rows.append([
                    n.get("publishedDate", "")[:10],
                    (n.get("source", "") or "")[:15],
                    n.get("title", ""),
                ])
            _render_table(pdf, headers, rows, [22, 26, 138])
        pdf.ln(2)
    else:
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 5, _s("Tiingo news sentiment no disponible."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # ── Bloque 6: Interpretación global ──────────────────────────────
    if pdf.get_y() > 245:
        pdf.add_page()
    pdf.ln(2)
    _subsection(pdf, "Interpretacion Integrada")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(*DARK)

    interp = []
    mentions_24h = reddit.get("mentions_24h", 0)
    if mentions_24h > 100:
        interp.append(f"BUZZ EXTREMO en Reddit: {mentions_24h} menciones/24h — volatilidad elevada esperada.")
    elif mentions_24h > 20:
        interp.append(f"BUZZ MODERADO en Reddit: {mentions_24h} menciones/24h — interes retail notable.")
    elif mentions_24h < 5:
        interp.append("BAJO BUZZ RETAIL: Ticker de perfil institucional con minima actividad en redes sociales.")

    if fear_greed.get("value") and not fear_greed.get("error"):
        fg_int = fear_greed.get("value", 50)
        if fg_int >= 75:
            interp.append(f"CODICIA EXTREMA en mercado (F&G={fg_int}): Cautela — mercado puede estar sobrecomprado a nivel macro.")
        elif fg_int <= 25:
            interp.append(f"MIEDO EXTREMO en mercado (F&G={fg_int}): Oportunidad contrarian historica a nivel macro.")

    if yahoo_news.get("total", 0) > 0:
        y_bull = yahoo_news.get("bullish_count", 0)
        y_bear = yahoo_news.get("bearish_count", 0)
        y_total = yahoo_news.get("total", 0)
        if y_bull > y_bear * 2:
            interp.append(f"NOTICIAS MUY POSITIVAS ({y_bull}/{y_total} alcistas): Narrativa mediatica favorable.")
        elif y_bear > y_bull * 2:
            interp.append(f"NOTICIAS NEGATIVAS ({y_bear}/{y_total} bajistas): Presion mediatica adversa.")
        else:
            interp.append(f"NOTICIAS MIXTAS ({y_bull} alcistas / {y_bear} bajistas de {y_total} articulos).")

    if combined_sentiment >= 70:
        interp.append(f"SENTIMENT COMBINADO MUY POSITIVO ({combined_sentiment:.0f}/100): Confluence de senales favorables.")
    elif combined_sentiment < 35:
        interp.append(f"SENTIMENT COMBINADO NEGATIVO ({combined_sentiment:.0f}/100): Multiples fuentes muestran pesimismo.")
    else:
        interp.append(f"SENTIMENT COMBINADO NEUTRAL ({combined_sentiment:.0f}/100): Sin senales extremas de conviction.")

    interp_text = social.get("interpretation", "")
    if interp_text:
        interp.append(interp_text)

    for line in interp:
        pdf.multi_cell(0, 4.5, _s(f"  - {line}"))
        pdf.ln(1)


def _render_institutional_flow_section(pdf, data):
    """Pages: Institutional Flow Analysis."""
    pdf.add_page()
    _section_title(pdf, "FLUJO INSTITUCIONAL")

    institutional = data.get("institutional_flow") or {}
    holdings = institutional.get("institutional_holdings", {})
    
    if not institutional or (holdings.get("error") and not holdings.get("total_institutions")):
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(*AMBER)
        error_msg = holdings.get("error", "Datos institucionales no disponibles")
        pdf.multi_cell(0, 6, _s(f"AVISO: {error_msg}"))
        pdf.ln(3)
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*GRAY)
        pdf.multi_cell(0, 5, _s(
            "El analisis de flujo institucional requiere datos de holdings de Tiingo. "
            "Es posible que el ticker no tenga datos institucionales disponibles o "
            "que sea un ETF/fondo que no reporta esta informacion."
        ))
        return

    # Key metrics (even if partial data)
    y = pdf.get_y()
    total_inst = holdings.get("total_institutions", 0)
    pct_float = holdings.get("pct_float_held", 0)
    net_buying = holdings.get("net_buying", False)
    quality_score = holdings.get("quality_score", 0)
    concentration = holdings.get("concentration", "N/A")
    
    qual_col = GREEN if quality_score >= 70 else (AMBER if quality_score >= 40 else RED)
    
    _metric_box(pdf, 10, y, 36, 20, "Instituciones", str(total_inst), NAVY)
    _metric_box(pdf, 48, y, 36, 20, "% Float", f"{pct_float:.1f}%", NAVY)
    _metric_box(pdf, 86, y, 36, 20, "Net Buying", "SI" if net_buying else "NO", GREEN if net_buying else RED)
    _metric_box(pdf, 124, y, 36, 20, "Quality", f"{quality_score}/100", qual_col)
    _metric_box(pdf, 162, y, 36, 20, "Concentracion", concentration[:12], NAVY)
    pdf.set_y(y + 24)

    # Top holders
    top_holders = holdings.get("top_holders", [])
    if top_holders:
        _subsection(pdf, "Top 10 Holders Institucionales")
        headers = ["Institucion", "Shares", "% Out", "Valor"]
        rows = []
        for holder in top_holders[:10]:
            name = holder.get("name", "Unknown")[:35]
            shares = holder.get("shares", 0)
            pct_out = holder.get("pct_out", 0)
            value = holder.get("value", 0)
            rows.append([
                name,
                f"{shares:,}",
                f"{pct_out:.2f}%",
                _fmt_num(value),
            ])
        _render_table(pdf, headers, rows, [70, 40, 25, 30])
        pdf.ln(3)
    else:
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 6, _s("No hay datos de holders institucionales disponibles"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # Volume profile
    volume_profile = institutional.get("volume_profile", {})
    if volume_profile and not volume_profile.get("error"):
        _subsection(pdf, "Perfil de Volumen")
        y = pdf.get_y()
        avg_vol_10d = volume_profile.get("avg_volume_10d", 0)
        avg_vol_3m = volume_profile.get("avg_volume_3m", 0)
        vol_trend = volume_profile.get("volume_trend", "N/A")
        block_trades = volume_profile.get("large_block_trades", 0)
        dark_pool = volume_profile.get("dark_pool_estimate", 0)
        inst_activity = volume_profile.get("institutional_activity", "N/A")
        
        _metric_box(pdf, 10, y, 60, 18, "Avg Vol 10d", f"{avg_vol_10d:,}", NAVY)
        _metric_box(pdf, 72, y, 60, 18, "Avg Vol 3m", f"{avg_vol_3m:,}", NAVY)
        _metric_box(pdf, 134, y, 60, 18, "Trend", vol_trend[:15], AMBER)
        pdf.set_y(y + 22)
        
        y = pdf.get_y()
        _metric_box(pdf, 10, y, 60, 18, "Block Trades", str(block_trades), NAVY)
        _metric_box(pdf, 72, y, 60, 18, "Dark Pool %", f"{dark_pool:.1f}%", AMBER)
        _metric_box(pdf, 134, y, 60, 18, "Inst Activity", inst_activity[:15], GREEN if "ALTA" in inst_activity else GRAY)
        pdf.set_y(y + 22)

    # Options flow
    pc_ratio = None
    options_flow = institutional.get("options_flow", {})
    if options_flow and not options_flow.get("error"):
        _subsection(pdf, "Options Flow")
        y = pdf.get_y()
        pc_ratio = options_flow.get("put_call_ratio", 0)
        oi_calls = options_flow.get("open_interest_calls", 0)
        oi_puts = options_flow.get("open_interest_puts", 0)
        iv = options_flow.get("implied_volatility", 0)
        opt_sent = options_flow.get("options_sentiment", "N/A")
        unusual = options_flow.get("unusual_activity", False)
        
        pc_col = GREEN if pc_ratio < 0.7 else (RED if pc_ratio > 1.3 else AMBER)
        
        _metric_box(pdf, 10, y, 45, 18, "Put/Call", f"{pc_ratio:.2f}", pc_col)
        _metric_box(pdf, 57, y, 45, 18, "OI Calls", f"{oi_calls:,}", GREEN)
        _metric_box(pdf, 104, y, 45, 18, "OI Puts", f"{oi_puts:,}", RED)
        _metric_box(pdf, 151, y, 45, 18, "IV", f"{iv:.1f}%", AMBER)
        pdf.set_y(y + 22)
        
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 6, _s(f"Sentiment Opciones: {opt_sent}"), new_x="LMARGIN", new_y="NEXT")
        
        if unusual:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*RED)
            pdf.cell(0, 6, _s("UNUSUAL OPTIONS ACTIVITY DETECTADA"), new_x="LMARGIN", new_y="NEXT")

    # Overall signals
    signals = institutional.get("institutional_signals", [])
    overall_sent = institutional.get("overall_sentiment", "NEUTRAL")
    
    if signals:
        pdf.ln(3)
        _subsection(pdf, "Senales Institucionales")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*DARK)
        for signal in signals:
            pdf.multi_cell(0, 4.5, _s(f"  - {signal}"))
        
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 10)
        sent_col = GREEN if overall_sent == "ALCISTA" else (RED if overall_sent == "BAJISTA" else AMBER)
        pdf.set_text_color(*sent_col)
        pdf.cell(0, 7, _s(f"Sentiment General Institucional: {overall_sent}"), align="C", new_x="LMARGIN", new_y="NEXT")

    # Interpretation
    pdf.ln(3)
    _subsection(pdf, "Interpretacion")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*DARK)
    
    interp = []
    if pct_float > 70:
        interp.append(f"ALTA CONVICCION INSTITUCIONAL: {pct_float:.1f}% del float en manos institucionales. Menor volatilidad, soporte de precio.")
    
    if net_buying and quality_score > 70:
        interp.append(f"SMART MONEY ACUMULANDO: Net buying + Quality Score {quality_score}/100. Senal alcista de mediano plazo.")
    
    if pc_ratio and pc_ratio < 0.7:
        interp.append(f"SESGO ALCISTA EN OPCIONES: Put/Call {pc_ratio:.2f} indica institucionales apostando al alza.")
    elif pc_ratio and pc_ratio > 1.3:
        interp.append(f"SESGO BAJISTA EN OPCIONES: Put/Call {pc_ratio:.2f} indica cobertura o apuestas a la baja.")
    
    if dark_pool > 40:
        interp.append(f"DARK POOL ELEVADO: {dark_pool:.1f}% del volumen. Institucionales moviendo posiciones grandes.")

    if not interp:
        interp.append("Actividad institucional normal. Sin señales extremas detectadas.")
    
    for line in interp:
        pdf.multi_cell(0, 4.5, _s(f"  - {line}"))
        pdf.ln(1)


# ── Main generation function ─────────────────────────────────────────

def generate_master_pdf(master_data: dict, charts: dict) -> bytes:
    """
    Generate the complete Master Report PDF.

    Args:
        master_data: Output from run_master_report()
        charts: Dict of chart_name -> PNG bytes

    Returns:
        PDF as bytes
    """
    pdf = MasterReport()
    pdf._symbol = master_data.get("symbol", "")
    pdf._company = master_data.get("company_name", "")
    pdf.alias_nb_pages()

    _render_cover(pdf, master_data)
    _render_table_of_contents(pdf, master_data)
    _render_executive_summary(pdf, master_data)
    _render_company_profile(pdf, master_data)
    _render_canslim_section(pdf, master_data, charts)
    _render_fundamentals_section(pdf, master_data)
    _render_dcf_section(pdf, master_data, charts)
    _render_risk_section(pdf, master_data, charts)
    _render_health_section(pdf, master_data)
    _render_buffett_section(pdf, master_data)
    _render_forensic_section(pdf, master_data, charts)
    _render_earnings_section(pdf, master_data)
    _render_social_sentiment_section(pdf, master_data)
    _render_institutional_flow_section(pdf, master_data)
    _render_technical_section(pdf, master_data, charts)
    _render_prediction_section(pdf, master_data, charts)
    _render_swot_section(pdf, master_data)
    _render_verdict_section(pdf, master_data)
    _render_disclaimer(pdf)

    return bytes(pdf.output())
