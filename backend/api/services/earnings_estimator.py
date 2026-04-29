"""
Motor de Estimación de Earnings — módulo puro sin side effects.

Calcula fechas estimadas de próximos reportes de earnings a partir de
datos históricos de Tiingo Fundamentals Statements usando intervalos
promedio entre reportes trimestrales consecutivos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class QuarterlyReport:
    """Reporte trimestral histórico extraído de Tiingo Statements."""
    year: int
    quarter: int
    date: str        # YYYY-MM-DD (fecha del reporte/filing)
    eps: float
    revenue: float


@dataclass
class EarningsEstimate:
    """Resultado de la estimación del motor."""
    symbol: str
    estimated_date: str      # YYYY-MM-DD
    hour: str                # "BMO" | "AMC" | "TBD"
    confidence: str          # "high" | "low"
    last_report_date: str
    avg_interval_days: float


@dataclass
class EarningsEntry:
    """Entrada completa para el calendario (respuesta del endpoint)."""
    symbol: str
    name: str
    estimated_date: str
    hour: str
    marketCap: float
    sector: str
    industry: str
    eps: float
    price: float
    change_pct: float


@dataclass
class EarningsDetail:
    """Detalle completo de un símbolo (respuesta del endpoint de detalle)."""
    symbol: str
    name: str
    sector: str
    industry: str
    estimated_date: str
    hour: str
    quarterly_history: list[QuarterlyReport] = field(default_factory=list)
    company_metrics: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Pure helper functions
# ---------------------------------------------------------------------------

# Quarter end dates used when the raw statement has no explicit ``date``.
_QUARTER_END: dict[int, tuple[int, int]] = {
    1: (3, 31),   # Q1 → March 31
    2: (6, 30),   # Q2 → June 30
    3: (9, 30),   # Q3 → September 30
    4: (12, 31),  # Q4 → December 31
}


def extract_report_dates(raw_statements: list[dict]) -> list[QuarterlyReport]:
    """Extract quarterly reports from raw Tiingo Statements data.

    For each statement entry the function:
    * Uses the ``date`` field when present, otherwise reconstructs an
      approximate date from ``year`` / ``quarter`` using fiscal quarter-end
      conventions (Q1→Mar 31, Q2→Jun 30, Q3→Sep 30, Q4→Dec 31).
    * Pulls ``eps`` and ``revenue`` from
      ``statementData.incomeStatement``.

    Returns the last 8 quarters sorted chronologically (oldest first).
    """
    reports: list[QuarterlyReport] = []

    for stmt in raw_statements:
        year = stmt.get("year")
        quarter = stmt.get("quarter")
        if year is None or quarter is None:
            continue

        # --- resolve date ---------------------------------------------------
        raw_date = stmt.get("date")
        if raw_date:
            # Tiingo may return full ISO timestamps; keep only the date part.
            report_date = str(raw_date)[:10]
        else:
            month, day = _QUARTER_END.get(quarter, (12, 31))
            report_date = f"{year}-{month:02d}-{day:02d}"

        # --- extract eps & revenue from incomeStatement ---------------------
        eps: float = 0.0
        revenue: float = 0.0

        statement_data = stmt.get("statementData") or {}
        income_items: list[dict] = statement_data.get("incomeStatement") or []

        for item in income_items:
            code = item.get("dataCode", "")
            value = item.get("value")
            if value is None:
                continue
            if code == "eps":
                eps = float(value)
            elif code == "revenue":
                revenue = float(value)

        reports.append(
            QuarterlyReport(
                year=int(year),
                quarter=int(quarter),
                date=report_date,
                eps=eps,
                revenue=revenue,
            )
        )

    # Sort chronologically by date, then take the last 8 quarters.
    reports.sort(key=lambda r: r.date)
    return reports[-8:]


def _parse_date(d: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date object."""
    return date.fromisoformat(d)


def adjust_to_weekday(d: str) -> str:
    """If *d* falls on a weekend, shift it to the preceding Friday.

    Parameters
    ----------
    d : str
        ISO date string (YYYY-MM-DD).

    Returns
    -------
    str
        Adjusted ISO date string guaranteed to be Mon-Fri.
    """
    dt = _parse_date(d)
    weekday = dt.weekday()  # Mon=0 … Sun=6
    if weekday == 5:        # Saturday → Friday
        dt -= timedelta(days=1)
    elif weekday == 6:      # Sunday → Friday
        dt -= timedelta(days=2)
    return dt.isoformat()


def classify_hour(report_dates: list[str]) -> str:
    """Classify the expected reporting hour as BMO, AMC, or TBD.

    The heuristic is simple: if the majority of historical report dates
    fall in the first half of the month (day ≤ 15) we label BMO; if the
    majority fall in the second half we label AMC.  When there is no
    clear majority (tie or empty list) we return TBD.

    This is a rough proxy — Tiingo Statements don't carry an explicit
    hour field, so we use the day-of-month pattern as a stand-in.
    """
    if len(report_dates) < 2:
        return "TBD"

    first_half = 0
    second_half = 0
    for d in report_dates:
        day = _parse_date(d).day
        if day <= 15:
            first_half += 1
        else:
            second_half += 1

    if first_half > second_half:
        return "BMO"
    if second_half > first_half:
        return "AMC"
    return "TBD"


def estimate_next_earnings(
    report_dates: list[str],
    reference_date: str | None = None,
) -> EarningsEstimate | None:
    """Pure function: given historical report dates, estimate the next earnings date.

    Parameters
    ----------
    report_dates : list[str]
        ISO date strings of historical quarterly report dates, in any order.
    reference_date : str | None
        ISO date string used as "today".  Defaults to ``date.today()``.

    Returns
    -------
    EarningsEstimate | None
        The estimate, or ``None`` when fewer than 2 dates are provided.
    """
    if len(report_dates) < 2:
        return None

    # Sort chronologically
    sorted_dates = sorted(report_dates, key=lambda d: _parse_date(d))

    # Calculate intervals between consecutive reports
    intervals: list[int] = []
    for i in range(1, len(sorted_dates)):
        delta = (_parse_date(sorted_dates[i]) - _parse_date(sorted_dates[i - 1])).days
        intervals.append(delta)

    avg_interval = sum(intervals) / len(intervals)

    last_report = _parse_date(sorted_dates[-1])
    ref = _parse_date(reference_date) if reference_date else date.today()

    # Project next date
    projected = last_report + timedelta(days=round(avg_interval))

    # If projected date is in the past (or today), advance by another interval
    while projected <= ref:
        projected += timedelta(days=round(avg_interval))

    # Adjust weekends to preceding Friday
    adjusted = adjust_to_weekday(projected.isoformat())

    # Confidence
    confidence = "high" if len(report_dates) >= 4 else "low"

    # Hour classification
    hour = classify_hour(report_dates)

    return EarningsEstimate(
        symbol="",  # caller fills this in
        estimated_date=adjusted,
        hour=hour,
        confidence=confidence,
        last_report_date=sorted_dates[-1],
        avg_interval_days=round(avg_interval, 2),
    )
