"""
Análisis de Flujo Institucional (Tiingo-Only Edition)
=====================================================
Utiliza datos de Tiingo para estimar actividad institucional.
Dado que Tiingo no provee 13F detallados en su API estándar,
se estima mediante perfil de volumen y métricas diarias.
"""

import logging
from datetime import datetime
from typing import Dict
from src.cache import tiingo_adapter as yf

log = logging.getLogger(__name__)

def analyze_institutional_flow(symbol: str) -> Dict:
    """Función principal para analizar flujo institucional usando Tiingo."""
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="3mo")
        info = ticker.info
        
        if hist is None or hist.empty:
            return {"symbol": symbol, "error": "No hay datos de volumen"}

        avg_vol_10d = hist["Volume"].tail(10).mean()
        avg_vol_3m = hist["Volume"].mean()
        
        # Estimación de actividad por volumen relativo
        rel_vol = avg_vol_10d / avg_vol_3m if avg_vol_3m > 0 else 1
        
        if rel_vol > 1.5:
            activity = "ALTA (Posible acumulación/distribución)"
        elif rel_vol > 1.2:
            activity = "MODERADA"
        else:
            activity = "BAJA"

        return {
            "symbol": symbol,
            "institutional_holdings": {
                "total_institutions": "N/D (Tiingo Pro)",
                "pct_float_held": info.get("heldPercentInstitutions", 0) * 100 if info.get("heldPercentInstitutions") else 0,
            },
            "volume_profile": {
                "avg_volume_10d": int(avg_vol_10d),
                "avg_volume_3m": int(avg_vol_3m),
                "relative_volume": round(rel_vol, 2),
                "institutional_activity": activity
            },
            "overall_sentiment": "NEUTRAL" if rel_vol < 1.5 else "ACTIVO",
            "timestamp": datetime.now().isoformat(),
            "source": "Tiingo"
        }
    except Exception as e:
        log.error(f"Error in institutional flow: {e}")
        return {"symbol": symbol, "error": str(e)}
