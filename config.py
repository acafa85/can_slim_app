"""Configuración centralizada del CAN SLIM Screener."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar .env desde la raíz del proyecto
_env_path = Path(__file__).parent / ".env"
load_dotenv(_env_path, override=True)

# ── Ollama (LLM Local) ────────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "gemma4")
OLLAMA_FALLBACK_MODEL = "gemma4"

# ── APIs de Datos ─────────────────────────────────────────────────────
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "")
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")
SEC_API_KEY = os.getenv("SEC_API_KEY", "")
EXTERNAL_NEWS_API_KEY = os.getenv("EXTERNAL_NEWS_API_KEY", "")
FMP_API_KEY = os.getenv("FMP_API_KEY", "")
TIINGO_API_KEY = os.getenv("TIINGO_API", "")

# ── Tiingo Configuration ──────────────────────────────────────────────
USE_TIINGO_PRIMARY = os.getenv("USE_TIINGO_PRIMARY", "true").lower() == "true"
TIINGO_BULK_MAX_TICKERS = int(os.getenv("TIINGO_BULK_MAX_TICKERS", "20"))  # Free tier safety

# ── APIs de LLM Cloud (multi-proveedor — de TradingAgents) ───────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
XAI_API_KEY = os.getenv("XAI_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

# ── Configuración del Motor de Debate (TradingAgents) ────────────────
# Número de rondas de debate Bull vs Bear (1 = rápido, 2 = estándar, 3 = profundo)
DEBATE_ROUNDS = int(os.getenv("DEBATE_ROUNDS", "2"))
# Habilitar análisis multi-agente en el Informe Maestro
ENABLE_TRADING_AGENTS = os.getenv("ENABLE_TRADING_AGENTS", "false").lower() == "true"
# Usar motor paralelo (5 llamadas paralelas + 1 final = ~3-4 min vs 15 min secuencial)
USE_PARALLEL_AGENTS = os.getenv("USE_PARALLEL_AGENTS", "true").lower() == "true"

# ── Cache y Performance ───────────────────────────────────────────────
CACHE_TTL_SECONDS = 3600  # 1 hora
TOP_N = 10

# Number of parallel Ollama workers (safe at 5 now because we have an inference lock to protect RAM without losing I/O parallelism)
LLM_PARALLEL_WORKERS = int(os.getenv("LLM_PARALLEL_WORKERS", "5"))

PREDICTION_DAYS_FREE = 30
PREDICTION_DAYS_PREMIUM = 365

MAX_TICKERS_FREE = 1
MAX_TICKERS_PREMIUM = 10
MAX_PARALLEL_WORKERS = 5
ANALYSIS_TIMEOUT_SECONDS = 180
YAHOO_PRICE_HISTORY_PERIOD = "2y"
