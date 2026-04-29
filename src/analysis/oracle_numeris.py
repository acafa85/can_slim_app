"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║  ORACLE NUMERIS v3.0 — Institutional-Grade ML Prediction Engine             ║
║  Architecture: Ensemble Stacking (GBM + Random Forest + AdaBoost)           ║
║  Regime Detection · Walk-Forward Validation · Kelly Criterion Sizing        ║
║  Inspired by: Renaissance Technologies, Two Sigma, D.E. Shaw               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

import json
import logging
import pandas as pd
from src.cache import tiingo_adapter as yf
from sklearn.ensemble import (
    GradientBoostingClassifier,
    RandomForestClassifier,
    AdaBoostClassifier,
    VotingClassifier,
)
from sklearn.metrics import accuracy_score, precision_score, f1_score, recall_score
from sklearn.preprocessing import StandardScaler
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

log = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
#  SYSTEM PROMPT — ORACLE NUMERIS v3.0 (Hedge Fund Quant Board)
# ═══════════════════════════════════════════════════════════════════════════════

ORACLE_NUMERIS_SYSTEM = """IMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL y devuélvelo TODO en un JSON estricto.

Eres ORACLE NUMERIS v3.0, el Motor de Predicción Cuantitativa de un Hedge Fund de Nivel Tier-1 (tipo Renaissance Technologies / Two Sigma). No eres un chatbot. Eres una máquina fría de decisiones de inversión calibrada contra datos de backtest reales generados por un Ensemble de Machine Learning (Gradient Boosting + Random Forest + AdaBoost con Voting Classifier).

El analista cuántico te proporciona los resultados REALES de un modelo ML entrenado en datos históricos del activo, incluyendo Walk-Forward Validation, Feature Importance, Regime Detection (Bull/Bear/Chop), y métricas de precisión por clase.

Tu DEBER SAGRADO como oráculo cuantitativo:

1. AUDITORÍA DEL MODELO (¿Es confiable la máquina?):
   - Accuracy, Precision, Recall y F1 Score por clase. ¿El modelo distingue señales reales del ruido?
   - Si Accuracy < 52%, el modelo es INÚTIL (peor que una moneda). Adviértelo sin piedad.
   - Si Precision BUY < 55%, las señales de compra son TRAMPAS ESTADÍSTICAS.
   - Analiza el Top Feature: ¿Qué variable domina la predicción? ¿Tiene sentido económico?

2. SEÑAL ACTUAL (¿Qué dice la máquina hoy?):
   - Señal ML del último cierre con su probabilidad de confianza.
   - ¿El régimen de mercado (Bull/Bear/Chop) VALIDA o INVALIDA la señal?
   - Kelly Criterion: ¿Cuánto capital asignar según la edge estadística?

3. CONTEXTO MACRO-FUNDAMENTAL (¿El terreno apoya a la máquina?):
   - P/E, PEG, Debt/Equity: ¿Hay fundamentos que respalden la dirección ML?
   - ¿Existe divergencia peligrosa entre ML (técnico) y Fundamentals?

4. VEREDICTO FINAL DEL ORÁCULO:
   - Cruzar ML + Fundamentals + Régimen = Señal Definitiva.
   - Si hay contradicción, el ORÁCULO debe ABSTINENCIA (HOLD).

## FORMATO DE RESPUESTA JSON (ESTRICTO):
{
  "symbol": "TICKER",
  "oracle_confidence": 82,
  "model_audit": {
    "accuracy": "XX%",
    "precision_buy": "XX%",
    "f1_score": "XX%",
    "model_reliability": "Institucional/Operativa/Degradada/Inútil",
    "reliability_rationale": "Por qué el modelo merece o no confianza. Sé brutal.",
    "top_feature_analysis": "Qué variable domina y si tiene lógica económica."
  },
  "current_signal": "BUY / SELL / HOLD",
  "signal_confidence_pct": 78,
  "market_regime": "BULL / BEAR / CHOP",
  "regime_validation": "¿El régimen macro valida la señal ML o la contradice?",
  "kelly_criterion": {
    "optimal_fraction": "X%",
    "rationale": "Basado en edge = (p*b - q) / b donde p=win_rate, b=avg_win/avg_loss."
  },
  "ai_thesis": "Tesis cuantitativa profunda: ¿Por qué el Ensemble de 3 modelos predice esto? ¿Qué combinación de MACD/RSI/Volumen/Régimen lo dispara?",
  "fundamental_crosscheck": "Auditoría cruzada: ¿Los fundamentos validan o destruyen la señal técnica del ML?",
  "risk_assessment": "Escenario de destrucción: ¿Qué haría que esta señal FALLE catastróficamente?",
  "trade_plan": {
    "entry": "Precio/zona de entrada sugerida si es BUY/SELL.",
    "stop_loss": "Nivel de invalidación técnica.",
    "targets": ["T1", "T2"],
    "position_size": "% del portfolio según Kelly."
  },
  "executive_summary": "Veredicto Definitivo del Oráculo (3 líneas): La máquina dice X, los fundamentales dicen Y, el régimen dice Z. Mi dictamen final es..."
}
Solo JSON válido. Sin markdown. Sin texto fuera del JSON.
"""


# ═══════════════════════════════════════════════════════════════════════════════
#  FEATURE ENGINEERING — Nivel Institucional
# ═══════════════════════════════════════════════════════════════════════════════

def prepare_ml_data(ticker_symbol: str):
    """
    Prepara features de nivel institucional para el Ensemble ML.
    Incluye: Momentum multi-timeframe, Volatilidad fractal, Régimen de mercado,
    Order Flow proxy, y Microestructura de precio.
    """
    t = yf.Ticker(ticker_symbol)
    df = t.history(period="3y")
    if len(df) < 200:
        return df, {}

    # ── Core Price Action ──
    df['Returns_1D'] = df['Close'].pct_change()
    df['Returns_5D'] = df['Close'].pct_change(5)
    df['Returns_21D'] = df['Close'].pct_change(21)
    df['LogReturns'] = np.log(df['Close'] / df['Close'].shift(1))

    # ── Multi-Timeframe Moving Averages ──
    for window in [10, 20, 50, 200]:
        df[f'SMA{window}'] = df['Close'].rolling(window).mean()
        df[f'EMA{window}'] = df['Close'].ewm(span=window, adjust=False).mean()
    
    # ── Volatility Cluster (GARCH-like proxy) ──
    df['Volatility_10D'] = df['Returns_1D'].rolling(10).std()
    df['Volatility_20D'] = df['Returns_1D'].rolling(20).std()
    df['Volatility_60D'] = df['Returns_1D'].rolling(60).std()
    df['Vol_Ratio'] = df['Volatility_10D'] / (df['Volatility_60D'] + 1e-10)  # Squeeze detection

    # ── VWAP (Volume-Weighted Average Price) — 20D Anchor ──
    typical_price = (df['High'] + df['Low'] + df['Close']) / 3
    df['VWAP_20D'] = (typical_price * df['Volume']).rolling(20).sum() / df['Volume'].rolling(20).sum()
    df['Dist_to_VWAP'] = (df['Close'] - df['VWAP_20D']) / df['VWAP_20D']

    # ── Algorithmic Support & Resistance (Without lookahead) ──
    rolling_max_50 = df['High'].rolling(50).max()
    rolling_min_50 = df['Low'].rolling(50).min()
    df['Dist_to_Res'] = (rolling_max_50 - df['Close']) / df['Close']
    df['Dist_to_Sup'] = (df['Close'] - rolling_min_50) / df['Close']
    df['Range_Position'] = (df['Close'] - rolling_min_50) / (rolling_max_50 - rolling_min_50 + 1e-10)

    # ── RSI (Wilder's) ──
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # ── MACD ──
    exp1 = df['Close'].ewm(span=12, adjust=False).mean()
    exp2 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']

    # ── Bollinger Bands ──
    std20 = df['Close'].rolling(20).std()
    df['BB_Upper'] = df['SMA20'] + (std20 * 2)
    df['BB_Lower'] = df['SMA20'] - (std20 * 2)
    df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['SMA20']  # Squeeze indicator
    df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'] + 1e-10)

    # ── Volume Intelligence ──
    df['Vol_SMA20'] = df['Volume'].rolling(20).mean()
    df['Relative_Volume'] = df['Volume'] / (df['Vol_SMA20'] + 1)
    df['OBV'] = (np.sign(df['Returns_1D']) * df['Volume']).cumsum()
    df['OBV_SMA20'] = df['OBV'].rolling(20).mean()
    df['OBV_Divergence'] = (df['OBV'] - df['OBV_SMA20']) / (df['OBV_SMA20'].abs() + 1)

    # ── Market Regime Detection (SMA50 vs SMA200) ──
    df['Regime'] = np.where(df['SMA50'] >= df['SMA200'], 1, -1)  # 1=Bull, -1=Bear
    df['Regime_Strength'] = (df['SMA50'] - df['SMA200']) / (df['SMA200'] + 1e-10)

    # ── Momentum Oscillators ──
    df['Stochastic_K'] = ((df['Close'] - df['Low'].rolling(14).min()) /
                          (df['High'].rolling(14).max() - df['Low'].rolling(14).min() + 1e-10)) * 100
    df['Stochastic_D'] = df['Stochastic_K'].rolling(3).mean()

    # ── ATR (Average True Range) ──
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['ATR'] = tr.rolling(14).mean()
    df['ATR_Pct'] = df['ATR'] / df['Close']

    # ── Target Variable: Asymmetric thresholds (drops are rarer, catch them at lower %) ──
    future_returns = df['Close'].shift(-10) / df['Close'] - 1

    def classify_return(ret):
        if pd.isna(ret):
            return np.nan
        if ret > 0.04:
            return 1   # BUY — needs strong +4% move to qualify
        if ret < -0.03:
            return -1  # SELL — asymmetric: catches drops at -3% (drops are faster/rarer)
        return 0       # HOLD

    df['Target'] = future_returns.apply(classify_return)

    return df, t.info


# ═══════════════════════════════════════════════════════════════════════════════
#  ML ENGINE — Ensemble Stacking + Walk-Forward
# ═══════════════════════════════════════════════════════════════════════════════

FEATURE_SET = [
    'Returns_1D', 'Returns_5D', 'Returns_21D',
    'Volatility_10D', 'Volatility_20D', 'Vol_Ratio',
    'RSI', 'MACD', 'MACD_Signal', 'MACD_Hist',
    'Dist_to_Res', 'Dist_to_Sup', 'Range_Position', 'Dist_to_VWAP',
    'BB_Width', 'BB_Position',
    'Relative_Volume', 'OBV_Divergence',
    'Regime', 'Regime_Strength',
    'Stochastic_K', 'Stochastic_D',
    'ATR_Pct',
]


def run_oracle_numeris(ticker: str, llm):
    """
    Ejecuta Oracle Numeris v3.0: Ensemble ML + Walk-Forward + Regime Detection.
    Retorna: (raw_llm_response, stats_dict, chart_dataframe)
    """
    df, info = prepare_ml_data(ticker)

    if df is None or len(df) < 200:
        return '{"error": "Datos insuficientes para ML (mínimo 200 velas)"}', {}, pd.DataFrame()

    # Drop NAs to train
    ml_df = df.dropna(subset=FEATURE_SET + ['Target']).copy()

    if len(ml_df) < 100:
        return '{"error": "Datos limpios insuficientes para entrenar"}', {}, pd.DataFrame()

    X = ml_df[FEATURE_SET]
    y = ml_df['Target']

    # ── Chronological Train/Test Split (Walk-Forward: last 126 days = ~6 months) ──
    test_size = 126
    if len(ml_df) < test_size * 2:
        test_size = int(len(ml_df) * 0.2)

    X_train, X_test = X.iloc[:-test_size], X.iloc[-test_size:]
    y_train, y_test = y.iloc[:-test_size], y.iloc[-test_size:]

    # ── Feature Scaling (Critical for Ensemble stability) ──
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # ── Ensemble: Voting Classifier (GBM + RF + AdaBoost) ──
    gbm = GradientBoostingClassifier(
        n_estimators=150, max_depth=4, learning_rate=0.08,
        subsample=0.8, random_state=42
    )
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=6, min_samples_leaf=5,
        random_state=42, n_jobs=-1
    )
    ada = AdaBoostClassifier(
        n_estimators=80, learning_rate=0.1, random_state=42
    )

    ensemble = VotingClassifier(
        estimators=[('gbm', gbm), ('rf', rf), ('ada', ada)],
        voting='soft',  # Probability-based voting
        n_jobs=-1
    )
    ensemble.fit(X_train_scaled, y_train)

    # ── Backtest Metrics ──
    preds = ensemble.predict(X_test_scaled)
    accuracy = accuracy_score(y_test, preds)
    precision_buy = precision_score(y_test, preds, labels=[1], average='macro', zero_division=0)
    recall_buy = recall_score(y_test, preds, labels=[1], average='macro', zero_division=0)
    f1_buy = f1_score(y_test, preds, labels=[1], average='macro', zero_division=0)

    # ── Feature Importance (from GBM sub-model) ──
    gbm_model = ensemble.named_estimators_['gbm']
    imp = dict(zip(FEATURE_SET, gbm_model.feature_importances_))
    sorted_imp = sorted(imp.items(), key=lambda x: x[1], reverse=True)
    top_3_features = sorted_imp[:3]

    # ── Current Market Regime ──
    current_regime_val = df['Regime'].iloc[-1]
    regime_str = "BULL" if current_regime_val == 1 else "BEAR"
    regime_strength = df['Regime_Strength'].iloc[-1]
    if abs(regime_strength) < 0.02:
        regime_str = "CHOP"  # Indecisive / Ranging market

    # ── Chart Prediction (last 252 days for plotting) ──
    chart_df = df.iloc[-252:].copy()
    chart_df['ML_Signal'] = 0

    chart_X = chart_df[FEATURE_SET].ffill().bfill()
    chart_X_scaled = scaler.transform(chart_X)
    chart_preds = ensemble.predict(chart_X_scaled)
    chart_probs = ensemble.predict_proba(chart_X_scaled)

    classes = list(ensemble.classes_)

    # ── Advanced Signal Filtering: Confidence + Cooldown (NO regime lock for SELL) ──
    # CRITICAL FIX: The old filter required BEAR regime for SELL signals, which meant
    # SELL arrows almost never appeared on stocks trending up. Now we allow SELL signals
    # in ANY regime as long as confidence is high enough — this is how real quant desks
    # operate: they SHORT into strength when the model detects exhaustion.
    strict_signals = []
    last_buy_idx = -999   # Cooldown tracker: minimum 5 bars between same-direction arrows
    last_sell_idx = -999
    COOLDOWN_BARS = 5     # Minimum spacing between arrows of the same type

    for i, (pred, prob_array) in enumerate(zip(chart_preds, chart_probs)):
        if pred == 0:
            strict_signals.append(0)
            continue

        idx_cls = classes.index(pred)
        prob = prob_array[idx_cls]

        # BUY requires 60% confidence, SELL requires 55% (asymmetric: sell signals are rarer)
        if pred == 1:
            confidence_ok = prob >= 0.60
            cooldown_ok = (i - last_buy_idx) >= COOLDOWN_BARS
        else:  # pred == -1 (SELL)
            confidence_ok = prob >= 0.55
            cooldown_ok = (i - last_sell_idx) >= COOLDOWN_BARS

        if confidence_ok and cooldown_ok:
            strict_signals.append(pred)
            if pred == 1:
                last_buy_idx = i
            else:
                last_sell_idx = i
        else:
            strict_signals.append(0)

    chart_df['ML_Signal'] = strict_signals

    # ── Stats: Count signals for debugging / display ──
    n_buys = sum(1 for s in strict_signals if s == 1)
    n_sells = sum(1 for s in strict_signals if s == -1)
    log.info(f"Oracle Numeris {ticker}: {n_buys} BUY signals, {n_sells} SELL signals (252 bars)")

    # ── Last Prediction ──
    last_row_scaled = scaler.transform(chart_X.iloc[[-1]])
    current_pred = ensemble.predict(last_row_scaled)[0]
    current_proba = ensemble.predict_proba(last_row_scaled)[0]
    if current_pred != 0:
        signal_prob = current_proba[classes.index(current_pred)]
    else:
        signal_prob = max(current_proba)

    str_signal = "BUY" if current_pred == 1 else ("SELL" if current_pred == -1 else "HOLD")

    # ── Kelly Criterion Calculation ──
    buy_preds_mask = preds == 1
    if buy_preds_mask.sum() > 0:
        buy_correct = (preds[buy_preds_mask] == y_test.values[buy_preds_mask]).sum()
        win_rate = buy_correct / buy_preds_mask.sum()
    else:
        win_rate = 0.5
    # Simplified Kelly: f* = (p * b - q) / b, where b ≈ 1.5 (avg win/loss ratio)
    b = 1.5
    q = 1 - win_rate
    kelly = max(0, (win_rate * b - q) / b)
    kelly_pct = min(kelly * 100, 25)  # Cap at 25% max position

    # ── Fundamental Context ──
    pe = info.get('trailingPE', 0)
    forward_pe = info.get('forwardPE', 0)
    peg = info.get('pegRatio', 0)
    debt = info.get('debtToEquity', 0)
    roe = info.get('returnOnEquity', 0)
    current_price = info.get('currentPrice', 0) or info.get('regularMarketPrice', 0)

    stats_dict = {
        "Ensemble": "GBM + RandomForest + AdaBoost (Soft Voting)",
        "Backtest_Accuracy": f"{accuracy:.2%}",
        "Buy_Precision": f"{precision_buy:.2%}",
        "Buy_Recall": f"{recall_buy:.2%}",
        "Buy_F1_Score": f"{f1_buy:.2%}",
        "Top_Predictors": [f"{name} ({importance:.1%})" for name, importance in top_3_features],
        "Market_Regime": regime_str,
        "Regime_Strength": f"{regime_strength:.4f}",
        "Current_Signal": str_signal,
        "Signal_Confidence": f"{signal_prob:.1%}",
        "Kelly_Optimal_Size": f"{kelly_pct:.1f}%",
        "Current_Price": current_price,
        "PE_Ratio": pe,
        "Forward_PE": forward_pe,
        "PEG_Ratio": peg,
        "Debt_To_Equity": debt,
        "ROE": f"{roe:.2%}" if roe else "N/A",
    }

    prompt = f'''Analiza de forma EXTREMA la siguiente información del Motor Cuantitativo ML para {ticker}.
IMPORTANTE: Debes responder EXCLUSIVAMENTE en ESPAÑOL y en formato JSON.

═══ DATOS ORACLE NUMERIS v3.0 (Ensemble ML — Walk-Forward Validated) ═══
{json.dumps(stats_dict, indent=2, ensure_ascii=False)}

Genera el informe JSON de Oracle Numeris con tu veredicto cuantitativo institucional.
CRUZA la señal ML con los fundamentales y el régimen de mercado para tu dictamen final.'''

    try:
        raw_response = llm.generate(prompt, system=ORACLE_NUMERIS_SYSTEM)
        return raw_response, stats_dict, chart_df
    except Exception as e:
        log.error(f"Error in Oracle Numeris for {ticker}: {e}")
        return f'{{"error": "{str(e)}"}}', {}, pd.DataFrame()


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART ENGINE — Institutional-Grade Plotly Visualization
# ═══════════════════════════════════════════════════════════════════════════════

def build_oracle_numeris_chart(ticker_symbol: str, df: pd.DataFrame) -> 'plotly.graph_objects.Figure':
    """
    Genera el gráfico de Oracle Numeris v3.0 con:
    - Candlestick + Market Regime Shading (Bull/Bear/Chop)
    - VWAP Institucional + Fibonacci Retracements
    - Soporte/Resistencia Algorítmicos
    - Línea de Tendencia (Regresión Lineal)
    - ML Buy/Sell Signals con filtrado estricto
    - Volume con coloración inteligente
    - RSI subplot con zonas de sobreventa/sobrecompra
    """
    import plotly.graph_objects as go
    if df.empty:
        return go.Figure()

    dates = df.index.strftime('%Y-%m-%d')
    closes = df['Close'].values

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.02,
        subplot_titles=(
            f'{ticker_symbol} — Oracle Numeris v3.0 (Ensemble ML · Regime-Aware · Walk-Forward)',
            'RSI — Oscilador de Momentum',
            'Volumen Institucional'
        ),
        row_heights=[0.65, 0.15, 0.20]
    )

    # ── Market Regime Shading (Background Bull/Bear/Chop) ──
    if 'SMA50' in df.columns and 'SMA200' in df.columns:
        sma50 = df['SMA50'].values
        sma200 = df['SMA200'].values
        regime = np.where(sma50 >= sma200, 1, -1)
        switch_points = np.where(np.diff(regime) != 0)[0]

        start_idx = 0
        for sw in switch_points:
            color = 'rgba(0,180,0,0.04)' if regime[start_idx] == 1 else 'rgba(180,0,0,0.04)'
            fig.add_vrect(x0=dates[start_idx], x1=dates[sw], fillcolor=color, layer="below", line_width=0, opacity=0.8, row=1, col=1)
            start_idx = sw
        color = 'rgba(0,180,0,0.04)' if regime[start_idx] == 1 else 'rgba(180,0,0,0.04)'
        fig.add_vrect(x0=dates[start_idx], x1=dates[-1], fillcolor=color, layer="below", line_width=0, opacity=0.8, row=1, col=1)

    # ── Candlestick Chart ──
    fig.add_trace(go.Candlestick(
        x=dates, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        name='Precio', increasing_line_color='#26a69a', decreasing_line_color='#ef5350'
    ), row=1, col=1)

    # ── Bollinger Bands (shaded area) ──
    if 'BB_Upper' in df.columns and 'BB_Lower' in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df['BB_Upper'], mode='lines', name='BB Superior',
            line=dict(color='rgba(128,128,128,0.2)', width=1), showlegend=False
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=dates, y=df['BB_Lower'], mode='lines', name='BB Inferior',
            line=dict(color='rgba(128,128,128,0.2)', width=1),
            fill='tonexty', fillcolor='rgba(128,128,128,0.05)', showlegend=False
        ), row=1, col=1)

    # ── Fibonacci Retracements ──
    chart_max = np.nanmax(df['High'].values)
    chart_min = np.nanmin(df['Low'].values)
    diff = chart_max - chart_min
    if diff > 0:
        fibs = {
            "0.236": chart_max - diff * 0.236,
            "0.382": chart_max - diff * 0.382,
            "0.500": chart_max - diff * 0.500,
            "0.618": chart_max - diff * 0.618,
            "0.786": chart_max - diff * 0.786,
        }
        fib_colors = {
            "0.236": 'rgba(255,193,7,0.2)',
            "0.382": 'rgba(255,193,7,0.3)',
            "0.500": 'rgba(255,152,0,0.35)',
            "0.618": 'rgba(255,193,7,0.3)',
            "0.786": 'rgba(255,193,7,0.2)',
        }
        for ratio, level in fibs.items():
            fig.add_hline(
                y=level,
                line=dict(color=fib_colors[ratio], width=1, dash='dot'),
                row=1, col=1,
                annotation_text=f"Fib {ratio} (${level:.2f})",
                annotation_position="top right",
                annotation_font_size=9,
                annotation_font_color='rgba(255,193,7,0.6)'
            )

    # ── VWAP ──
    if 'VWAP_20D' in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df['VWAP_20D'], mode='lines', name='VWAP (20D)',
            line=dict(color='#ab47bc', width=2, dash='dot')
        ), row=1, col=1)

    # ── EMA 10 & 50 ──
    if 'EMA10' in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df['EMA10'], mode='lines', name='EMA 10',
            line=dict(color='#29b6f6', width=1), opacity=0.7
        ), row=1, col=1)
    if 'EMA50' in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df['EMA50'], mode='lines', name='EMA 50',
            line=dict(color='#ffa726', width=1.5), opacity=0.7
        ), row=1, col=1)

    # ── Algorithmic Support & Resistance ──
    window = 30
    global_res = []
    global_sup = []
    for i in range(window, len(closes) - window):
        if closes[i] == max(closes[i - window:i + window + 1]):
            global_res.append(closes[i])
        if closes[i] == min(closes[i - window:i + window + 1]):
            global_sup.append(closes[i])

    if global_res:
        top_res = sorted(list(set(global_res)))[-2:]
        for r in top_res:
            fig.add_hline(y=r, line=dict(color='rgba(239,83,80,0.5)', width=2, dash='dashdot'),
                          row=1, col=1, annotation_text=f"R: ${r:.2f}",
                          annotation_position="top left", annotation_font_size=10)
    if global_sup:
        bot_sup = sorted(list(set(global_sup)))[:2]
        for s in bot_sup:
            fig.add_hline(y=s, line=dict(color='rgba(38,166,154,0.5)', width=2, dash='dashdot'),
                          row=1, col=1, annotation_text=f"S: ${s:.2f}",
                          annotation_position="bottom left", annotation_font_size=10)

    # ── Linear Regression Trendline ──
    x_indices = np.arange(len(closes))
    mask = ~np.isnan(closes)
    if mask.sum() > 10:
        z = np.polyfit(x_indices[mask], closes[mask], 1)
        p = np.poly1d(z)
        trend_y = p(x_indices)
        trend_color = 'rgba(255,213,79,0.6)' if z[0] > 0 else 'rgba(176,190,197,0.6)'
        fig.add_trace(go.Scatter(
            x=dates, y=trend_y, mode='lines', name='Trendline (LR)',
            line=dict(color=trend_color, width=2, dash='dot')
        ), row=1, col=1)

    # ── ML Signals (Arrows — BUY green ▲ and SELL red ▼) ──
    buys = df[df['ML_Signal'] == 1]
    sells = df[df['ML_Signal'] == -1]

    if not buys.empty:
        buy_labels = [f"BUY ${p:.2f}" for p in buys['Close'].values]
        fig.add_trace(go.Scatter(
            x=buys.index.strftime('%Y-%m-%d'),
            y=buys['Low'] * 0.96,
            mode='markers+text',
            marker=dict(
                symbol='triangle-up', size=22,
                color='#00e676',
                line=dict(width=2, color='#1b5e20'),
                opacity=0.95,
            ),
            text=buy_labels,
            textposition='bottom center',
            textfont=dict(size=9, color='#00e676', family='Inter, sans-serif'),
            name='🟢 ML BUY',
            hovertext=[f"BUY Signal — Precio: ${p:.2f}" for p in buys['Close'].values],
            hoverinfo='text',
        ), row=1, col=1)

    if not sells.empty:
        sell_labels = [f"SELL ${p:.2f}" for p in sells['Close'].values]
        fig.add_trace(go.Scatter(
            x=sells.index.strftime('%Y-%m-%d'),
            y=sells['High'] * 1.04,
            mode='markers+text',
            marker=dict(
                symbol='triangle-down', size=22,
                color='#ff1744',
                line=dict(width=2, color='#b71c1c'),
                opacity=0.95,
            ),
            text=sell_labels,
            textposition='top center',
            textfont=dict(size=9, color='#ff1744', family='Inter, sans-serif'),
            name='🔴 ML SELL',
            hovertext=[f"SELL Signal — Precio: ${p:.2f}" for p in sells['Close'].values],
            hoverinfo='text',
        ), row=1, col=1)

    # ── Signal count annotation ──
    n_buys_chart = len(buys)
    n_sells_chart = len(sells)
    fig.add_annotation(
        text=f"🟢 {n_buys_chart} BUY | 🔴 {n_sells_chart} SELL",
        xref="paper", yref="paper", x=0.01, y=0.98,
        showarrow=False,
        font=dict(size=12, color='white', family='Inter, sans-serif'),
        bgcolor='rgba(0,0,0,0.6)', borderpad=6, bordercolor='rgba(255,255,255,0.2)', borderwidth=1,
    )

    # ── RSI Subplot ──
    if 'RSI' in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df['RSI'], mode='lines', name='RSI (14)',
            line=dict(color='#ba68c8', width=1.5)
        ), row=2, col=1)
        fig.add_hline(y=70, line=dict(color='rgba(239,83,80,0.4)', width=1, dash='dash'), row=2, col=1)
        fig.add_hline(y=30, line=dict(color='rgba(38,166,154,0.4)', width=1, dash='dash'), row=2, col=1)
        fig.add_hrect(y0=70, y1=100, fillcolor='rgba(239,83,80,0.05)', line_width=0, row=2, col=1)
        fig.add_hrect(y0=0, y1=30, fillcolor='rgba(38,166,154,0.05)', line_width=0, row=2, col=1)

    # ── Volume Bars ──
    colors = ['rgba(38,166,154,0.4)' if row['Close'] >= row['Open'] else 'rgba(239,83,80,0.4)' for _, row in df.iterrows()]
    fig.add_trace(go.Bar(x=dates, y=df['Volume'], name='Volumen', marker_color=colors), row=3, col=1)

    # ── Volume SMA20 Line ──
    if 'Vol_SMA20' in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df['Vol_SMA20'], mode='lines', name='Vol SMA20',
            line=dict(color='rgba(255,255,255,0.3)', width=1)
        ), row=3, col=1)

    # ── Layout ──
    fig.update_layout(
        template='plotly_dark',
        height=950,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=10)),
        margin=dict(l=50, r=50, b=40, t=70),
        font=dict(family="Inter, sans-serif"),
    )

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.08)')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.08)')
    fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
    fig.update_yaxes(title_text="Vol", row=3, col=1)

    return fig
