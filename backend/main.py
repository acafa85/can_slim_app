import os
import sys
import logging
from contextlib import asynccontextmanager
from urllib.parse import urlparse
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Configure structured logging format with request_id placeholder
class _RequestIdFormatter(logging.Formatter):
    """Formatter that injects request_id placeholder when not set."""
    def format(self, record: logging.LogRecord) -> str:
        if not hasattr(record, "request_id"):
            record.request_id = "-"
        return super().format(record)

_handler = logging.StreamHandler()
_handler.setFormatter(_RequestIdFormatter("[%(asctime)s] %(levelname)s %(name)s [%(request_id)s] %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[_handler])

# Path setup to ensure 'src' is importable
backend_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(backend_dir)
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

load_dotenv(os.path.join(root_dir, ".env"), override=True)

from backend.api.routers import (
    analysis, market, market_data, calendar, trending, investors, argentina, chat, charting, tiingo, ideas, forex, etfs, dividends, scoring, crypto, iex, news, dashboard, alerts, treemap, neural, gema, data, backtesting
)
from backend.api.services.alert_processor import start_alert_processor, stop_alert_processor
from backend.api.env_validator import validate_env
from backend.api.schemas import HealthResponse
from backend.api.cache_warmer import start_warmer, stop_warmer, get_cache_stats as warmer_stats
from backend.api.middleware import RequestLoggingMiddleware

logger = logging.getLogger(__name__)


def _parse_allowed_origins() -> list[str]:
    """Read ALLOWED_ORIGINS from env, validate each entry, and return a filtered list."""
    raw = os.environ.get("ALLOWED_ORIGINS", "").strip()
    candidates = [o.strip() for o in raw.split(",") if o.strip()] if raw else []

    if not candidates:
        return ["http://localhost:3000"]

    valid: list[str] = []
    for url in candidates:
        parsed = urlparse(url)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            valid.append(url)
        else:
            logger.warning("WARNING: Invalid ALLOWED_ORIGINS entry omitted: %s", url)

    return valid if valid else ["http://localhost:3000"]

# Module-level store for env validation results (populated at startup)
_env_status: dict[str, bool] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _env_status
    _env_status = validate_env()
    # Start the Background Cache Warmer
    await start_warmer()
    # Start the Alert Processor
    await start_alert_processor()
    logger.info("🚀 Mango.io API ready — Cache Warmer & Alert Processor active")
    yield
    # Graceful shutdown
    await stop_alert_processor()
    await stop_warmer()


app = FastAPI(
    title="Mango.io API Clone",
    description="High-performance financial intelligence engine serving Next.js Mango clone.",
    version="3.0.0",
    lifespan=lifespan,
)

# Mango-specific CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware (generates request ID, logs method/path/status/elapsed)
app.add_middleware(RequestLoggingMiddleware)

# Route registration
app.include_router(analysis.router, prefix="/api/v1/analysis")
app.include_router(market.router, prefix="/api/v1/market")
app.include_router(market_data.router, prefix="/api/v1/market-data")
app.include_router(calendar.router, prefix="/api/v1/calendar")
app.include_router(trending.router, prefix="/api/v1/trending")
app.include_router(investors.router, prefix="/api/v1/investors")
app.include_router(argentina.router, prefix="/api/v1/argentina")
app.include_router(chat.router, prefix="/api/v1/chat")
app.include_router(charting.router, prefix="/api/v1/charting")
app.include_router(tiingo.router, prefix="/api/v1/tiingo")
app.include_router(ideas.router, prefix="/api/v1/ideas")
app.include_router(forex.router, prefix="/api/v1/forex")
app.include_router(etfs.router, prefix="/api/v1/etfs")
app.include_router(dividends.router, prefix="/api/v1/dividends")
app.include_router(scoring.router, prefix="/api/v1/scoring")
app.include_router(crypto.router, prefix="/api/v1/crypto")
app.include_router(iex.router, prefix="/api/v1/iex")
app.include_router(news.router, prefix="/api/v1/news")
app.include_router(dashboard.router, prefix="/api/v1/dashboard")
app.include_router(alerts.router, prefix="/api/v1/alerts")
app.include_router(treemap.router, prefix="/api/v1/treemap")
app.include_router(neural.router, prefix="/api/v1/neural")
app.include_router(gema.router, prefix="/api/v1/gema")
app.include_router(data.router, prefix="/api/v1/data")
app.include_router(backtesting.router, prefix="/api/v1/backtesting")

@app.get("/")
async def root():
    return {
        "service": "Mango.io API",
        "status": "online",
        "documentation": "/docs"
    }

@app.get("/health", response_model=HealthResponse)
async def health():
    return {"status": "healthy", "engine": "FastAPI 0.100+", "env_status": _env_status}

@app.get("/api/v1/cache/stats")
async def cache_stats():
    """Monitor background cache warmer status and data freshness."""
    return {
        "warmer": warmer_stats(),
        "status": "active",
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)

