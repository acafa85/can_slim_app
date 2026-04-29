"""Graficos de analisis tecnico con indicadores clave para CAN SLIM."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Indicators calculation moved to src/analysis/indicators.py


# -- Grafico de analisis tecnico -------------------------------------------


def _build_ta_figure(
    symbol: str,
    price_data: list[dict],
    indicators: dict,
    full_mode: bool = True,
) -> go.Figure:
    """Construye figura Plotly de analisis tecnico.

    full_mode=True: 4 filas (precio+indicadores, volumen, RSI, MACD)
    full_mode=False: 2 filas (precio+SMA basico, volumen)
    """
    df = pd.DataFrame(price_data)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    close = df["close"].astype(float)

    if full_mode:
        rows, heights = 4, [0.50, 0.15, 0.175, 0.175]
        subtitles = [f"{symbol} — Precio", "Volumen", "RSI (14)", "MACD"]
    else:
        rows, heights = 2, [0.70, 0.30]
        subtitles = [f"{symbol} — Precio", "Volumen"]

    fig = make_subplots(
        rows=rows,
        cols=1,
        shared_xaxes=True,
        row_heights=heights,
        vertical_spacing=0.03,
        subplot_titles=subtitles,
    )

    # -- Row 1: Candlestick --
    has_ohlc = all(c in df.columns for c in ["open", "high", "low", "close"])
    if has_ohlc:
        fig.add_trace(
            go.Candlestick(
                x=df["date"],
                open=df["open"],
                high=df["high"],
                low=df["low"],
                close=df["close"],
                name="Precio",
                increasing_line_color="#26A69A",
                decreasing_line_color="#EF5350",
                showlegend=False,
            ),
            row=1,
            col=1,
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=close,
                mode="lines",
                name="Precio",
                line=dict(color="#2196F3", width=1.5),
            ),
            row=1,
            col=1,
        )

    # -- Bollinger Bands (premium) --
    if full_mode and indicators.get("bbands"):
        bb_df = pd.DataFrame(indicators["bbands"])
        bb_df["date"] = pd.to_datetime(bb_df["date"])
        bb_df = bb_df[bb_df["date"].isin(df["date"])]
        if len(bb_df) > 0:
            fig.add_trace(
                go.Scatter(
                    x=bb_df["date"],
                    y=bb_df["upper_band"],
                    mode="lines",
                    line=dict(color="rgba(128,128,128,0.3)", width=1),
                    name="BB Upper",
                    showlegend=False,
                ),
                row=1,
                col=1,
            )
            fig.add_trace(
                go.Scatter(
                    x=bb_df["date"],
                    y=bb_df["lower_band"],
                    mode="lines",
                    fill="tonexty",
                    fillcolor="rgba(128,128,128,0.08)",
                    line=dict(color="rgba(128,128,128,0.3)", width=1),
                    name="Bollinger",
                ),
                row=1,
                col=1,
            )

    # -- SMA lines --
    sma_config = [
        ("sma_20", "#2196F3", "SMA 20", 1.2),
        ("sma_50", "#FF9800", "SMA 50", 1.2),
    ]
    if full_mode:
        sma_config.append(("sma_200", "#F44336", "SMA 200", 1.0))

    for key, color, name, width in sma_config:
        data = indicators.get(key, [])
        if data:
            sma_df = pd.DataFrame(data)
            sma_df["date"] = pd.to_datetime(sma_df["date"])
            sma_df = sma_df[sma_df["date"].isin(df["date"])]
            val_col = (
                "SMA"
                if "SMA" in sma_df.columns
                else next((c for c in sma_df.columns if c != "date"), None)
            )
            if val_col and len(sma_df) > 0:
                fig.add_trace(
                    go.Scatter(
                        x=sma_df["date"],
                        y=sma_df[val_col],
                        mode="lines",
                        line=dict(color=color, width=width),
                        name=name,
                    ),
                    row=1,
                    col=1,
                )

    # -- EMA lines (premium) --
    if full_mode:
        for key, color, name in [
            ("ema_12", "#AB47BC", "EMA 12"),
            ("ema_26", "#26C6DA", "EMA 26"),
        ]:
            data = indicators.get(key, [])
            if data:
                ema_df = pd.DataFrame(data)
                ema_df["date"] = pd.to_datetime(ema_df["date"])
                ema_df = ema_df[ema_df["date"].isin(df["date"])]
                val_col = (
                    "EMA"
                    if "EMA" in ema_df.columns
                    else next((c for c in ema_df.columns if c != "date"), None)
                )
                if val_col and len(ema_df) > 0:
                    fig.add_trace(
                        go.Scatter(
                            x=ema_df["date"],
                            y=ema_df[val_col],
                            mode="lines",
                            line=dict(color=color, width=1, dash="dot"),
                            name=name,
                        ),
                        row=1,
                        col=1,
                    )

    # -- Row 2: Volumen --
    vol_row = 2
    if "volume" in df.columns:
        colors = [
            "#26A69A" if close.iloc[i] >= close.iloc[max(0, i - 1)] else "#EF5350"
            for i in range(len(df))
        ]
        fig.add_trace(
            go.Bar(
                x=df["date"],
                y=df["volume"],
                name="Volumen",
                marker_color=colors,
                showlegend=False,
            ),
            row=vol_row,
            col=1,
        )

    # -- Row 3: RSI (premium) --
    if full_mode and indicators.get("rsi"):
        rsi_df = pd.DataFrame(indicators["rsi"])
        rsi_df["date"] = pd.to_datetime(rsi_df["date"])
        rsi_df = rsi_df[rsi_df["date"].isin(df["date"])]
        val_col = (
            "RSI"
            if "RSI" in rsi_df.columns
            else next((c for c in rsi_df.columns if c != "date"), None)
        )
        if val_col and len(rsi_df) > 0:
            fig.add_trace(
                go.Scatter(
                    x=rsi_df["date"],
                    y=rsi_df[val_col],
                    mode="lines",
                    line=dict(color="#AB47BC", width=1.5),
                    name="RSI",
                    showlegend=False,
                ),
                row=3,
                col=1,
            )
            # Lineas overbought / oversold
            fig.add_hline(
                y=70,
                line_dash="dash",
                line_color="#EF5350",
                annotation_text="70",
                row=3,
                col=1,
            )
            fig.add_hline(
                y=30,
                line_dash="dash",
                line_color="#4CAF50",
                annotation_text="30",
                row=3,
                col=1,
            )
            fig.update_yaxes(range=[0, 100], row=3, col=1)

    # -- Row 4: MACD (premium) --
    if full_mode and indicators.get("macd"):
        macd_df = pd.DataFrame(indicators["macd"])
        macd_df["date"] = pd.to_datetime(macd_df["date"])
        macd_df = macd_df[macd_df["date"].isin(df["date"])]
        if len(macd_df) > 0:
            fig.add_trace(
                go.Scatter(
                    x=macd_df["date"],
                    y=macd_df["MACD"],
                    mode="lines",
                    line=dict(color="#2196F3", width=1.5),
                    name="MACD",
                    showlegend=False,
                ),
                row=4,
                col=1,
            )
            fig.add_trace(
                go.Scatter(
                    x=macd_df["date"],
                    y=macd_df["MACD_Signal"],
                    mode="lines",
                    line=dict(color="#FF9800", width=1.2),
                    name="Signal",
                    showlegend=False,
                ),
                row=4,
                col=1,
            )
            hist_colors = [
                "#26A69A" if v >= 0 else "#EF5350" for v in macd_df["MACD_Hist"]
            ]
            fig.add_trace(
                go.Bar(
                    x=macd_df["date"],
                    y=macd_df["MACD_Hist"],
                    name="Histograma",
                    marker_color=hist_colors,
                    showlegend=False,
                ),
                row=4,
                col=1,
            )

    # -- Layout --
    height = 700 if full_mode else 450
    fig.update_layout(
        height=height,
        xaxis_rangeslider_visible=False,
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=-0.08, xanchor="center", x=0.5
        ),
        margin=dict(l=50, r=20, t=40, b=40),
    )

    return fig


# render_technical_chart removed (legacy streamlit dependency)


def make_technical_chart_image(
    symbol: str,
    price_data: list[dict],
    indicators: dict,
    full_mode: bool = True,
    width: int = 1000,
    height: int = 700,
) -> bytes:
    """Genera PNG del grafico de analisis tecnico para el PDF."""
    fig = _build_ta_figure(symbol, price_data, indicators, full_mode=full_mode)
    fig.update_layout(width=width, height=height)
    return fig.to_image(format="png")
