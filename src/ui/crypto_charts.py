"""
Crypto Charts - Gráficos avanzados para análisis de criptomonedas.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime

def build_crypto_master_chart(crypto_data: dict) -> go.Figure:
    """
    Construye gráfico maestro de 4 paneles para una criptomoneda.
    Panel 1: Precio con Bollinger Bands y SMAs
    Panel 2: MACD
    Panel 3: RSI
    Panel 4: Volumen
    """
    symbol = crypto_data.get("symbol", "")
    market_data = crypto_data.get("market_data", {})
    technical = crypto_data.get("technical_analysis", {})
    
    # Extraer datos históricos
    prices = market_data.get("historical_prices", [])
    volumes = market_data.get("historical_volumes", [])
    
    if not prices:
        # Gráfico vacío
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
            f'{symbol} - Precio y Bandas de Bollinger',
            'MACD',
            'RSI',
            'Volumen'
        )
    )
    
    # Panel 1: Precio con Bollinger Bands
    fig.add_trace(go.Scatter(
        x=dates, y=price_values,
        name='Precio',
        line=dict(color='#2196F3', width=2),
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=dates, y=sma_20,
        name='SMA 20',
        line=dict(color='#FF9800', width=1, dash='dash'),
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    if len(sma_50) == len(dates):
        fig.add_trace(go.Scatter(
            x=dates, y=sma_50,
            name='SMA 50',
            line=dict(color='#9C27B0', width=1, dash='dash'),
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
        line=dict(color='#2196F3', width=1.5),
        hovertemplate='%{y:.2f}<extra></extra>'
    ), row=2, col=1)
    
    fig.add_trace(go.Scatter(
        x=dates, y=signal_line,
        name='Signal',
        line=dict(color='#FF5722', width=1.5),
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
        line=dict(color='#9C27B0', width=2),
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


def build_crypto_prediction_chart(crypto_data: dict) -> go.Figure:
    """Construye gráfico de predicción de precios con escenarios."""
    symbol = crypto_data.get("symbol", "")
    market_data = crypto_data.get("market_data", {})
    prediction = crypto_data.get("price_prediction", {})
    
    prices = market_data.get("historical_prices", [])
    if not prices:
        fig = go.Figure()
        fig.add_annotation(text="No hay datos disponibles", xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False, font=dict(size=20))
        return fig
    
    # Datos históricos (últimos 30 días)
    dates = [datetime.fromtimestamp(p[0]/1000) for p in prices[-30:]]
    price_values = [p[1] for p in prices[-30:]]
    
    current_price = price_values[-1]
    last_date = dates[-1]
    
    # Generar fechas futuras
    from datetime import timedelta
    future_dates_7d = [last_date + timedelta(days=i) for i in range(1, 8)]
    future_dates_30d = [last_date + timedelta(days=i) for i in range(1, 31)]
    future_dates_90d = [last_date + timedelta(days=i) for i in range(1, 91)]
    
    # Escenarios
    scenarios = prediction.get("scenarios", {})
    
    fig = go.Figure()
    
    # Histórico
    fig.add_trace(go.Scatter(
        x=dates, y=price_values,
        name='Histórico',
        line=dict(color='#2196F3', width=2),
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ))
    
    # Predicción 7 días
    if "7_days" in scenarios:
        pred_7d = scenarios["7_days"]
        fig.add_trace(go.Scatter(
            x=[last_date] + future_dates_7d,
            y=[current_price] + [pred_7d["realistic"]] * 7,
            name='Predicción 7d',
            line=dict(color='#4CAF50', width=2, dash='dash'),
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ))
    
    # Predicción 30 días con banda
    if "30_days" in scenarios:
        pred_30d = scenarios["30_days"]
        fig.add_trace(go.Scatter(
            x=[last_date] + future_dates_30d,
            y=[current_price] + [pred_30d["optimistic"]] * 30,
            name='Escenario Optimista',
            line=dict(color='rgba(76,175,80,0.3)', width=1),
            showlegend=False,
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ))
        
        fig.add_trace(go.Scatter(
            x=[last_date] + future_dates_30d,
            y=[current_price] + [pred_30d["realistic"]] * 30,
            name='Predicción 30d (Realista)',
            line=dict(color='#FF9800', width=2, dash='dash'),
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ))
        
        fig.add_trace(go.Scatter(
            x=[last_date] + future_dates_30d,
            y=[current_price] + [pred_30d["pessimistic"]] * 30,
            name='Escenario Pesimista',
            line=dict(color='rgba(244,67,54,0.3)', width=1),
            fill='tonexty',
            fillcolor='rgba(255,152,0,0.1)',
            showlegend=False,
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ))
    
    # Predicción 90 días
    if "90_days" in scenarios:
        pred_90d = scenarios["90_days"]
        fig.add_trace(go.Scatter(
            x=[last_date] + future_dates_90d,
            y=[current_price] + [pred_90d["realistic"]] * 90,
            name='Predicción 90d',
            line=dict(color='#9C27B0', width=2, dash='dot'),
            hovertemplate='%{y:$,.2f}<extra></extra>'
        ))
    
    fig.update_layout(
        title=f'{symbol} - Predicción de Precios',
        xaxis_title='Fecha',
        yaxis_title='Precio (USD)',
        height=500,
        hovermode='x unified',
        plot_bgcolor='white',
        paper_bgcolor='white',
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    
    return fig


def build_crypto_comparison_chart(all_crypto_data: dict) -> go.Figure:
    """Construye gráfico comparativo de las 3 criptomonedas."""
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Cambio de Precio 24h (%)', 'Market Cap', 'RSI', 'Volatilidad Anual (%)'),
        specs=[[{"type": "bar"}, {"type": "bar"}],
               [{"type": "bar"}, {"type": "bar"}]]
    )
    
    symbols = ["BTC", "ETH", "SOL"]
    colors = {"BTC": "#F7931A", "ETH": "#627EEA", "SOL": "#14F195"}
    
    # Datos
    price_changes = []
    market_caps = []
    rsi_values = []
    volatilities = []
    
    for symbol in symbols:
        if symbol in all_crypto_data and not all_crypto_data[symbol].get("error"):
            data = all_crypto_data[symbol]
            price_changes.append(data["market_data"].get("price_change_24h", 0))
            market_caps.append(data["market_data"].get("market_cap", 0) / 1e9)  # En billones
            rsi_values.append(data["technical_analysis"].get("rsi", 50))
            volatilities.append(data["risk_analysis"].get("volatility_annual", 0))
        else:
            price_changes.append(0)
            market_caps.append(0)
            rsi_values.append(50)
            volatilities.append(0)
    
    # Gráfico 1: Cambio de precio 24h
    fig.add_trace(go.Bar(
        x=symbols, y=price_changes,
        marker_color=[colors[s] for s in symbols],
        name='Cambio 24h',
        text=[f'{v:+.2f}%' for v in price_changes],
        textposition='outside',
        showlegend=False
    ), row=1, col=1)
    
    # Gráfico 2: Market Cap
    fig.add_trace(go.Bar(
        x=symbols, y=market_caps,
        marker_color=[colors[s] for s in symbols],
        name='Market Cap',
        text=[f'${v:.1f}B' for v in market_caps],
        textposition='outside',
        showlegend=False
    ), row=1, col=2)
    
    # Gráfico 3: RSI
    fig.add_trace(go.Bar(
        x=symbols, y=rsi_values,
        marker_color=[colors[s] for s in symbols],
        name='RSI',
        text=[f'{v:.1f}' for v in rsi_values],
        textposition='outside',
        showlegend=False
    ), row=2, col=1)
    
    # Líneas de referencia RSI
    fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.5, row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.5, row=2, col=1)
    
    # Gráfico 4: Volatilidad
    fig.add_trace(go.Bar(
        x=symbols, y=volatilities,
        marker_color=[colors[s] for s in symbols],
        name='Volatilidad',
        text=[f'{v:.1f}%' for v in volatilities],
        textposition='outside',
        showlegend=False
    ), row=2, col=2)
    
    fig.update_layout(
        title='Comparación BTC vs ETH vs SOL',
        height=700,
        showlegend=False,
        plot_bgcolor='white',
        paper_bgcolor='white',
    )
    
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    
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
    
    # EMA rápida y lenta
    ema_fast = _calculate_ema_series(prices, fast)
    ema_slow = _calculate_ema_series(prices, slow)
    
    # MACD line
    macd_line = [ema_fast[i] - ema_slow[i] for i in range(len(prices))]
    
    # Signal line
    signal_line = _calculate_ema_series(macd_line, signal)
    
    # Histogram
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
