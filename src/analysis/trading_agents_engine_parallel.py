"""
Motor de Trading Agents OPTIMIZADO con ejecución paralela.

Arquitectura:
- Etapa 1 (paralelo): 4 analistas (noticias, fundamentales, técnico, social) → ~60s
- Etapa 2 (fusionado): Debate Bull vs Bear en 1 sola llamada → ~60s
- Etapa 3 (final): Risk Manager decisión final → ~60s

Total: ~3-4 minutos (vs 15 minutos en versión secuencial)
"""

import logging
from datetime import datetime
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

# Importar funciones del motor original
from src.analysis.trading_agents_engine import (
    _run_news_analyst,
    _run_fundamentals_analyst,
    _run_market_analyst,
    _run_social_analyst,
    _run_risk_manager,
    _extract_signal,
    _research_memory,
    _risk_memory,
)

from src.utils.json_parser import parse_json

log = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
# ETAPA 2: DEBATE BULL VS BEAR FUSIONADO (1 sola llamada LLM)
# ══════════════════════════════════════════════════════════════════════

BULL_BEAR_FUSION_SYSTEM = """Eres un panel de debate de inversión con dos perspectivas:

1. ANALISTA ALCISTA (Bull): Busca razones para comprar, identifica catalizadores positivos
2. ANALISTA BAJISTA (Bear): Busca riesgos, identifica señales de alerta

Tu tarea es generar AMBOS argumentos (bull y bear) en una sola respuesta estructurada.

FORMATO DE RESPUESTA (JSON):
{
  "bull_analysis": {
    "main_thesis": "Tesis principal alcista en 2-3 oraciones",
    "key_catalysts": ["Catalizador 1", "Catalizador 2", "Catalizador 3"],
    "technical_support": "Análisis técnico que apoya la tesis alcista",
    "risk_reward": "Evaluación riesgo/recompensa desde perspectiva alcista",
    "conviction_level": 1-10
  },
  "bear_analysis": {
    "main_thesis": "Tesis principal bajista en 2-3 oraciones",
    "key_risks": ["Riesgo 1", "Riesgo 2", "Riesgo 3"],
    "technical_concerns": "Señales técnicas preocupantes",
    "downside_scenario": "Escenario bajista más probable",
    "conviction_level": 1-10
  },
  "synthesis": {
    "balanced_view": "Síntesis equilibrada considerando ambas perspectivas",
    "key_decision_factors": ["Factor 1", "Factor 2", "Factor 3"],
    "recommended_action": "BUY | SELL | HOLD",
    "position_sizing": "Sugerencia de tamaño de posición (% cartera)",
    "entry_strategy": "Estrategia de entrada recomendada",
    "exit_strategy": "Estrategia de salida recomendada"
  }
}

Sé objetivo, riguroso y considera AMBAS perspectivas con igual profundidad."""


def _run_bull_bear_fusion(
    llm_client,
    ticker: str,
    reports: dict,
) -> dict:
    """
    Ejecuta análisis Bull vs Bear en UNA sola llamada LLM.
    
    Args:
        llm_client: Cliente LLM
        ticker: Símbolo de la acción
        reports: Dict con {news, fundamentals, market, social}
    
    Returns:
        dict con bull_analysis, bear_analysis, synthesis
    """
    
    prompt = f"""Analiza {ticker} desde AMBAS perspectivas (alcista y bajista).

═══ INFORME DE NOTICIAS ═══
{reports.get('news', 'No disponible')}

═══ INFORME FUNDAMENTAL ═══
{reports.get('fundamentals', 'No disponible')}

═══ INFORME TÉCNICO ═══
{reports.get('market', 'No disponible')}

═══ INFORME SOCIAL ═══
{reports.get('social', 'No disponible')}

Genera un análisis completo con argumentos alcistas, bajistas y una síntesis equilibrada.
Responde en formato JSON según el esquema especificado."""

    try:
        response = llm_client.generate(prompt, system=BULL_BEAR_FUSION_SYSTEM)
        
        # Intentar parsear JSON
        result = parse_json(response)
        if result:
            return result
        else:
            log.warning(f"No se pudo extraer JSON del debate fusionado")
            return {
                "bull_analysis": {"main_thesis": "Error en parseo", "conviction_level": 5},
                "bear_analysis": {"main_thesis": "Error en parseo", "conviction_level": 5},
                "synthesis": {"recommended_action": "HOLD", "balanced_view": response[:500]}
            }
            
    except Exception as e:
        log.error(f"Bull/Bear fusion failed: {e}")
        return {
            "error": str(e),
            "bull_analysis": {"main_thesis": f"Error: {e}", "conviction_level": 5},
            "bear_analysis": {"main_thesis": f"Error: {e}", "conviction_level": 5},
            "synthesis": {"recommended_action": "HOLD", "balanced_view": "Error en análisis"}
        }


# ══════════════════════════════════════════════════════════════════════
# MOTOR PRINCIPAL PARALELO
# ══════════════════════════════════════════════════════════════════════

def run_trading_agents_parallel(
    ticker: str,
    llm_client,
    stock_data: dict,
    social_data: Optional[dict] = None,
    progress_cb=None,
) -> dict:
    """
    Motor de Trading Agents OPTIMIZADO con ejecución paralela.
    
    Arquitectura:
    - Etapa 1: 4 analistas en paralelo (60s)
    - Etapa 2: Debate Bull/Bear fusionado (60s)
    - Etapa 3: Risk Manager decisión final (60s)
    
    Total: ~3-4 minutos (vs 15 minutos secuencial)
    
    Args:
        ticker: Símbolo de la acción
        llm_client: Cliente LLM
        stock_data: Datos del pipeline
        social_data: Datos de sentimiento social (opcional)
        progress_cb: Callback(message, pct) para tracking
    
    Returns:
        dict con todos los análisis y decisión final
    """
    
    def _cb(msg, pct):
        if progress_cb:
            try:
                progress_cb(msg, pct)
            except Exception:
                pass
    
    results = {}
    errors = {}
    
    # ══════════════════════════════════════════════════════════════════
    # ETAPA 1: 4 ANALISTAS EN PARALELO (~60s)
    # ══════════════════════════════════════════════════════════════════
    
    _cb("🚀 Ejecutando 4 analistas en paralelo...", 0.05)
    
    analyst_tasks = {
        "news": lambda: _run_news_analyst(llm_client, ticker, stock_data),
        "fundamentals": lambda: _run_fundamentals_analyst(llm_client, ticker, stock_data),
        "market": lambda: _run_market_analyst(llm_client, ticker, stock_data),
        "social": lambda: _run_social_analyst(llm_client, ticker, social_data or {}),
    }
    
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fn): name for name, fn in analyst_tasks.items()}
        done_count = 0
        
        for future in as_completed(futures, timeout=900):
            name = futures[future]
            done_count += 1
            
            try:
                results[f"{name}_report"] = future.result()
                _cb(f"✅ {name.capitalize()} completado ({done_count}/4)", 0.05 + done_count * 0.15)
            except Exception as e:
                log.error(f"{name} analyst failed: {e}")
                errors[name] = str(e)
                results[f"{name}_report"] = f"Error en análisis de {name}: {e}"
    
    # ══════════════════════════════════════════════════════════════════
    # ETAPA 2: DEBATE BULL VS BEAR FUSIONADO (~60s)
    # ══════════════════════════════════════════════════════════════════
    
    _cb("⚔️ Ejecutando debate Bull vs Bear fusionado...", 0.65)
    
    reports = {
        "news": results.get("news_report", ""),
        "fundamentals": results.get("fundamentals_report", ""),
        "market": results.get("market_report", ""),
        "social": results.get("social_report", ""),
    }
    
    try:
        bull_bear_result = _run_bull_bear_fusion(llm_client, ticker, reports)
        results["bull_bear_analysis"] = bull_bear_result
        
        # Extraer para compatibilidad con formato anterior
        results["bull_arguments"] = [bull_bear_result.get("bull_analysis", {}).get("main_thesis", "")]
        results["bear_arguments"] = [bull_bear_result.get("bear_analysis", {}).get("main_thesis", "")]
        results["investment_plan"] = bull_bear_result.get("synthesis", {}).get("balanced_view", "")
        
    except Exception as e:
        log.error(f"Bull/Bear fusion failed: {e}")
        errors["bull_bear"] = str(e)
        results["bull_bear_analysis"] = {"error": str(e)}
        results["investment_plan"] = f"Error en debate: {e}"
    
    # ══════════════════════════════════════════════════════════════════
    # ETAPA 3: RISK MANAGER DECISIÓN FINAL (~60s)
    # ══════════════════════════════════════════════════════════════════
    
    _cb("🎯 Risk Manager tomando decisión final...", 0.85)
    
    try:
        # Preparar contexto para Risk Manager
        investment_plan = results.get("investment_plan", "")
        risk_debate = {
            "aggressive": bull_bear_result.get("bull_analysis", {}),
            "conservative": bull_bear_result.get("bear_analysis", {}),
            "neutral": bull_bear_result.get("synthesis", {}),
        }
        
        final_decision = _run_risk_manager(
            llm_client, ticker, investment_plan, risk_debate, _risk_memory
        )
        results["final_decision"] = final_decision
        
    except Exception as e:
        log.error(f"Risk Manager failed: {e}")
        errors["risk_manager"] = str(e)
        results["final_decision"] = f"Error en Risk Manager: {e}"
    
    # ══════════════════════════════════════════════════════════════════
    # EXTRAER SEÑAL FINAL
    # ══════════════════════════════════════════════════════════════════
    
    signal = _extract_signal(results.get("final_decision", ""))
    results["signal"] = signal
    
    results["ticker"] = ticker
    results["errors"] = errors
    results["timestamp"] = datetime.now().isoformat()
    results["execution_mode"] = "parallel"
    
    _cb(f"✅ Análisis paralelo completado. Señal: {signal}", 1.0)
    log.info(f"[TradingAgentsParallel] Análisis completado para {ticker}. Señal: {signal}")
    
    return results
