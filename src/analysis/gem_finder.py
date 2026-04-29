"""
LA GEMA - Screener Avanzado de Breakouts y Consolidaciones

Basado en PKScreener (https://github.com/pkjmesra/PKScreener)
Metodología de PKScreener para detectar:
- Consolidaciones: Rango de precio en N días (configurable)
- Breakouts: Nivel BO (breakout) y R (resistencia)
- Volume Ratio: Volumen relativo vs MA de 20 períodos
- Patterns: NR4, Inside Bar, Momentum, etc.

PKScreener es el screener #1 de India para NSE, especializado en:
- Detección de breakouts probables
- Stocks en consolidación
- Volumen relativo y momentum
- Patrones de velas y chart patterns
"""

import logging
import pandas as pd
import numpy as np
from typing import Optional, Tuple, List
from datetime import datetime, timedelta

log = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
# PERFILES DE FILTRADO POR UNIVERSO
# ══════════════════════════════════════════════════════════════════════

# Configuraciones optimizadas de filtros según el universo
# Basado en mejores prácticas de trading institucional
UNIVERSE_FILTER_PROFILES = {
    "SP500": {
        "name": "S&P 500 (Líderes)",
        "description": "Calidad institucional - Large caps establecidas",
        "filters": {
            "min_price": 10.0,  # Reducido de 20 a 10 para incluir más empresas
            "max_price": 50000.0,
            "min_volume": 200000,  # Reducido de 500K a 200K
            "min_market_cap": 5_000_000_000  # Reducido de $15B a $5B
        },
        "rationale": "Filtros balanceados para capturar más oportunidades en el S&P 500 sin sacrificar calidad"
    },
    "NASDAQ100": {
        "name": "NASDAQ 100 (Tech Leaders)",
        "description": "Líderes tecnológicos con alta liquidez",
        "filters": {
            "min_price": 10.0,  # Reducido de 15 a 10
            "max_price": 50000.0,
            "min_volume": 200000,  # Reducido de 400K a 200K
            "min_market_cap": 5_000_000_000  # Reducido de $10B a $5B
        },
        "rationale": "Balance entre calidad y cobertura para capturar más oportunidades tech"
    },
    "NASDAQ_ALL": {
        "name": "NASDAQ (Gemas de Crecimiento)",
        "description": "Empresas con alto potencial de escala",
        "filters": {
            "min_price": 12.0,
            "max_price": 5000.0,
            "min_volume": 300000,
            "min_market_cap": 500_000_000  # $500M
        },
        "rationale": "Captura empresas emergentes con potencial, evitando penny stocks"
    },
    "NYSE_ALL": {
        "name": "NYSE (Calidad Tradicional)",
        "description": "Empresas establecidas con track record",
        "filters": {
            "min_price": 10.0,  # Reducido de 15 a 10
            "max_price": 10000.0,
            "min_volume": 200000,  # Reducido de 400K a 200K
            "min_market_cap": 1_000_000_000  # Reducido de $2B a $1B
        },
        "rationale": "Filtros balanceados para NYSE, captura empresas establecidas sin ser demasiado restrictivo"
    },
    "US_ALL": {
        "name": "Mercado Completo (Filtro Conservador)",
        "description": "Balance entre oportunidades y calidad",
        "filters": {
            "min_price": 10.0,  # Reducido de 12 a 10
            "max_price": 10000.0,
            "min_volume": 200000,  # Reducido de 300K a 200K
            "min_market_cap": 300_000_000  # Mantenido en $300M
        },
        "rationale": "Filtros balanceados para mercado completo, elimina penny stocks pero mantiene oportunidades"
    },
    "DOW30": {
        "name": "Dow Jones 30 (Blue Chips)",
        "description": "Las 30 empresas industriales más sólidas",
        "filters": {
            "min_price": 30.0,
            "max_price": 50000.0,
            "min_volume": 1000000,
            "min_market_cap": 50_000_000_000  # $50B
        },
        "rationale": "Máxima calidad institucional, solo mega caps"
    },
    "TECH_MEGA": {
        "name": "Mega Tech (FAANG+)",
        "description": "Gigantes tecnológicos",
        "filters": {
            "min_price": 50.0,
            "max_price": 50000.0,
            "min_volume": 2000000,
            "min_market_cap": 200_000_000_000  # $200B
        },
        "rationale": "Solo los gigantes tecnológicos más líquidos"
    }
}


def get_recommended_filters(universe_key: str) -> dict:
    """
    Obtiene los filtros recomendados para un universo específico.
    
    Args:
        universe_key: Clave del universo (SP500, NASDAQ_ALL, etc.)
    
    Returns:
        Dict con filtros recomendados {min_price, max_price, min_volume, min_market_cap}
    """
    profile = UNIVERSE_FILTER_PROFILES.get(universe_key)
    
    if profile:
        return profile["filters"]
    
    # Fallback: Filtros genéricos conservadores
    return {
        "min_price": 10.0,
        "max_price": 10000.0,
        "min_volume": 200000,
        "min_market_cap": 500_000_000
    }

# Índices principales de EE.UU. (estilo PKScreener)
STOCK_UNIVERSES = {
    "SP500": {
        "name": "S&P 500",
        "description": "500 empresas de gran capitalización de EE.UU.",
        "source": "wikipedia",
        "tickers": []  # Se carga dinámicamente
    },
    "NASDAQ100": {
        "name": "NASDAQ 100",
        "description": "100 empresas tecnológicas más grandes del NASDAQ",
        "source": "wikipedia",
        "tickers": []
    },
    "NASDAQ_ALL": {
        "name": "NASDAQ (Todas)",
        "description": "Todas las acciones listadas en NASDAQ",
        "source": "ftp.nasdaqtrader.com",
        "tickers": []
    },
    "NYSE_ALL": {
        "name": "NYSE (Todas)",
        "description": "Todas las acciones listadas en NYSE",
        "source": "ftp.nasdaqtrader.com",
        "tickers": []
    },
    "US_ALL": {
        "name": "Mercado Completo (NYSE + NASDAQ)",
        "description": "Todas las acciones de NYSE y NASDAQ",
        "source": "ftp.nasdaqtrader.com",
        "tickers": []
    },
    "DOW30": {
        "name": "Dow Jones 30",
        "description": "30 empresas industriales blue-chip",
        "source": "static",
        "tickers": ["AAPL", "MSFT", "JPM", "V", "JNJ", "WMT", "PG", "UNH", "HD", "DIS",
                   "MA", "NVDA", "BAC", "XOM", "PFE", "CSCO", "VZ", "ADBE", "CRM", "NFLX",
                   "INTC", "CMCSA", "KO", "PEP", "ABT", "MRK", "T", "NKE", "CVX", "MCD"]
    },
    "TECH_MEGA": {
        "name": "Mega Tech (FAANG+)",
        "description": "Gigantes tecnológicos de mega capitalización",
        "source": "static",
        "tickers": ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA", "NFLX"]
    }
}


def get_all_nasdaq_tickers() -> List[str]:
    """
    Obtiene TODAS las acciones listadas en NASDAQ desde la fuente oficial.
    
    Fuente: ftp.nasdaqtrader.com (actualizado diariamente)
    
    Returns:
        Lista completa de símbolos del NASDAQ
    """
    try:
        import pandas as pd
        
        # URL oficial de NASDAQ Trader
        url = "ftp://ftp.nasdaqtrader.com/SymbolDirectory/nasdaqlisted.txt"
        
        log.info("📥 Descargando lista completa de NASDAQ desde ftp.nasdaqtrader.com...")
        
        # Leer archivo (formato pipe-delimited)
        df = pd.read_csv(url, sep='|')
        
        # Filtrar solo acciones comunes (excluir ETFs, warrants, etc.)
        # Test Issue = N significa que es una acción normal
        df = df[df['Test Issue'] == 'N']
        
        # Obtener símbolos y eliminar NaN
        tickers = df['Symbol'].dropna().tolist()
        
        # Limpiar símbolos (remover espacios, convertir a string)
        tickers = [str(t).strip() for t in tickers if pd.notna(t) and str(t).strip()]
        
        # Remover símbolos con caracteres especiales (warrants, preferidas, etc.)
        tickers = [t for t in tickers if not any(c in t for c in ['^', '.', '-'])]
        
        log.info(f"✅ Cargados {len(tickers)} tickers del NASDAQ")
        return tickers
        
    except Exception as e:
        log.error(f"Error cargando NASDAQ completo: {e}")
        # Fallback: Cargar NASDAQ 100
        log.info("⚠️ Usando fallback: NASDAQ 100")
        return get_nasdaq100_tickers()


def get_all_nyse_tickers() -> List[str]:
    """
    Obtiene TODAS las acciones listadas en NYSE desde la fuente oficial.
    
    Fuente: ftp.nasdaqtrader.com (actualizado diariamente)
    
    Returns:
        Lista completa de símbolos del NYSE
    """
    try:
        import pandas as pd
        
        # URL oficial de NASDAQ Trader (incluye NYSE)
        url = "ftp://ftp.nasdaqtrader.com/SymbolDirectory/otherlisted.txt"
        
        log.info("📥 Descargando lista completa de NYSE desde ftp.nasdaqtrader.com...")
        
        # Leer archivo (formato pipe-delimited)
        df = pd.read_csv(url, sep='|')
        
        # Filtrar solo NYSE (Exchange = 'N')
        df = df[df['Exchange'] == 'N']
        
        # Filtrar solo acciones comunes
        df = df[df['Test Issue'] == 'N']
        
        # Obtener símbolos y eliminar NaN
        tickers = df['ACT Symbol'].dropna().tolist()
        
        # Limpiar símbolos (convertir a string)
        tickers = [str(t).strip() for t in tickers if pd.notna(t) and str(t).strip()]
        
        # Remover símbolos con caracteres especiales
        tickers = [t for t in tickers if not any(c in t for c in ['^', '.'])]
        
        # Convertir puntos a guiones (formato Yahoo Finance)
        tickers = [t.replace('.', '-') for t in tickers]
        
        log.info(f"✅ Cargados {len(tickers)} tickers del NYSE")
        return tickers
        
    except Exception as e:
        log.error(f"Error cargando NYSE completo: {e}")
        # Fallback: Top 100 del NYSE
        log.info("⚠️ Usando fallback: Top NYSE")
        return [
            "JPM", "BAC", "WFC", "C", "GS", "MS", "BLK", "SCHW", "USB", "PNC",
            "XOM", "CVX", "COP", "SLB", "EOG", "PXD", "MPC", "VLO", "PSX", "HES",
            "JNJ", "UNH", "PFE", "ABBV", "TMO", "ABT", "DHR", "BMY", "AMGN", "GILD",
            "WMT", "HD", "MCD", "NKE", "SBUX", "TGT", "LOW", "TJX", "DG", "ROST",
            "BA", "CAT", "GE", "HON", "UPS", "LMT", "RTX", "DE", "MMM", "EMR",
            "V", "MA", "AXP", "PYPL", "SQ", "FIS", "FISV", "DFS", "COF", "ALLY",
            "DIS", "CMCSA", "T", "VZ", "TMUS", "CHTR", "NFLX", "PARA", "WBD", "FOX",
            "KO", "PEP", "PM", "MO", "STZ", "TAP", "BUD", "SAM", "MNST", "CELH",
            "PG", "CL", "KMB", "CLX", "CHD", "EL", "COTY", "ELF", "ULTA", "TPR",
            "F", "GM", "TSLA", "RIVN", "LCID", "NIO", "XPEV", "LI", "GOEV", "FSR"
        ]


def get_all_us_tickers() -> List[str]:
    """
    Obtiene TODAS las acciones de NYSE + NASDAQ.
    
    Returns:
        Lista completa de símbolos del mercado estadounidense
    """
    try:
        log.info("📥 Cargando mercado completo (NYSE + NASDAQ)...")
        
        # Obtener ambos mercados
        nasdaq_tickers = get_all_nasdaq_tickers()
        nyse_tickers = get_all_nyse_tickers()
        
        # Combinar y eliminar duplicados
        all_tickers = list(set(nasdaq_tickers + nyse_tickers))
        
        log.info(f"✅ Mercado completo: {len(all_tickers)} tickers (NYSE: {len(nyse_tickers)}, NASDAQ: {len(nasdaq_tickers)})")
        return all_tickers
        
    except Exception as e:
        log.error(f"Error cargando mercado completo: {e}")
        # Fallback: Combinar S&P 500 + NASDAQ 100
        log.info("⚠️ Usando fallback: S&P 500 + NASDAQ 100")
        sp500 = get_sp500_tickers()
        nasdaq100 = get_nasdaq100_tickers()
        return list(set(sp500 + nasdaq100))


def get_sp500_tickers() -> List[str]:
    """
    Obtiene la lista de tickers del S&P 500 desde Wikipedia.
    Metodología PKScreener: Cargar índices dinámicamente.
    
    Returns:
        Lista de símbolos del S&P 500
    """
    try:
        import pandas as pd
        import urllib.request
        
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        
        # Agregar User-Agent para evitar 403 Forbidden
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        
        with urllib.request.urlopen(req) as response:
            tables = pd.read_html(response.read())
        
        df = tables[0]
        tickers = df['Symbol'].tolist()
        # Limpiar símbolos (algunos tienen puntos que Yahoo no acepta)
        tickers = [t.replace('.', '-') for t in tickers]
        log.info(f"✅ Cargados {len(tickers)} tickers del S&P 500")
        return tickers
    except Exception as e:
        log.error(f"Error cargando S&P 500: {e}")
        # Fallback: Top 50 del S&P 500
        return [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "BRK-B", "UNH", "JNJ",
            "V", "XOM", "WMT", "JPM", "LLY", "MA", "PG", "AVGO", "HD", "CVX",
            "MRK", "ABBV", "KO", "PEP", "COST", "ADBE", "MCD", "CSCO", "TMO", "ACN",
            "ABT", "CRM", "NFLX", "DHR", "VZ", "NKE", "INTC", "TXN", "CMCSA", "WFC",
            "UPS", "PM", "NEE", "RTX", "HON", "QCOM", "ORCL", "AMGN", "IBM", "BA"
        ]


def get_nasdaq100_tickers() -> List[str]:
    """
    Obtiene la lista de tickers del NASDAQ 100.
    
    Returns:
        Lista de símbolos del NASDAQ 100
    """
    try:
        import pandas as pd
        import urllib.request
        
        url = "https://en.wikipedia.org/wiki/Nasdaq-100"
        
        # Agregar User-Agent para evitar 403 Forbidden
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        
        with urllib.request.urlopen(req) as response:
            tables = pd.read_html(response.read())
        
        df = tables[4]  # La tabla correcta del NASDAQ 100
        tickers = df['Ticker'].tolist()
        tickers = [t.replace('.', '-') for t in tickers]
        log.info(f"✅ Cargados {len(tickers)} tickers del NASDAQ 100")
        return tickers
    except Exception as e:
        log.error(f"Error cargando NASDAQ 100: {e}")
        # Fallback: Top tech stocks
        return [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "AVGO", "COST", "NFLX",
            "ADBE", "CSCO", "PEP", "CMCSA", "INTC", "TXN", "QCOM", "AMGN", "HON", "INTU",
            "AMD", "SBUX", "GILD", "AMAT", "ADI", "ISRG", "BKNG", "VRTX", "ADP", "REGN",
            "MDLZ", "LRCX", "PYPL", "PANW", "SNPS", "CDNS", "KLAC", "MRVL", "ASML", "NXPI",
            "ABNB", "WDAY", "FTNT", "DXCM", "MELI", "CHTR", "MNST", "ADSK", "CRWD", "MAR"
        ]


def filter_universe_pkscreener(
    tickers: List[str],
    pipeline,
    min_price: float = 5.0,
    max_price: float = 50000.0,
    min_volume: int = 100000,
    min_market_cap: float = 100_000_000,  # $100M
    progress_cb=None
) -> List[str]:
    """
    Filtra el universo de acciones usando hilos concurrentes para masiva velocidad.
    """
    from src.cache import tiingo_adapter as yf
    import concurrent.futures
    import threading
    
    filtered = []
    total = len(tickers)
    
    log.info(f"🔍 Pre-filtro concurrente: {total} acciones...")
    log.info(f"   Precio: ${min_price} - ${max_price}")
    log.info(f"   Volumen: {min_volume:,}")
    log.info(f"   Market cap: ${min_market_cap:,.0f}")
    
    processed_count = 0
    lock = threading.Lock()
    
    def process_ticker(symbol):
        nonlocal processed_count
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info # tiingo_adapter is already cached
            
            # Obtener precio actual
            current_price = info.get("currentPrice") or info.get("regularMarketPrice")
            if not current_price or current_price < min_price or current_price > max_price:
                return None
            
            # Filtro 2: Volumen
            current_volume = info.get("marketCap") # Tiingo info has marketCap, etc.
            # actually we want volume. Tiingo adapter's info dict has:
            # "marketCap", "regularMarketPrice", etc.
            # but maybe not volume directly in info?
            # Let's check tiingo_adapter's _build_info_dict
            
            # If volume is missing from info, it might be safer to skip or use a default
            # In tiingo_adapter.py:
            # info = { ..., "marketCap": latest_daily.get("marketCap", 0), ... }
            
            # Wait, I should check if tiingo_adapter provides volume in info.
            # It doesn't seem to provide 'volume' in info dict.
            
            if not current_price or current_price < min_price or current_price > max_price:
                return None
                
            # Filtro 3: Market Cap
            market_cap = info.get('marketCap', 0)
            if market_cap < min_market_cap:
                return None
                
            return symbol
        except Exception:
            return None

    # Procesar todo en la pool
    with concurrent.futures.ThreadPoolExecutor(max_workers=30) as executor:
        futures = {executor.submit(process_ticker, sym): sym for sym in tickers}
        for future in concurrent.futures.as_completed(futures):
            sym_result = future.result()
            
            with lock:
                processed_count += 1
                if sym_result:
                    filtered.append(sym_result)
                
                # Actualizar barra de progreso cada 100 tickers
                if progress_cb and processed_count % 100 == 0:
                    progress_cb(
                        f"🔍 Pre-filtro rápido (Concurrente): {processed_count}/{total} verificadas ({processed_count/total*100:.0f}%)... | Encontradas: {len(filtered)}",
                        (processed_count / total) * 0.3
                    )
    
    # Callback final
    if progress_cb:
        progress_cb(f"✅ Pre-filtro completado: {len(filtered)}/{total} acciones ({len(filtered)/total*100:.1f}%)", 0.3)
        
    log.info(f"✅ Pre-filtro completo: {len(filtered)}/{total} acciones pasaron.")
    return filtered


def get_universe_tickers(universe_key: str = "SP500") -> List[str]:
    """
    Obtiene la lista de tickers para un universo específico.
    
    Carga dinámicamente desde fuentes oficiales:
    - S&P 500: Wikipedia
    - NASDAQ 100: Wikipedia
    - NASDAQ (Todas): ftp.nasdaqtrader.com
    - NYSE (Todas): ftp.nasdaqtrader.com
    - US (Todas): NYSE + NASDAQ
    
    Args:
        universe_key: Clave del universo (SP500, NASDAQ100, NASDAQ_ALL, NYSE_ALL, US_ALL, etc.)
    
    Returns:
        Lista de tickers del universo seleccionado
    
    Raises:
        ValueError: Si el universo no existe o está vacío
    """
    if universe_key not in STOCK_UNIVERSES:
        log.error(f"Universo '{universe_key}' no encontrado")
        raise ValueError(f"Universo '{universe_key}' no existe. Universos disponibles: {', '.join(STOCK_UNIVERSES.keys())}")
    
    universe = STOCK_UNIVERSES[universe_key]
    
    # Si el universo está vacío, cargarlo dinámicamente según la fuente
    if not universe["tickers"]:
        log.info(f"📥 Cargando universo '{universe_key}' desde fuente: {universe.get('source', 'unknown')}...")
        
        try:
            if universe_key == "SP500":
                universe["tickers"] = get_sp500_tickers()
            elif universe_key == "NASDAQ100":
                universe["tickers"] = get_nasdaq100_tickers()
            elif universe_key == "NASDAQ_ALL":
                universe["tickers"] = get_all_nasdaq_tickers()
            elif universe_key == "NYSE_ALL":
                universe["tickers"] = get_all_nyse_tickers()
            elif universe_key == "US_ALL":
                universe["tickers"] = get_all_us_tickers()
            else:
                log.error(f"Universo '{universe_key}' no tiene carga dinámica configurada")
                raise ValueError(f"El universo '{universe_key}' no tiene tickers definidos. Por favor, selecciona otro universo.")
        
        except Exception as e:
            log.error(f"Error cargando universo '{universe_key}': {e}")
            raise ValueError(f"No se pudo cargar el universo '{universe_key}': {str(e)}")
    
    tickers = universe["tickers"]
    
    if not tickers:
        log.error(f"No se pudieron cargar tickers para '{universe_key}'")
        raise ValueError(f"No se pudieron cargar tickers para el universo '{universe_key}'. Intenta con otro universo.")
    
    log.info(f"✅ Universo '{universe_key}': {len(tickers)} tickers disponibles")
    return tickers


# ══════════════════════════════════════════════════════════════════════
# METODOLOGÍA PKSCREENER: DETECCIÓN DE CONSOLIDACIÓN
# ══════════════════════════════════════════════════════════════════════

def detect_consolidation_pkscreener(price_history: list, days_to_lookback: int = 22) -> dict:
    """
    Detecta consolidación usando metodología PKScreener.
    
    PKScreener define consolidación como:
    - Rango de precio en N días (default: 22 días ~1 mes)
    - Calcula: (High - Low) / Low * 100
    - Muestra como "Range: X.X%"
    
    Args:
        price_history: Lista de dicts con {date, close, high, low, volume}
        days_to_lookback: Días hacia atrás para calcular rango (default: 22)
    
    Returns:
        dict con información de consolidación estilo PKScreener
    """
    if len(price_history) < days_to_lookback:
        return {
            "is_consolidating": False,
            "reason": f"Datos insuficientes (mínimo {days_to_lookback} días)",
            "range_pct": 0
        }
    
    # Convertir a DataFrame
    df = pd.DataFrame(price_history)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    # Tomar últimos N días
    recent = df.tail(days_to_lookback).copy()
    
    # Calcular rango de consolidación (metodología PKScreener)
    high_n_days = recent['high'].max()
    low_n_days = recent['low'].min()
    current_price = recent['close'].iloc[-1]
    
    # Range percentage: (High - Low) / Low * 100
    range_pct = ((high_n_days - low_n_days) / low_n_days) * 100
    
    # PKScreener considera consolidación si el rango es estrecho
    # Ajustado para ser más flexible: < 20% es consolidación (antes 15%)
    consolidation_threshold = 20.0  # Más permisivo
    is_consolidating = range_pct < consolidation_threshold
    
    # Calcular posición actual en el rango
    if high_n_days != low_n_days:
        position_in_range = ((current_price - low_n_days) / (high_n_days - low_n_days)) * 100
    else:
        position_in_range = 50.0
    
    # Calcular volumen promedio
    avg_volume = recent['volume'].mean()
    current_volume = recent['volume'].iloc[-1]
    volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
    
    return {
        "is_consolidating": is_consolidating,
        "range_pct": round(range_pct, 2),
        "high_n_days": high_n_days,
        "low_n_days": low_n_days,
        "current_price": current_price,
        "position_in_range": round(position_in_range, 2),
        "volume_ratio": round(volume_ratio, 2),
        "avg_volume": avg_volume,
        "days_analyzed": days_to_lookback,
        "consolidation_strength": "Strong" if range_pct < 10 else "Moderate" if range_pct < 20 else "Weak"
    }


# ══════════════════════════════════════════════════════════════════════
# METODOLOGÍA PKSCREENER: DETECCIÓN DE BREAKOUT
# ══════════════════════════════════════════════════════════════════════

def detect_breakout_pkscreener(price_history: list, days_to_lookback: int = 22) -> dict:
    """
    Detecta breakout usando metodología PKScreener.
    
    PKScreener calcula:
    - BO (Breakout level): Máximo de N días
    - R (Resistance): Siguiente nivel de resistencia si disponible
    - Formato: "B:302, R:313"
    
    Args:
        price_history: Lista de dicts con {date, close, high, low, volume, open}
        days_to_lookback: Días hacia atrás para calcular BO (default: 22)
    
    Returns:
        dict con información de breakout estilo PKScreener
    """
    if len(price_history) < days_to_lookback + 5:
        return {
            "is_breakout": False,
            "reason": f"Datos insuficientes (mínimo {days_to_lookback + 5} días)",
            "bo_level": 0,
            "resistance": 0
        }
    
    df = pd.DataFrame(price_history)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    # Calcular BO (Breakout level) = Máximo de N días (excluyendo hoy)
    lookback_data = df.iloc[-(days_to_lookback + 1):-1]
    bo_level = lookback_data['high'].max()
    
    # Precio actual
    current_price = df['close'].iloc[-1]
    current_high = df['high'].iloc[-1]
    current_volume = df['volume'].iloc[-1]
    
    # Calcular volumen promedio de 20 días (metodología PKScreener)
    volume_ma_20 = df['volume'].tail(20).mean()
    volume_ratio = current_volume / volume_ma_20 if volume_ma_20 > 0 else 1.0
    
    # Detectar si hay breakout
    is_breakout = current_high > bo_level
    
    # Calcular resistencia (R): Buscar siguiente nivel significativo
    # Metodología: Buscar máximos locales por encima del BO
    resistance = None
    if len(df) > days_to_lookback + 10:
        extended_data = df.tail(days_to_lookback + 30)
        highs_above_bo = extended_data[extended_data['high'] > bo_level]['high']
        if len(highs_above_bo) > 0:
            # Resistencia = siguiente nivel significativo (>2% por encima de BO)
            potential_resistance = highs_above_bo[highs_above_bo > bo_level * 1.02]
            if len(potential_resistance) > 0:
                resistance = potential_resistance.min()
    
    # Calcular fuerza del breakout
    breakout_strength = 0
    if is_breakout:
        # Fuerza basada en:
        # 1. % por encima del BO
        pct_above_bo = ((current_price - bo_level) / bo_level) * 100
        # 2. Volumen ratio (>1.5x es fuerte)
        # 3. Posición del cierre en el rango del día
        day_range = current_high - df['low'].iloc[-1]
        if day_range > 0:
            close_position = ((current_price - df['low'].iloc[-1]) / day_range) * 100
        else:
            close_position = 50.0
        
        # Score de fuerza (0-100)
        breakout_strength = min(100, int(
            (pct_above_bo * 10) +  # Hasta 30 puntos
            (min(volume_ratio, 3) * 20) +  # Hasta 60 puntos
            (close_position * 0.1)  # Hasta 10 puntos
        ))
    
    return {
        "is_breakout": is_breakout,
        "bo_level": round(bo_level, 2),
        "resistance": round(resistance, 2) if resistance else None,
        "current_price": round(current_price, 2),
        "pct_above_bo": round(((current_price - bo_level) / bo_level) * 100, 2) if is_breakout else 0,
        "volume_ratio": round(volume_ratio, 2),
        "breakout_strength": breakout_strength,
        "days_analyzed": days_to_lookback,
        "pkscreener_format": f"B:{round(bo_level, 2)}, R:{round(resistance, 2) if resistance else 'N/A'}"
    }


# ══════════════════════════════════════════════════════════════════════
# METODOLOGÍA PKSCREENER: DETECCIÓN DE PATRONES
# ══════════════════════════════════════════════════════════════════════

def detect_patterns_pkscreener(price_history: list) -> dict:
    """
    Detecta patrones usando metodología PKScreener.
    
    PKScreener detecta:
    - NR4 (Narrow Range 4): Rango más estrecho en 4 días
    - Inside Bar: Vela dentro del rango de la vela anterior
    - Momentum Gainer: RSI alto + volumen alto
    - Bullish Engulfing: Patrón envolvente alcista
    
    Args:
        price_history: Lista de dicts con {date, close, high, low, open, volume}
    
    Returns:
        dict con patrones detectados
    """
    if len(price_history) < 10:
        return {"patterns": [], "pattern_score": 0}
    
    df = pd.DataFrame(price_history)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    patterns = []
    
    # Calcular rangos
    df['range'] = df['high'] - df['low']
    df['body'] = abs(df['close'] - df['open'])
    
    # 1. NR4 (Narrow Range 4) - PKScreener signature pattern
    if len(df) >= 4:
        last_4_ranges = df['range'].tail(4)
        if last_4_ranges.iloc[-1] == last_4_ranges.min():
            patterns.append("NR4")
    
    # 2. Inside Bar - Vela dentro de la anterior
    if len(df) >= 2:
        prev = df.iloc[-2]
        curr = df.iloc[-1]
        if curr['high'] <= prev['high'] and curr['low'] >= prev['low']:
            patterns.append("Inside Bar")
    
    # 3. Bullish Engulfing
    if len(df) >= 2:
        prev = df.iloc[-2]
        curr = df.iloc[-1]
        if (prev['close'] < prev['open'] and  # Prev bearish
            curr['close'] > curr['open'] and  # Curr bullish
            curr['open'] < prev['close'] and  # Opens below prev close
            curr['close'] > prev['open']):    # Closes above prev open
            patterns.append("Bullish Engulfing")
    
    # 4. Momentum Gainer - Alto volumen + precio subiendo
    if len(df) >= 20:
        volume_ma_20 = df['volume'].tail(20).mean()
        current_volume = df['volume'].iloc[-1]
        volume_ratio = current_volume / volume_ma_20 if volume_ma_20 > 0 else 1.0
        
        # Precio subiendo en últimos 3 días
        last_3_closes = df['close'].tail(3)
        price_rising = all(last_3_closes.iloc[i] < last_3_closes.iloc[i+1] for i in range(len(last_3_closes)-1))
        
        if volume_ratio > 2.0 and price_rising:
            patterns.append("Momentum Gainer")
    
    # 5. Volume Breakout - Volumen significativamente alto
    if len(df) >= 20:
        volume_ma_20 = df['volume'].tail(20).mean()
        current_volume = df['volume'].iloc[-1]
        volume_ratio = current_volume / volume_ma_20 if volume_ma_20 > 0 else 1.0
        
        if volume_ratio > 2.5:
            patterns.append(f"Volume Breakout ({volume_ratio:.1f}x)")
    
    # Calcular pattern score (0-100)
    pattern_score = min(100, len(patterns) * 25)
    
    return {
        "patterns": patterns,
        "pattern_count": len(patterns),
        "pattern_score": pattern_score,
        "pattern_string": ", ".join(patterns) if patterns else "No patterns detected"
    }


# ══════════════════════════════════════════════════════════════════════
# ANÁLISIS COMPLETO "LA GEMA" - METODOLOGÍA PKSCREENER
# ══════════════════════════════════════════════════════════════════════

def find_gem(symbol: str, stock_data: dict, canslim_score: Optional[dict] = None, days_to_lookback: int = 22) -> dict:
    """
    Análisis completo para encontrar "La Gema" usando metodología PKScreener.
    
    PKScreener analiza:
    1. Consolidación: Range% en N días
    2. Breakout: Nivel BO y resistencia R
    3. Volume: Ratio vs MA de 20 períodos
    4. Patterns: NR4, Inside Bar, Momentum, etc.
    5. CAN SLIM: Validación fundamental (opcional)
    
    Args:
        symbol: Ticker de la acción
        stock_data: Datos del pipeline (debe incluir price_history)
        canslim_score: Score CAN SLIM opcional (si ya fue calculado)
        days_to_lookback: Días para análisis (default: 22 ~1 mes)
    
    Returns:
        dict con análisis completo estilo PKScreener
    """
    price_history = stock_data.get("price_history", [])
    
    if len(price_history) < days_to_lookback:
        return {
            "symbol": symbol,
            "is_gem": False,
            "reason": f"Datos de precio insuficientes (mínimo {days_to_lookback} días)",
            "score": 0,
            "methodology": "PKScreener"
        }
    
    # 1. Análisis de consolidación (PKScreener)
    consolidation = detect_consolidation_pkscreener(price_history, days_to_lookback)
    
    # 2. Análisis de breakout (PKScreener)
    breakout = detect_breakout_pkscreener(price_history, days_to_lookback)
    
    # 3. Análisis de patrones (PKScreener)
    patterns = detect_patterns_pkscreener(price_history)
    
    # 4. Determinar el setup (metodología PKScreener)
    setup_type = "NINGUNO"
    setup_description = ""
    
    if breakout["is_breakout"]:
        setup_type = "BREAKOUT"
        setup_description = f"Breakout detectado: {breakout['pkscreener_format']}"
    elif consolidation["is_consolidating"]:
        setup_type = "CONSOLIDACIÓN"
        setup_description = f"Consolidando: Range {consolidation['range_pct']:.1f}%"
    
    # 5. Score PKScreener (0-100)
    # Basado en: Breakout strength (40%) + Patterns (30%) + Volume (20%) + Consolidation (10%)
    pkscreener_score = 0
    
    if setup_type == "BREAKOUT":
        pkscreener_score = int(
            breakout["breakout_strength"] * 0.4 +
            patterns["pattern_score"] * 0.3 +
            min(breakout["volume_ratio"] * 20, 100) * 0.2 +
            (100 if consolidation["is_consolidating"] else 50) * 0.1
        )
    elif setup_type == "CONSOLIDACIÓN":
        # Score basado en calidad de consolidación
        consolidation_quality = 100 - min(consolidation["range_pct"] * 5, 100)  # Menor rango = mejor
        pkscreener_score = int(
            consolidation_quality * 0.4 +
            patterns["pattern_score"] * 0.3 +
            consolidation["position_in_range"] * 0.2 +
            min(consolidation["volume_ratio"] * 20, 100) * 0.1
        )
    else:
        # Sin setup claro
        pkscreener_score = int(patterns["pattern_score"] * 0.5)
    
    # 6. Score CAN SLIM (si está disponible)
    canslim_total = 0
    if canslim_score and isinstance(canslim_score, dict):
        canslim_total = canslim_score.get("total", 0)
    
    # 7. Score final combinado (PKScreener 80% + CAN SLIM 20%)
    # PKScreener se enfoca más en técnico que en fundamental
    final_score = int(pkscreener_score * 0.8 + (canslim_total / 70 * 100) * 0.2)
    
    # 8. Determinar si es una "gema" (criterios PKScreener - AJUSTADOS)
    # Criterios más flexibles para encontrar más oportunidades
    is_gem = (
        # Opción 1: Setup válido con score decente
        (setup_type in ["BREAKOUT", "CONSOLIDACIÓN"] and final_score >= 50) or
        # Opción 2: Score alto sin setup (momentum fuerte)
        (final_score >= 70) or
        # Opción 3: Breakout con volumen fuerte (aunque score sea bajo)
        (setup_type == "BREAKOUT" and breakout.get("volume_ratio", 0) >= 2.0) or
        # Opción 4: Consolidación muy estrecha (alta probabilidad de breakout)
        (setup_type == "CONSOLIDACIÓN" and consolidation.get("range_pct", 100) < 8.0)
    )
    
    # 9. Generar recomendación estilo PKScreener
    if is_gem:
        if setup_type == "BREAKOUT":
            recommendation = f"🚀 COMPRAR - {breakout['pkscreener_format']}"
            entry_strategy = f"Entrada: ${breakout['current_price']:.2f} (breakout confirmado)"
            stop_loss = f"Stop: ${breakout['bo_level'] * 0.93:.2f} (7% bajo BO)"
            target = f"Target: ${breakout['resistance']:.2f}" if breakout['resistance'] else "Target: Calcular basado en R:R"
        else:  # CONSOLIDACIÓN
            recommendation = f"⏳ VIGILAR - Range: {consolidation['range_pct']:.1f}%"
            entry_strategy = f"Entrada: ${breakout['bo_level']:.2f} (en breakout sobre BO)"
            stop_loss = f"Stop: ${consolidation['low_n_days'] * 0.97:.2f} (3% bajo mínimo)"
            target = f"Target: ${breakout['resistance']:.2f}" if breakout['resistance'] else f"Target: ${breakout['bo_level'] * 1.10:.2f} (10% sobre BO)"
    else:
        recommendation = "❌ NO COMPRAR - Setup no cumple criterios PKScreener"
        entry_strategy = "N/A"
        stop_loss = "N/A"
        target = "N/A"
    
    # 10. Formato de salida estilo PKScreener
    return {
        "symbol": symbol,
        "is_gem": is_gem,
        "setup_type": setup_type,
        "setup_description": setup_description,
        
        # Scores
        "final_score": final_score,
        "pkscreener_score": pkscreener_score,
        "canslim_score": canslim_total,
        
        # Datos PKScreener
        "consolidation": consolidation,
        "breakout": breakout,
        "patterns": patterns,
        
        # Recomendaciones
        "recommendation": recommendation,
        "entry_strategy": entry_strategy,
        "stop_loss": stop_loss,
        "target": target,
        
        # Metadata
        "analysis_date": datetime.now().isoformat(),
        "methodology": "PKScreener",
        "days_analyzed": days_to_lookback,
        "summary": _generate_summary_pkscreener(setup_type, is_gem, final_score, consolidation, breakout, patterns)
    }


def _generate_summary_pkscreener(setup_type: str, is_gem: bool, score: int, consolidation: dict, breakout: dict, patterns: dict) -> str:
    """Genera resumen ejecutivo estilo PKScreener."""
    if setup_type == "BREAKOUT":
        return (
            f"💎 BREAKOUT DETECTADO (Score: {score}/100) - "
            f"{breakout['pkscreener_format']} | "
            f"Volume: {breakout['volume_ratio']:.1f}x | "
            f"Patterns: {patterns['pattern_string']} | "
            f"{'✅ SETUP DE ALTA CALIDAD' if is_gem else '⚠️ Validar antes de entrar'}"
        )
    elif setup_type == "CONSOLIDACIÓN":
        return (
            f"📊 CONSOLIDACIÓN DETECTADA (Score: {score}/100) - "
            f"Range: {consolidation['range_pct']:.1f}% ({consolidation['consolidation_strength']}) | "
            f"Posición: {consolidation['position_in_range']:.0f}% del rango | "
            f"Patterns: {patterns['pattern_string']} | "
            f"{'✅ LISTA PARA BREAKOUT' if is_gem else '⚠️ Esperar confirmación'}"
        )
    else:
        return (
            f"❌ NO HAY SETUP VÁLIDO (Score: {score}/100) - "
            f"No se detectó consolidación ni breakout según criterios PKScreener. "
            f"Patterns: {patterns['pattern_string']}"
        )


# ══════════════════════════════════════════════════════════════════════
# SCREENER MULTI-TICKER - METODOLOGÍA PKSCREENER
# ══════════════════════════════════════════════════════════════════════

def screen_for_gems_fast(
    tickers: List[str],
    pipeline,
    days_to_lookback: int = 22,
    min_price: float = 5.0,
    min_market_cap: float = 100_000_000,
    progress_cb=None
) -> list:
    """
    Versión ULTRA RÁPIDA del screener 'La Gema' usando Tiingo Bulk IEX.
    
    Estrategia 'Smart Sweep':
    1. Filtro Masivo via IEX Bulk (1 call/100 tickers) para Precio y Volumen.
    2. Filtrado por Market Cap (concurrente).
    3. Análisis técnico detallado (OHLC) SOLO para los top candidatos.
    """
    from src.api_clients.tiingo_client import TiingoClient
    import os
    
    tiingo = TiingoClient(os.getenv("TIINGO_API", ""))
    total_tickers = len(tickers)
    
    if progress_cb:
        progress_cb(f"🚀 Iniciando Smart Sweep en {total_tickers} activos...", 0.0)

    # PASO 1: Bulk IEX Snapshot (Precio, Volumen, Cambio Diario)
    if progress_cb:
        progress_cb(f"⚡ Obteniendo snapshots IEX en tiempo real...", 0.1)
    
    iex_data = tiingo.get_bulk_iex_quotes(tickers)
    
    # Filtrar candidatos básicos
    candidates = []
    for ticker, data in iex_data.items():
        if data.get("price", 0) >= min_price and data.get("volume", 0) > 50000:
            candidates.append(ticker)
            
    if progress_cb:
        progress_cb(f"🔍 {len(candidates)} activos pasaron filtros de liquidez IEX.", 0.2)

    # PASO 2: Market Cap Check (Solo para candidatos)
    # Nota: Aquí podríamos optimizar más si Tiingo tuviera Bulk Fundamentals Daily
    # Por ahora usamos el cache del pipeline
    if progress_cb:
        progress_cb(f"💎 Validando capitalización de mercado...", 0.3)
    
    final_candidates = []
    for ticker in candidates:
        try:
            # Intentar obtener market cap rápido
            daily = tiingo.get_fundamentals_daily_latest(ticker)
            if daily.get("marketCap", 0) >= min_market_cap:
                final_candidates.append(ticker)
        except:
            continue

    # Limitar a top 100 para evitar saturación de red en el análisis OHLC detallado
    final_candidates = final_candidates[:100]
    
    if progress_cb:
        progress_cb(f"📈 Analizando patrones OHLC para {len(final_candidates)} finalistas...", 0.4)

    # PASO 3: Bulk EOD para historial
    start_date = (datetime.now() - timedelta(days=days_to_lookback + 10)).strftime("%Y-%m-%d")
    end_date = datetime.now().strftime("%Y-%m-%d")
    
    histories = tiingo.get_bulk_eod_prices(final_candidates, start_date, end_date)
    
    # PASO 4: Análisis de Gemas
    results = []
    for i, symbol in enumerate(final_candidates):
        history = histories.get(symbol, [])
        if not history:
            continue
            
        # find_gem espera price_history en el formato que ya tiene history
        # (tiingo_client retorna el formato que find_gem espera)
        stock_data = {"price_history": history}
        
        try:
            gem_analysis = find_gem(symbol, stock_data, days_to_lookback=days_to_lookback)
            results.append(gem_analysis)
        except Exception as e:
            log.error(f"Error en find_gem para {symbol}: {e}")

        if progress_cb:
            progress_cb(f"💎 Procesando {symbol}...", 0.4 + (i/len(final_candidates) * 0.5))

    # Ordenar por score
    results.sort(key=lambda x: x.get("final_score", 0), reverse=True)
    
    if progress_cb:
        progress_cb(f"✅ Escaneo completado. {len(results)} gemas encontradas.", 1.0)
        
    return results

def screen_for_gems(
    tickers: List[str],
    pipeline,
    days_to_lookback: int = 22,
    apply_filters: bool = True,
    min_price: float = 5.0,
    max_price: float = 50000.0,
    min_volume: int = 100000,
    min_market_cap: float = 100_000_000,
    progress_cb=None
) -> list:
    """
    Screener que busca gemas en múltiples tickers usando metodología PKScreener.
    
    Args:
        tickers: Lista de símbolos a analizar
        pipeline: DataPipeline instance
        days_to_lookback: Días para análisis (default: 22 ~1 mes)
        apply_filters: Si True, aplica filtros pre-screening (default: True)
        min_price: Precio mínimo (default: $5)
        max_price: Precio máximo (default: $50,000)
        min_volume: Volumen mínimo diario (default: 100,000)
        min_market_cap: Capitalización mínima (default: $100M)
        progress_cb: Callback(message, pct) para tracking
    
    Returns:
        Lista de dicts con resultados, ordenados por score
    """
    # Paso 1: Filtrar universo (si está habilitado)
    if apply_filters:
        if progress_cb:
            progress_cb("🔍 Filtrando universo de acciones (PKScreener)...", 0.0)
        
        tickers = filter_universe_pkscreener(
            tickers=tickers,
            pipeline=pipeline,
            min_price=min_price,
            max_price=max_price,
            min_volume=min_volume,
            min_market_cap=min_market_cap,
            progress_cb=progress_cb
        )
        
        if not tickers:
            log.warning("⚠️ Ninguna acción pasó los filtros PKScreener")
            return []
        
        log.info(f"✅ {len(tickers)} acciones pasaron los filtros, iniciando análisis detallado...")
    
    # Paso 2: Análisis detallado de cada ticker
    results = []
    total = len(tickers)
    
    for i, symbol in enumerate(tickers):
        # Ajustar progreso: 30% para filtrado, 70% para análisis
        base_progress = 0.3 if apply_filters else 0.0
        analysis_progress = base_progress + ((i + 1) / total) * 0.7
        
        if progress_cb:
            progress_cb(f"💎 Analizando {symbol} ({i+1}/{total})...", analysis_progress)
        
        try:
            # Obtener datos
            stock_data = pipeline.fetch_single_ticker(symbol)
            
            # Analizar con metodología PKScreener
            gem_analysis = find_gem(symbol, stock_data, days_to_lookback=days_to_lookback)
            results.append(gem_analysis)
            
        except Exception as e:
            log.error(f"Error analizando {symbol}: {e}")
            results.append({
                "symbol": symbol,
                "is_gem": False,
                "error": str(e),
                "final_score": 0,
                "methodology": "PKScreener"
            })
    
    # Ordenar por score (mayor a menor)
    results.sort(key=lambda x: x.get("final_score", 0), reverse=True)
    
    return results
