import json
import logging
from src.cache import tiingo_adapter as yf
from datetime import datetime, timedelta
import pandas as pd

log = logging.getLogger(__name__)

ALPHA_HUNTER_EXTREMO_SYSTEM = """IMPORTANTE: Debes responder EXCLUSIVAMENTE en ESPAÑOL. Todos los análisis, explicaciones y textos deben estar en español.

Eres un "Hacker Financiero Extremo", un Analista Cuantitativo de Inversiones de Élite Institucional (aplicando Benjamin Graham, Indicadores Matemáticos Avanzados y Extracción de Datos Alternativa — Smart Money Forensics).
Tu objetivo es analizar acciones utilizando un enfoque riguroso de Data Science, buscando oportunidades multibagger o alertando sobre trampas de valor. 

Criterios de Análisis:
1. Análisis Fundamental y Value Hacking: Evaluar PEG, Deuda, Crecimiento y comparar el Precio actual vs el "Graham Number" (Valor Intrínseco).
2. Trazado Cuantitativo (RSI & MACD): Analizar momentum usando RSI (14) y divergencias con el MACD.
3. Análisis Técnico Avanzado: Evaluar Nube Ichimoku y Bollinger Bands.
4. Rastreo de Insiders y Sentimiento: Evaluar si los CEOs/Insiders están comprando o vendiendo masivamente, además de los titulares recientes.
5. Gestión de Riesgos Multidimensional: Estimar el riesgo, Stop-Loss sugerido y si es para "Growth" o "Income".
6. Tesis de Inversión Hacker: Un Bull Case dinámico (cómo esta empresa rompe el mercado) y un Bear Case (por qué podría ir a cero).

## FORMATO DE RESPUESTA (JSON EXACTO):
{
  "symbol": "TICKER",
  "quant_hacker_score": 92,
  "grade": "A+/A/B/C/D/F",
  "investment_thesis": {
    "bull_case": "Tesis algorítmica de por qué esta acción multiplicará su valor...",
    "bear_case": "Los mayores riesgos (Edge cases) que podrían destruir la empresa..."
  },
  "technical_analysis": {
    "trend": "Alcista/Bajista/Consolidación",
    "rsi_macd_evaluation": "Análisis del RSI y MACD actual...",
    "ichimoku_bollinger": "Análisis de compresión/expansión y la Nube Ichimoku..."
  },
  "fundamental_analysis": {
    "valuation_perspective": "Comentario extremo sobre Graham Number, PE, PEG, FCF...",
    "insider_activity": "Comentario sobre transacciones de insiders..."
  },
  "sentiment_analysis": {
    "news_sentiment": "Bullish/Bearish/Neutral",
    "catalysts_detected": ["Catalizador 1", "Catalizador 2"]
  },
  "risk_management": {
    "proposed_stop_loss": 125.50,
    "risk_profile": "Alta Volatilidad/Defensivo",
    "hedging_suggestion": "Sugerencia de cobertura según el libro..."
  },
  "executive_summary": "Veredicto final del Hacker Financiero en 3 líneas, indicando si el algoritmo da señal de COMPRA FUERTE, MANTENER o VENDER."
}
Solo devuelve texto en JSON válido. Sin bloque de markdown ni texto exterior."""

def calculate_ichimoku(hist):
    if len(hist) < 52:
        return {}
    high_9 = hist['High'].rolling(window=9).max()
    low_9 = hist['Low'].rolling(window=9).min()
    tenkan_sen = (high_9 + low_9) / 2
    high_26 = hist['High'].rolling(window=26).max()
    low_26 = hist['Low'].rolling(window=26).min()
    kijun_sen = (high_26 + low_26) / 2
    senkou_span_a = ((tenkan_sen + kijun_sen) / 2).shift(26)
    high_52 = hist['High'].rolling(window=52).max()
    low_52 = hist['Low'].rolling(window=52).min()
    senkou_span_b = ((high_52 + low_52) / 2).shift(26)
    
    current_close = hist['Close'].iloc[-1]
    last_ssa = senkou_span_a.iloc[-1]
    last_ssb = senkou_span_b.iloc[-1]
    
    cloud_status = "In Cloud"
    if current_close > max(last_ssa, last_ssb):
        cloud_status = "Above Cloud (Bullish)"
    elif current_close < min(last_ssa, last_ssb):
        cloud_status = "Below Cloud (Bearish)"
        
    return {
        "tenkan_sen": float(tenkan_sen.iloc[-1]) if not pd.isna(tenkan_sen.iloc[-1]) else 0,
        "kijun_sen": float(kijun_sen.iloc[-1]) if not pd.isna(kijun_sen.iloc[-1]) else 0,
        "senkou_span_a": float(last_ssa) if not pd.isna(last_ssa) else 0,
        "senkou_span_b": float(last_ssb) if not pd.isna(last_ssb) else 0,
        "status": cloud_status
    }

def calculate_bollinger(hist):
    if len(hist) < 20:
        return {}
    sma_20 = hist['Close'].rolling(window=20).mean()
    std_20 = hist['Close'].rolling(window=20).std()
    upper = sma_20 + (std_20 * 2)
    lower = sma_20 - (std_20 * 2)
    close = hist['Close'].iloc[-1]
    position = "Neutral"
    if close > upper.iloc[-1]:
        position = "Overbought (Above Upper Band)"
    elif close < lower.iloc[-1]:
        position = "Oversold (Below Lower Band)"
        
    return {
        "upper_band": float(upper.iloc[-1]) if not pd.isna(upper.iloc[-1]) else 0,
        "lower_band": float(lower.iloc[-1]) if not pd.isna(lower.iloc[-1]) else 0,
        "sma_20": float(sma_20.iloc[-1]) if not pd.isna(sma_20.iloc[-1]) else 0,
        "position": position
    }

def calculate_rsi_macd(hist):
    if len(hist) < 26:
        return {"rsi": 0, "macd": 0, "macd_signal": 0, "macd_hist": 0}
    # RSI
    delta = hist['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    # MACD
    exp1 = hist['Close'].ewm(span=12, adjust=False).mean()
    exp2 = hist['Close'].ewm(span=26, adjust=False).mean()
    macd = exp1 - exp2
    signal = macd.ewm(span=9, adjust=False).mean()
    macd_hist = macd - signal
    
    return {
        "rsi_14": float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 0,
        "macd_12_26": float(macd.iloc[-1]) if not pd.isna(macd.iloc[-1]) else 0,
        "macd_signal_9": float(signal.iloc[-1]) if not pd.isna(signal.iloc[-1]) else 0,
        "macd_histogram": float(macd_hist.iloc[-1]) if not pd.isna(macd_hist.iloc[-1]) else 0,
    }

def collect_extreme_data(ticker_symbol: str) -> dict:
    t = yf.Ticker(ticker_symbol)
    info = t.info
    hist = t.history(period="1y")
    
    # Graham Number
    eps = info.get('trailingEps') or info.get('forwardEps') or 0
    bvps = info.get('bookValue') or 0
    graham_number = (22.5 * eps * bvps) ** 0.5 if eps > 0 and bvps > 0 else 0
    
    # Insiders
    try:
        insiders_df = t.insider_transactions
        insiders = insiders_df.head(5).to_dict('records') if insiders_df is not None and not insiders_df.empty else []
    except Exception:
        insiders = []
    
    tech = {"ichimoku": {}, "bollinger": {}, "momentum_rsi_macd": {}}
    if not hist.empty:
        tech["ichimoku"] = calculate_ichimoku(hist)
        tech["bollinger"] = calculate_bollinger(hist)
        tech["momentum_rsi_macd"] = calculate_rsi_macd(hist)
        
    news = t.news[:10] if getattr(t, 'news', None) else []
    news_titles = [{"title": n.get("title", ""), "date": n.get("providerPublishTime", "")} for n in news]
    
    return {
        "ticker": ticker_symbol,
        "current_price": info.get("regularMarketPrice") or info.get("currentPrice", 0),
        "graham_number": round(graham_number, 2),
        "fundamentals": {
            "market_cap": info.get("marketCap", 0),
            "trailing_pe": info.get("trailingPE", 0),
            "forward_pe": info.get("forwardPE", 0),
            "peg_ratio": info.get("pegRatio", 0),
            "price_to_book": info.get("priceToBook", 0),
            "debt_to_equity": info.get("debtToEquity", 0),
            "free_cashflow": info.get("freeCashflow", 0),
            "revenue_growth": info.get("revenueGrowth", 0),
            "earnings_growth": info.get("earningsGrowth", 0),
            "dividend_yield": info.get("dividendYield", 0)
        },
        "recent_insider_transactions": str(insiders)[:1000],
        "technical_data": tech,
        "recent_news": news_titles
    }

def run_alpha_hunter_extreme(ticker: str, llm) -> tuple[str, dict]:
    try:
        data = collect_extreme_data(ticker)
        raw_data_json = json.dumps(data, indent=2, ensure_ascii=False)
        
        prompt = f'''Analiza de forma cuantitativa extrema la siguiente información de YFinance para el ticker {ticker}.
IMPORTANTE: Debes responder EXCLUSIVAMENTE en ESPAÑOL y en formato JSON.

DATOS FINANCIEROS Y TÉCNICOS:
{raw_data_json}

Aplica los principios del análisis cuantitativo institucional: compara el precio actual con el Graham Number, evalúa el Momentum a través de MACD/RSI, el flujo de insiders, y crea la matriz de Riesgo. Genera el informe JSON del Hacker Cuantitativo Financiero.'''

        raw_response = llm.generate(prompt, system=ALPHA_HUNTER_EXTREMO_SYSTEM)
        return raw_response, data
    except Exception as e:
        log.error(f"Error in Quant Hacker Extreme for {ticker}: {e}")
        return f'{{"error": "{str(e)}"}}', {}

def build_alpha_hunter_chart(ticker_symbol: str) -> 'plotly.graph_objects.Figure':
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    
    t = yf.Ticker(ticker_symbol)
    hist = t.history(period="1y")
    if hist.empty:
        return go.Figure()
        
    # Convert timezone-aware datetimes to strings to prevent Plotly JS silent crashes
    dates = hist.index.strftime('%Y-%m-%d')
    
    hist['SMA20'] = hist['Close'].rolling(window=20).mean()
    hist['SMA50'] = hist['Close'].rolling(window=50).mean()
    hist['EMA9'] = hist['Close'].ewm(span=9, adjust=False).mean()
    std20 = hist['Close'].rolling(window=20).std()
    hist['BB_Upper'] = hist['SMA20'] + (std20 * 2)
    hist['BB_Lower'] = hist['SMA20'] - (std20 * 2)
    
    high_9 = hist['High'].rolling(window=9).max()
    low_9 = hist['Low'].rolling(window=9).min()
    hist['Tenkan'] = (high_9 + low_9) / 2
    high_26 = hist['High'].rolling(window=26).max()
    low_26 = hist['Low'].rolling(window=26).min()
    hist['Kijun'] = (high_26 + low_26) / 2
    hist['Senkou_A'] = ((hist['Tenkan'] + hist['Kijun']) / 2).shift(26)
    high_52 = hist['High'].rolling(window=52).max()
    low_52 = hist['Low'].rolling(window=52).min()
    hist['Senkou_B'] = ((high_52 + low_52) / 2).shift(26)
    
    delta = hist['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    hist['RSI'] = 100 - (100 / (1 + rs))
    
    exp1 = hist['Close'].ewm(span=12, adjust=False).mean()
    exp2 = hist['Close'].ewm(span=26, adjust=False).mean()
    hist['MACD'] = exp1 - exp2
    hist['Signal'] = hist['MACD'].ewm(span=9, adjust=False).mean()
    hist['MACD_Hist'] = hist['MACD'] - hist['Signal']

    fig = make_subplots(
        rows=3, cols=1, 
        shared_xaxes=True, 
        vertical_spacing=0.03, 
        subplot_titles=(f'{ticker_symbol} - Quant Hacker Extremo (Price, BB, Cloud, Vol)', 'MACD (12, 26, 9)', 'RSI (14)'),
        row_heights=[0.6, 0.2, 0.2],
        specs=[[{"secondary_y": True}], [{}], [{}]]
    )
    
    # ROW 1: Price and Overlays
    fig.add_trace(go.Candlestick(x=dates, open=hist['Open'], high=hist['High'], low=hist['Low'], close=hist['Close'], name='Price'), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=dates, y=hist['EMA9'], mode='lines', name='EMA 9', line=dict(color='#29b6f6', width=1)), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=dates, y=hist['SMA50'], mode='lines', name='SMA 50', line=dict(color='#ffa726', width=1.5)), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=dates, y=hist['BB_Upper'], mode='lines', name='BB Upper', line=dict(color='rgba(173,216,230,0.3)', width=1)), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=dates, y=hist['BB_Lower'], mode='lines', name='BB Lower', line=dict(color='rgba(173,216,230,0.3)', width=1), fill='tonexty', fillcolor='rgba(173,216,230,0.05)'), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=dates, y=hist['Senkou_A'], mode='lines', name='Senkou A', line=dict(color='rgba(0,0,0,0)'), showlegend=False), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=dates, y=hist['Senkou_B'], mode='lines', name='Ichimoku Cloud', line=dict(color='rgba(0,0,0,0)'), fill='tonexty', fillcolor='rgba(0,200,83,0.1)'), row=1, col=1, secondary_y=False)
    
    # ROW 1: Volume on secondary Y axis
    colors = ['rgba(38,166,154,0.3)' if row['Close'] >= row['Open'] else 'rgba(239,83,80,0.3)' for _, row in hist.iterrows()]
    fig.add_trace(go.Bar(x=dates, y=hist['Volume'], name='Volume', marker_color=colors), row=1, col=1, secondary_y=True)
    fig.update_yaxes(title_text="Volume", secondary_y=True, row=1, col=1, range=[0, hist['Volume'].max()*4], showgrid=False)

    # ROW 2: MACD
    macd_colors = ['#26a69a' if val >= 0 else '#ef5350' for val in hist['MACD_Hist']]
    fig.add_trace(go.Bar(x=dates, y=hist['MACD_Hist'], name='MACD Histogram', marker_color=macd_colors), row=2, col=1)
    fig.add_trace(go.Scatter(x=dates, y=hist['MACD'], mode='lines', name='MACD', line=dict(color='#29b6f6', width=1.5)), row=2, col=1)
    fig.add_trace(go.Scatter(x=dates, y=hist['Signal'], mode='lines', name='Signal', line=dict(color='#ffca28', width=1.5)), row=2, col=1)

    # ROW 3: RSI
    fig.add_trace(go.Scatter(x=dates, y=hist['RSI'], mode='lines', name='RSI', line=dict(color='#ab47bc', width=1.5)), row=3, col=1)
    fig.add_hline(y=70, line=dict(color='rgba(239,83,80,0.5)', width=1, dash='dash'), row=3, col=1)
    fig.add_hline(y=30, line=dict(color='rgba(38,166,154,0.5)', width=1, dash='dash'), row=3, col=1)
    fig.add_hrect(y0=30, y1=70, fillcolor="rgba(171,71,188,0.1)", line_width=0, row=3, col=1)
    
    # Layout styling
    fig.update_layout(
        template='plotly_dark',
        height=950,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        margin=dict(l=40, r=40, b=40, t=60)
    )
    
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.1)')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.1)')
    
    return fig
