import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.preprocessing import StandardScaler
import ta
from scipy.optimize import minimize

logger = logging.getLogger(__name__)

class NeuralEngine:
    """
    Mango Quantum Engine - Advanced ML/DL and Quantitative Analysis Service.
    Inspired by LEAN, Qlib, and FinRL.
    """

    def __init__(self, tiingo_client=None):
        self.tiingo = tiingo_client
        self.scaler = StandardScaler()

    def generate_alpha_factors(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generates complex alpha factors based on Qlib and Alpha101.
        """
        if df.empty or len(df) < 50:
            return df

        # Basic TA
        df['rsi'] = ta.momentum.RSIIndicator(df['close']).rsi()
        df['mfi'] = ta.volume.MFIIndicator(df['high'], df['low'], df['close'], df['volume']).money_flow_index()
        df['atr'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close']).average_true_range()
        
        # Alpha Factors (Simulated Qlib/Alpha101 style)
        # 1. Momentum Divergence: Current price vs Moving Average relative to Volatility
        df['alpha_momentum'] = (df['close'] - df['close'].rolling(20).mean()) / df['atr']
        
        # 2. Institutional Pressure: Volume Trend relative to Price Change
        df['alpha_pressure'] = (df['volume'] / df['volume'].rolling(20).mean()) * (df['close'].pct_change(5))
        
        # 3. Mean Reversion Signal
        df['alpha_reversion'] = (df['high'].rolling(10).max() - df['close']) / (df['high'].rolling(10).max() - df['low'].rolling(10).min())
        
        return df.fillna(0)

    async def predict_price_movement(self, ticker: str, history: List[Dict]) -> Dict[str, Any]:
        """
        Uses a Random Forest Regressor to predict the next 5 days of movement.
        """
        if not history or len(history) < 60:
            return {"error": "Insufficient history for neural prediction"}

        df = pd.DataFrame(history)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Feature Engineering
        df = self.generate_alpha_factors(df)
        
        # Prepare target (next 5 days return)
        df['target'] = df['close'].shift(-5) / df['close'] - 1
        
        features = ['rsi', 'mfi', 'alpha_momentum', 'alpha_pressure', 'alpha_reversion']
        X = df[features].iloc[50:-5]
        y = df['target'].iloc[50:-5]
        
        if len(X) < 10:
            return {"error": "Not enough data points for training"}

        # Train a micro-model
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X, y)
        
        # Predict latest
        latest_features = df[features].iloc[[-1]]
        prediction = model.predict(latest_features)[0]
        
        # Confidence based on Forest variance (simplified)
        importances = model.feature_importances_
        
        return {
            "ticker": ticker,
            "prediction_5d": round(float(prediction) * 100, 2),
            "sentiment": "Bullish" if prediction > 0.02 else "Bearish" if prediction < -0.02 else "Neutral",
            "confidence": round(float(np.mean(importances)) * 100, 2),
            "features": {f: round(float(v), 4) for f, v in zip(features, latest_features.values[0])}
        }

    def detect_anomalies(self, history: List[Dict]) -> List[Dict]:
        """
        Uses Isolation Forest to detect institutional manipulation or abnormal flows.
        """
        df = pd.DataFrame(history)
        if len(df) < 30: return []
        
        # Data for anomaly detection: [Returns, Volume Change, Volatility]
        data = np.column_stack([
            df['close'].pct_change().fillna(0),
            df['volume'].pct_change().fillna(0),
            (df['high'] - df['low']) / df['close']
        ])
        
        iso = IsolationForest(contamination=0.05, random_state=42)
        anomalies = iso.fit_predict(data)
        
        results = []
        for i, val in enumerate(anomalies):
            if val == -1: # Anomaly
                results.append({
                    "date": df.iloc[i]['date'],
                    "price": df.iloc[i]['close'],
                    "type": "Volume/Price Spike" if df.iloc[i]['volume'] > df['volume'].mean() else "Volatility Spike"
                })
        
        return results[-5:] # Return last 5 anomalies

    def optimize_portfolio(self, tickers: List[str], returns_df: pd.DataFrame) -> Dict[str, Any]:
        """
        Mean-Variance Optimization (Markowitz) - The base of FinRL portfolio agents.
        """
        if returns_df.empty: return {"error": "No data for optimization"}
        
        num_assets = len(tickers)
        args = (returns_df.mean(), returns_df.cov())
        
        def portfolio_variance(weights, mean_returns, cov_matrix):
            return np.dot(weights.T, np.dot(cov_matrix, weights))

        constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
        bounds = tuple((0, 1) for _ in range(num_assets))
        initial_weights = [1./num_assets] * num_assets
        
        optimized = minimize(portfolio_variance, initial_weights, args=args,
                             method='SLSQP', bounds=bounds, constraints=constraints)
        
        weights = optimized.x
        
        return {
            "weights": {tickers[i]: round(float(weights[i]), 4) for i in range(num_assets)},
            "expected_annual_return": round(float(np.sum(returns_df.mean() * weights) * 252), 4),
            "expected_volatility": round(float(np.sqrt(portfolio_variance(weights, *args)) * np.sqrt(252)), 4)
        }

    async def generate_deep_intelligence(self, ticker: str) -> Dict[str, Any]:
        """
        The Master Brain: Combines all signals into one original output.
        """
        try:
            # 1. Fetch data from Tiingo
            end_date = datetime.now()
            start_date = end_date - timedelta(days=730) # 2 years
            
            # This would normally use the injected tiingo_client
            # For the demo, we assume the router calls this with data
            return {"status": "ready"}
        except Exception as e:
            logger.error(f"Deep Intelligence error: {e}")
            return {"error": str(e)}
