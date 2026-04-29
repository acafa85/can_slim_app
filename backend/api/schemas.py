from pydantic import BaseModel, Field
from typing import List, Dict, Any, Literal, Optional, Union

class TickerRequest(BaseModel):
    ticker: str

class AnalysisMetadata(BaseModel):
    trend_color: str
    icon_type: str
    status_label: str

class CanslimScore(BaseModel):
    total: int
    grade: str
    scores: Dict[str, int]
    executive_summary: str

class AlphaMomentumData(BaseModel):
    alpha_score: float
    grade: str
    regime_emoji: Optional[str] = None
    momentum: Optional[Dict[str, float]] = None
    quality: Optional[Dict[str, Any]] = None
    vol_regime: Optional[Dict[str, Any]] = None
    ok: bool = True

class FullAnalysisResponse(BaseModel):
    ticker: str
    price: float
    canslim: Optional[CanslimScore] = None
    alpha: Optional[AlphaMomentumData] = None
    verdict: Dict[str, Any]
    institutional_flow: Dict[str, Any]
    institutional_pulse: Optional[Dict[str, Any]] = None
    valuation_matrix: Optional[Dict[str, Any]] = None
    prediction_30d: Dict[str, Any]
    dcf: Dict[str, Any]
    social_sentiment: Dict[str, Any]
    metadata: AnalysisMetadata


# --- Market / Screener schemas ---

class ScreenerItem(BaseModel):
    ticker: str
    name: str
    sector: str
    market_cap: Optional[float] = None
    price: float
    change_percent: float
    pe_ratio: Optional[float] = None
    eps: Optional[float] = None
    dividend_yield: Optional[float] = None
    beta: Optional[float] = None
    trend_7d: Optional[List[float]] = None
    rsi_14: Optional[int] = None
    volume_avg: Optional[int] = None


class QuoteData(BaseModel):
    price: float
    change_percent: float
    pe_ratio: Optional[float] = None
    market_cap: Optional[float] = None


class QuoteErrorEntry(BaseModel):
    error: str  # "not_found" | "api_error"


# --- Health schema ---

class HealthResponse(BaseModel):
    status: str
    engine: str
    env_status: Dict[str, bool]


# --- Chat schemas ---

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    stream: Optional[bool] = False
    portfolio: Optional[List[Dict[str, Any]]] = None
    language: Optional[str] = "es"

class ChatResponse(BaseModel):
    content: str
    ticker_context: Optional[str] = None # For indicating if a specific ticker was analyzed


# --- Backtesting schemas ---

class BacktestRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=1, max_length=10)
    start_date: str  # ISO 8601
    end_date: str  # ISO 8601
    initial_capital: float = Field(..., gt=0)
    benchmark: str = "SPY"


class BacktestStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    error: str | None = None


class EquityCurvePoint(BaseModel):
    date: str  # ISO 8601 date
    value: float


class BacktestMetrics(BaseModel):
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float


class BacktestSummary(BaseModel):
    initial_capital: float
    final_value: float
    total_return: float
    total_trades: int


class BacktestResult(BaseModel):
    job_id: str
    status: str
    equity_curve: list[EquityCurvePoint]
    benchmark_curve: list[EquityCurvePoint]
    metrics: BacktestMetrics
    summary: BacktestSummary
