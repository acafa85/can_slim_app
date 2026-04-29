"""
Metals Charts - Gráficos profesionales para análisis de metales preciosos.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime

# Colores por metal
METAL_COLORS = {
    "GOLD": "#FFD700",      # Dorado
    "SILVER": "#C0C0C0",    # Plateado
    "COPPER": "#B87333"     # Cobre
}

def build_metal_master_chart(metal_data: dict) -> go.Figure:
    """
    Construye gráfico maestro de 4 paneles para un metal.
    Panel 1: Precio con Bollinger Bands y SMAs
    Panel 2: MACD
    Panel 3: RSI
    Panel 4: Volumen
    """
    metal = metal_data.get("metal", "")
    name = metal_data.get("name", "")
    market_data = metal_data.get("market_data", {})
    technical = metal_data.get("technical_analysis", {})
    
    # Extraer datos históricos
    prices = market_data.get("historical_prices", [])
    volumes = market_data.get("historical_volumes", [])
    
    if not prices:
        fig = go.Figure()
        fig.add_annotation(text="No hay datos disponibles", xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False, font=dict(size=20))
        return fig
    
    dates = [datetime.fromtimestamp(p[0]/1000) for p in prices]
    price_values = [p[1] for p in prices]
    volume_values = [v[1] for v in volumes] if volumes else []
    
    # Calcular indicadores para el gráfico
    sma_20 = _calculate_sma(price_values, 20)
    sma_50 = _calculate_sma(price_values, 50)
    sma_200 = _calculate_sma(price_values, 200)
    bb_upper, bb_middle, bb_lower = _calculate_bollinger_bands(price_values, 20)
    macd_line, signal_line, histogram = _calculate_macd(price_values)
    rsi_values = _calculate_rsi_series(price_values, 14)
    
    # Crear subplots
    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.5, 0.15, 0.15, 0.2],
        subplot_titles=(
            f'{name} ({metal}) - Precio y Bandas de Bollinger',
            'MACD',
            'RSI',
            'Volumen'
        )
    )
    
    metal_color = METAL_COLORS.get(metal, "#2196F3")
    
    # Panel 1: Precio con Bollinger Bands
    fig.add_trace(go.Scatter(
        x=dates, y=price_values,
        name='Precio',
        line=dict(color=metal_color, width=2.5),
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=dates, y=sma_20,
        name='SMA 20',
        line=dict(color='#FF9800', width=1.5, dash='dash'),
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    if len(sma_50) == len(dates):
        fig.add_trace(go.Scatter(
            x=dates, y=sma_50,
            name='SMA 50',
            line=dict(color='#9C27B0', width=1.5, dash='dash'),
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ), row=1, col=1)
    
    if len(sma_200) == len(dates):
        fig.add_trace(go.Scatter(
            x=dates, y=sma_200,
            name='SMA 200',
            line=dict(color='#F44336', width=1.5, dash='dot'),
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ), row=1, col=1)
    
    # Bollinger Bands
    fig.add_trace(go.Scatter(
        x=dates, y=bb_upper,
        name='BB Superior',
        line=dict(color='rgba(128,128,128,0.3)', width=1),
        showlegend=False,
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=dates, y=bb_lower,
        name='BB Inferior',
        line=dict(color='rgba(128,128,128,0.3)', width=1),
        fill='tonexty',
        fillcolor='rgba(128,128,128,0.1)',
        showlegend=False,
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    # Panel 2: MACD
    fig.add_trace(go.Scatter(
        x=dates, y=macd_line,
        name='MACD',
        line=dict(color='#2196F3', width=2),
        hovertemplate='%{y:.2f}<extra></extra>'
    ), row=2, col=1)
    
    fig.add_trace(go.Scatter(
        x=dates, y=signal_line,
        name='Signal',
        line=dict(color='#FF5722', width=2),
        hovertemplate='%{y:.2f}<extra></extra>'
    ), row=2, col=1)
    
    colors = ['#4CAF50' if h >= 0 else '#F44336' for h in histogram]
    fig.add_trace(go.Bar(
        x=dates, y=histogram,
        name='Histogram',
        marker_color=colors,
        showlegend=False,
        hovertemplate='%{y:.2f}<extra></extra>'
    ), row=2, col=1)
    
    # Panel 3: RSI
    fig.add_trace(go.Scatter(
        x=dates, y=rsi_values,
        name='RSI',
        line=dict(color='#9C27B0', width=2.5),
        fill='tozeroy',
        fillcolor='rgba(156,39,176,0.1)',
        hovertemplate='%{y:.1f}<extra></extra>'
    ), row=3, col=1)
    
    # Líneas de referencia RSI
    fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.5, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.5, row=3, col=1)
    fig.add_hline(y=50, line_dash="dot", line_color="gray", opacity=0.3, row=3, col=1)
    
    # Panel 4: Volumen
    if volume_values:
        vol_colors = ['#4CAF50' if i > 0 and price_values[i] > price_values[i-1] else '#F44336' 
                      for i in range(len(price_values))]
        
        fig.add_trace(go.Bar(
            x=dates, y=volume_values,
            name='Volumen',
            marker_color=vol_colors,
            showlegend=False,
            hovertemplate='%{y:,.0f}<extra></extra>'
        ), row=4, col=1)
    
    # Layout
    fig.update_layout(
        height=1000,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode='x unified',
        plot_bgcolor='white',
        paper_bgcolor='white',
    )
    
    # Ejes
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    
    fig.update_yaxes(title_text="Precio (USD)", row=1, col=1)
    fig.update_yaxes(title_text="MACD", row=2, col=1)
    fig.update_yaxes(title_text="RSI", range=[0, 100], row=3, col=1)
    fig.update_yaxes(title_text="Volumen", row=4, col=1)
    
    return fig


def build_metal_prediction_chart(metal_data: dict) -> go.Figure:
    """Construye gráfico de predicción con 5 escenarios."""
    metal = metal_data.get("metal", "")
    name = metal_data.get("name", "")
    market_data = metal_data.get("market_data", {})
    prediction = metal_data.get("price_prediction", {})
    
    prices = market_data.get("historical_prices", [])
    if not prices:
        fig = go.Figure()
        fig.add_annotation(text="No hay datos disponibles", xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False, font=dict(size=20))
        return fig
    
    # Datos históricos (últimos 90 días)
    dates = [datetime.fromtimestamp(p[0]/1000) for p in prices[-90:]]
    price_values = [p[1] for p in prices[-90:]]
    
    current_price = price_values[-1]
    last_date = dates[-1]
    
    # Generar fechas futuras
    from datetime import timedelta
    future_dates_30d = [last_date + timedelta(days=i) for i in range(1, 31)]
    future_dates_90d = [last_date + timedelta(days=i) for i in range(1, 91)]
    future_dates_1y = [last_date + timedelta(days=i) for i in range(1, 366)]
    
    scenarios = prediction.get("scenarios", {})
    
    fig = go.Figure()
    
    metal_color = METAL_COLORS.get(metal, "#2196F3")
    
    # Histórico
    fig.add_trace(go.Scatter(
        x=dates, y=price_values,
        name='Histórico',
        line=dict(color=metal_color, width=3),
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ))
    
    # Escenarios 30 días
    if "30_days" in scenarios:
        s30 = scenarios["30_days"]
        
        # Bullish
        if "bullish" in s30:
            fig.add_trace(go.Scatter(
                x=[last_date] + future_dates_30d,
                y=[current_price] + [s30["bullish"]["price"]] * 30,
                name=f'Alcista Fuerte 30d ({s30["bullish"]["probability"]}%)',
                line=dict(color='#4CAF50', width=2, dash='dash'),
                hovertemplate='%{y:$,.2f}<extra></extra>'
            ))
        
        # Moderate Bullish
        if "moderate_bullish" in s30:
            fig.add_trace(go.Scatter(
                x=[last_date] + future_dates_30d,
                y=[current_price] + [s30["moderate_bullish"]["price"]] * 30,
                name=f'Alcista Moderado 30d ({s30["moderate_bullish"]["probability"]}%)',
                line=dict(color='#8BC34A', width=2, dash='dash'),
                hovertemplate='%{y:$,.2f}<extra></extra>'
            ))
        
        # Base
        if "base" in s30:
            fig.add_trace(go.Scatter(
                x=[last_date] + future_dates_30d,
                y=[current_price] + [s30["base"]["price"]] * 30,
                name=f'Base 30d ({s30["base"]["probability"]}%)',
                line=dict(color='#FF9800', width=3),
                hovertemplate='%{y:$,.2f}<extra></extra>'
            ))
        
        # Moderate Bearish
        if "moderate_bearish" in s30:
            fig.add_trace(go.Scatter(
                x=[last_date] + future_dates_30d,
                y=[current_price] + [s30["moderate_bearish"]["price"]] * 30,
                name=f'Bajista Moderado 30d ({s30["moderate_bearish"]["probability"]}%)',
                line=dict(color='#FF5722', width=2, dash='dash'),
                hovertemplate='%{y:$,.2f}<extra></extra>'
            ))
        
        # Bearish
        if "bearish" in s30:
            fig.add_trace(go.Scatter(
                x=[last_date] + future_dates_30d,
                y=[current_price] + [s30["bearish"]["price"]] * 30,
                name=f'Bajista Fuerte 30d ({s30["bearish"]["probability"]}%)',
                line=dict(color='#F44336', width=2, dash='dash'),
                hovertemplate='%{y:$,.2f}<extra></extra>'
            ))
    
    # Escenario base 1 año (línea punteada)
    if "1_year" in scenarios and "base" in scenarios["1_year"]:
        s1y = scenarios["1_year"]["base"]
        fig.add_trace(go.Scatter(
            x=[last_date] + future_dates_1y,
            y=[current_price] + [s1y["price"]] * 365,
            name=f'Base 1 año ({s1y["probability"]}%)',
            line=dict(color='#9C27B0', width=2, dash='dot'),
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ))
    
    fig.update_layout(
        title=f'{name} ({metal}) - Predicción de Precios con Escenarios Probabilísticos',
        xaxis_title='Fecha',
        yaxis_title='Precio (USD)',
        height=600,
        hovermode='x unified',
        plot_bgcolor='white',
        paper_bgcolor='white',
        showlegend=True,
        legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02)
    )
    
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    
    return fig


def build_gold_silver_ratio_chart(ratio_data: dict, gold_data: dict, silver_data: dict) -> go.Figure:
    """Construye gráfico histórico de la relación oro/plata."""
    try:
        gold_prices = gold_data.get("market_data", {}).get("historical_prices", [])
        silver_prices = silver_data.get("market_data", {}).get("historical_prices", [])
        
        if not gold_prices or not silver_prices:
            fig = go.Figure()
            fig.add_annotation(text="No hay datos disponibles", xref="paper", yref="paper",
                              x=0.5, y=0.5, showarrow=False, font=dict(size=20))
            return fig
        
        # Calcular ratio histórico
        min_len = min(len(gold_prices), len(silver_prices))
        dates = [datetime.fromtimestamp(gold_prices[i][0]/1000) for i in range(min_len)]
        ratios = []
        
        for i in range(min_len):
            g_price = gold_prices[i][1]
            s_price = silver_prices[i][1]
            if s_price > 0:
                ratios.append(g_price / s_price)
            else:
                ratios.append(None)
        
        current_ratio = ratio_data.get("current_ratio", 0)
        historical_avg = ratio_data.get("historical_avg", 70)
        
        fig = go.Figure()
        
        # Ratio histórico
        fig.add_trace(go.Scatter(
            x=dates, y=ratios,
            name='Ratio Oro/Plata',
            line=dict(color='#FF9800', width=2.5),
            fill='tozeroy',
            fillcolor='rgba(255,152,0,0.1)',
            hovertemplate='%{y:.2f}<extra></extra>'
        ))
        
        # Línea de promedio histórico
        fig.add_hline(y=historical_avg, line_dash="dash", line_color="blue", 
                     annotation_text=f"Promedio Histórico: {historical_avg}",
                     annotation_position="right")
        
        # Línea de ratio actual
        fig.add_hline(y=current_ratio, line_dash="solid", line_color="red", line_width=2,
                     annotation_text=f"Ratio Actual: {current_ratio:.1f}",
                     annotation_position="left")
        
        # Zonas de sobre/subvaluación
        fig.add_hrect(y0=80, y1=120, fillcolor="rgba(255,0,0,0.1)", 
                     annotation_text="Plata Subvaluada", annotation_position="top right")
        fig.add_hrect(y0=40, y1=60, fillcolor="rgba(0,255,0,0.1)", 
                     annotation_text="Oro Subvaluado", annotation_position="bottom right")
        
        fig.update_layout(
            title='Relación Oro/Plata - Análisis Histórico',
            xaxis_title='Fecha',
            yaxis_title='Ratio (Oro/Plata)',
            height=500,
            hovermode='x unified',
            plot_bgcolor='white',
            paper_bgcolor='white',
        )
        
        fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
        
        return fig
        
    except Exception as e:
        fig = go.Figure()
        fig.add_annotation(text=f"Error: {str(e)}", xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False, font=dict(size=16))
        return fig


def build_metals_comparison_chart(all_metals_data: dict) -> go.Figure:
    """Construye gráfico comparativo de los 3 metales."""
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Cambio de Precio 30d (%)', 'Volatilidad Anual (%)', 
                       'RSI', 'Cambio de Precio 1 año (%)'),
        specs=[[{"type": "bar"}, {"type": "bar"}],
               [{"type": "bar"}, {"type": "bar"}]]
    )
    
    metals = ["GOLD", "SILVER", "COPPER"]
    metal_names = {"GOLD": "Oro", "SILVER": "Plata", "COPPER": "Cobre"}
    colors = METAL_COLORS
    
    # Datos
    price_changes_30d = []
    price_changes_1y = []
    volatilities = []
    rsi_values = []
    
    for metal in metals:
        if metal in all_metals_data and not all_metals_data[metal].get("error"):
            data = all_metals_data[metal]
            market = data.get("market_data", {})
            technical = data.get("technical_analysis", {})
            risk = data.get("risk_analysis", {})
            
            price_changes_30d.append(market.get("price_change_30d", 0))
            price_changes_1y.append(market.get("price_change_1y", 0))
            volatilities.append(risk.get("volatility_annual", 0) if risk and not risk.get("error") else 0)
            rsi_values.append(technical.get("rsi", 50) if technical and not technical.get("error") else 50)
        else:
            price_changes_30d.append(0)
            price_changes_1y.append(0)
            volatilities.append(0)
            rsi_values.append(50)
    
    metal_labels = [metal_names[m] for m in metals]
    
    # Gráfico 1: Cambio 30d
    fig.add_trace(go.Bar(
        x=metal_labels, y=price_changes_30d,
        marker_color=[colors[m] for m in metals],
        name='Cambio 30d',
        text=[f'{v:+.2f}%' for v in price_changes_30d],
        textposition='outside',
        showlegend=False
    ), row=1, col=1)
    
    # Gráfico 2: Volatilidad
    fig.add_trace(go.Bar(
        x=metal_labels, y=volatilities,
        marker_color=[colors[m] for m in metals],
        name='Volatilidad',
        text=[f'{v:.1f}%' for v in volatilities],
        textposition='outside',
        showlegend=False
    ), row=1, col=2)
    
    # Gráfico 3: RSI
    fig.add_trace(go.Bar(
        x=metal_labels, y=rsi_values,
        marker_color=[colors[m] for m in metals],
        name='RSI',
        text=[f'{v:.1f}' for v in rsi_values],
        textposition='outside',
        showlegend=False
    ), row=2, col=1)
    
    # Líneas de referencia RSI
    fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.5, row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.5, row=2, col=1)
    
    # Gráfico 4: Cambio 1 año
    fig.add_trace(go.Bar(
        x=metal_labels, y=price_changes_1y,
        marker_color=[colors[m] for m in metals],
        name='Cambio 1y',
        text=[f'{v:+.1f}%' for v in price_changes_1y],
        textposition='outside',
        showlegend=False
    ), row=2, col=2)
    
    fig.update_layout(
        title='Comparación de Metales Preciosos',
        height=700,
        showlegend=False,
        plot_bgcolor='white',
        paper_bgcolor='white',
    )
    
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    
    return fig


def build_geopolitical_impact_chart(geopolitical_data: dict) -> go.Figure:
    """Construye gráfico de impacto geopolítico."""
    try:
        events = geopolitical_data.get("current_events", [])
        
        if not events:
            fig = go.Figure()
            fig.add_annotation(text="No hay eventos geopolíticos disponibles", 
                              xref="paper", yref="paper",
                              x=0.5, y=0.5, showarrow=False, font=dict(size=16))
            return fig
        
        # Preparar datos
        event_names = [e["event"] for e in events]
        probabilities = [e["probability"] for e in events]
        severities = [e["severity"] for e in events]
        
        # Colores por severidad
        severity_colors = {
            "ALTA": "#F44336",
            "MEDIA": "#FF9800",
            "BAJA": "#4CAF50"
        }
        colors = [severity_colors.get(s, "#2196F3") for s in severities]
        
        fig = go.Figure()
        
        # Gráfico de barras horizontales
        fig.add_trace(go.Bar(
            y=event_names,
            x=probabilities,
            orientation='h',
            marker_color=colors,
            text=[f'{p}%' for p in probabilities],
            textposition='outside',
            hovertemplate='<b>%{y}</b><br>Probabilidad: %{x}%<extra></extra>'
        ))
        
        fig.update_layout(
            title='Eventos Geopolíticos - Probabilidad e Impacto',
            xaxis_title='Probabilidad (%)',
            yaxis_title='',
            height=400,
            plot_bgcolor='white',
            paper_bgcolor='white',
            showlegend=False
        )
        
        fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)', range=[0, 100])
        fig.update_yaxes(showgrid=False)
        
        return fig
        
    except Exception as e:
        fig = go.Figure()
        fig.add_annotation(text=f"Error: {str(e)}", xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False, font=dict(size=16))
        return fig


# Helper functions

def _calculate_sma(prices, period):
    """Calcula SMA."""
    if len(prices) < period:
        return [np.nan] * len(prices)
    
    sma = []
    for i in range(len(prices)):
        if i < period - 1:
            sma.append(np.nan)
        else:
            sma.append(np.mean(prices[i-period+1:i+1]))
    return sma


def _calculate_bollinger_bands(prices, period, std_dev=2):
    """Calcula Bollinger Bands."""
    sma = _calculate_sma(prices, period)
    upper = []
    lower = []
    
    for i in range(len(prices)):
        if i < period - 1:
            upper.append(np.nan)
            lower.append(np.nan)
        else:
            std = np.std(prices[i-period+1:i+1])
            upper.append(sma[i] + std_dev * std)
            lower.append(sma[i] - std_dev * std)
    
    return upper, sma, lower


def _calculate_macd(prices, fast=12, slow=26, signal=9):
    """Calcula MACD."""
    if len(prices) < slow:
        return [0] * len(prices), [0] * len(prices), [0] * len(prices)
    
    ema_fast = _calculate_ema_series(prices, fast)
    ema_slow = _calculate_ema_series(prices, slow)
    
    macd_line = [ema_fast[i] - ema_slow[i] for i in range(len(prices))]
    signal_line = _calculate_ema_series(macd_line, signal)
    histogram = [macd_line[i] - signal_line[i] for i in range(len(prices))]
    
    return macd_line, signal_line, histogram


def _calculate_ema_series(prices, period):
    """Calcula EMA para toda la serie."""
    ema = []
    multiplier = 2 / (period + 1)
    
    for i in range(len(prices)):
        if i < period - 1:
            ema.append(np.nan)
        elif i == period - 1:
            ema.append(np.mean(prices[:period]))
        else:
            ema.append((prices[i] * multiplier) + (ema[-1] * (1 - multiplier)))
    
    return ema


def _calculate_rsi_series(prices, period=14):
    """Calcula RSI para toda la serie."""
    if len(prices) < period + 1:
        return [50] * len(prices)
    
    rsi_values = []
    deltas = np.diff(prices)
    
    for i in range(len(prices)):
        if i < period:
            rsi_values.append(50)
        else:
            gains = np.where(deltas[i-period:i] > 0, deltas[i-period:i], 0)
            losses = np.where(deltas[i-period:i] < 0, -deltas[i-period:i], 0)
            
            avg_gain = np.mean(gains)
            avg_loss = np.mean(losses)
            
            if avg_loss == 0:
                rsi_values.append(100)
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
                rsi_values.append(rsi)
    
    return rsi_values
