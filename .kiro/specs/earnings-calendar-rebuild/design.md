# Documento de Diseño — Reconstrucción del Calendario de Earnings

## Overview

Este diseño reemplaza el calendario de earnings roto del terminal Mango con una implementación robusta que estima fechas de earnings a partir de datos históricos de Tiingo Fundamentals Statements, en lugar de depender del campo `nextEarningsDate` que frecuentemente retorna `None`.

La solución se divide en tres capas:

1. **Motor de Estimación (backend):** Servicio Python puro que extrae fechas de reportes trimestrales históricos de Tiingo Statements, calcula intervalos promedio y proyecta la próxima fecha estimada. Clasifica reportes como BMO/AMC/TBD.
2. **API Layer (backend):** Dos endpoints FastAPI — uno para el calendario semanal con filtros/búsqueda y otro para detalle por símbolo — con caché de 15 minutos.
3. **UI Layer (frontend):** Componente React con vista semanal de 5 días (Lun-Vie), secciones BMO/AMC coloreadas, barra de estadísticas, navegación por fechas, 4 modos de vista, búsqueda con debounce, filtros avanzados y exportación CSV. Todo en español via el sistema `useLanguage` existente.

### Decisiones de Diseño Clave

- **Estimación basada en intervalos históricos vs. scraping:** Se usa el promedio de intervalos entre reportes trimestrales consecutivos de Tiingo Statements. Es determinista, reproducible y no depende de fuentes externas frágiles.
- **Universo de tickers desde Tiingo Meta:** Se usa `/tiingo/fundamentals/meta` para obtener el universo completo de tickers con `statementLastUpdated`, filtrando solo los que tienen datos recientes. Esto reemplaza la dependencia de `INSTITUTIONAL_TICKERS` hardcodeados.
- **Caché de 15 minutos:** Balancea frescura de datos con límites de rate de Tiingo API.
- **Motor de estimación como módulo puro:** La lógica de estimación es una función pura (fechas de entrada → fecha estimada de salida) sin side effects, lo que facilita testing con property-based tests.

## Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (Next.js)"]
        CV[CalendarView.tsx]
        EU[EarningsUI.tsx]
        LC[LanguageContext]
        CV --> EU
        CV --> LC
    end

    subgraph Backend["Backend (FastAPI)"]
        CR[calendar.py Router]
        EE[earnings_estimator.py]
        TC[TiingoClient]
        Cache[(In-Memory Cache)]
        CR --> EE
        CR --> TC
        CR --> Cache
        EE --> TC
    end

    subgraph Tiingo["Tiingo API"]
        TS[/fundamentals/{ticker}/statements]
        TD[/fundamentals/{ticker}/daily]
        TM[/fundamentals/meta]
        TQ[/iex/ bulk quotes]
    end

    CV -->|HTTP GET| CR
    TC --> TS
    TC --> TD
    TC --> TM
    TC --> TQ
```

### Flujo de Datos

1. Frontend solicita `GET /api/v1/calendar/earnings?start=YYYY-MM-DD&end=YYYY-MM-DD`
2. Router verifica caché (15 min TTL). Si hay hit, retorna inmediatamente.
3. Si cache miss: obtiene universo de tickers desde Tiingo Meta (cacheado por separado, 24h TTL)
4. Para cada ticker en paralelo: extrae fechas históricas de statements → Motor de Estimación calcula fecha estimada → enriquece con daily metrics y quotes
5. Filtra por rango de fechas, aplica filtros de usuario, ordena por marketCap desc
6. Almacena en caché y retorna respuesta

## Components and Interfaces

### Backend Components

#### 1. `EarningsEstimator` — Módulo puro de estimación

**Ubicación:** `backend/api/services/earnings_estimator.py`

```python
@dataclass
class EarningsEstimate:
    symbol: str
    estimated_date: str          # YYYY-MM-DD
    hour: str                    # "BMO" | "AMC" | "TBD"
    confidence: str              # "high" (≥4 quarters) | "low" (<4 quarters)
    last_report_date: str        # fecha del último reporte conocido
    avg_interval_days: float     # intervalo promedio entre reportes

def estimate_next_earnings(
    report_dates: list[str],     # fechas ISO de reportes históricos, ordenadas cronológicamente
    reference_date: str | None = None  # fecha de referencia (default: hoy)
) -> EarningsEstimate | None:
    """Función pura: dadas fechas históricas, estima la próxima fecha de earnings."""

def classify_hour(report_dates: list[str]) -> str:
    """Clasifica BMO/AMC/TBD basándose en patrones históricos."""

def adjust_to_weekday(date: str) -> str:
    """Si la fecha cae en fin de semana, ajusta al viernes anterior."""
```

**Reglas:**
- Requiere mínimo 2 fechas históricas; retorna `None` si hay menos.
- Calcula intervalo promedio entre reportes consecutivos.
- Proyecta sumando el intervalo promedio a la fecha del último reporte.
- Si la fecha proyectada ya pasó, suma otro intervalo.
- Ajusta fines de semana al viernes anterior.
- Confianza "high" si hay ≥4 trimestres, "low" si hay 2-3.

#### 2. `calendar.py` Router — Endpoints refactorizados

**Ubicación:** `backend/api/routers/calendar.py`

```
GET /api/v1/calendar/earnings
  Query params:
    - start: str (YYYY-MM-DD, required)
    - end: str (YYYY-MM-DD, required)
    - filter: str (optional: "largecap")
    - sector: str (optional)
    - search: str (optional, case-insensitive partial match)
    - sort: str (default: "marketCap")
  Response: {
    status: "success",
    count: int,
    earnings: [EarningsEntry],
    timestamp: str
  }

GET /api/v1/calendar/earnings/{symbol}
  Response: {
    symbol, name, sector, industry,
    estimated_date, hour,
    quarterly_history: [{quarter, eps, revenue, date}],
    company_metrics: {marketCap, peRatio, roe, revenueGrowth}
  }
  Errors: 404 con mensaje en español si el símbolo no existe
```

**EarningsEntry schema:**
```python
{
    "symbol": str,
    "name": str,
    "estimated_date": str,       # YYYY-MM-DD
    "hour": str,                 # BMO | AMC | TBD
    "marketCap": float,
    "sector": str,
    "industry": str,
    "eps": float,
    "price": float,
    "change_pct": float
}
```

#### 3. Caché Strategy

- **Calendar cache:** key = `f"{start}_{end}_{filter}_{sector}_{search}"`, TTL = 15 minutos
- **Ticker universe cache:** key = `"meta_universe"`, TTL = 24 horas (el universo de tickers cambia raramente)
- **Statements cache:** ya existe en `TiingoClient._GLOBAL_STMT_CACHE` (in-memory, per-process lifetime)

### Frontend Components

#### 1. `CalendarView.tsx` — Componente principal refactorizado

**Estado principal:**
```typescript
interface CalendarState {
  earnings: EarningsEntry[];
  loading: boolean;
  viewMode: "Diario" | "Semanal" | "Mensual" | "Trimestral";
  baseDate: Date;
  searchQuery: string;
  filters: {
    marketCapRange: string | null;  // "mega" | "large" | "mid" | "small"
    sector: string | null;
    onlyLargeCap: boolean;
  };
  selectedEarning: EarningsEntry | null;
  statsBar: StatsBarData;
}

interface StatsBarData {
  totalEvents: number;
  bmoCount: number;
  amcCount: number;
  beatsCount: number;
  missesCount: number;
}
```

**Sub-componentes:**
- `WeekGrid` — Grilla de 5 columnas (Lun-Vie) con secciones BMO/AMC
- `DayView` — Lista expandida de un solo día
- `MonthView` — Calendario mensual con indicadores de cantidad
- `QuarterView` — Resumen de 3 meses agrupado por semana
- `StatsBar` — Barra de estadísticas superior
- `FilterPanel` — Modal/panel lateral de filtros avanzados
- `EarningCard` — Tarjeta individual de acción (logo, símbolo, nombre, métricas)
- `EarningDetailPanel` — Panel de detalle al hacer clic en una tarjeta
- `DateNavigator` — Flechas de navegación + rango de fechas

#### 2. Integración i18n

Se agregan claves al archivo `frontend/src/translations/index.ts`:

```typescript
// Claves nuevas para el calendario de earnings
cal_events: "EVENTOS" / "EVENTS",
cal_bmo: "BMO",
cal_amc: "AMC",
cal_beats: "BEATS",
cal_misses: "MISSES",
cal_no_reports: "SIN REPORTES" / "NO REPORTS",
cal_day: "DÍA" / "DAY",
cal_week: "SEMANA" / "WEEK",
cal_month: "MES" / "MONTH",
cal_quarter: "TRIMESTRE" / "QUARTER",
cal_search: "Buscar símbolo, empresa o sector..." / "Search symbol, company or sector...",
cal_filter_megacap: "Mega Cap (>200B)",
cal_filter_largecap: "Large Cap (>10B)",
cal_filter_midcap: "Mid Cap (>2B)",
cal_filter_smallcap: "Small Cap (<2B)",
cal_only_largecap: "Solo Large Cap" / "Large Cap Only",
cal_refresh: "Refrescar" / "Refresh",
cal_download: "Descargar CSV" / "Download CSV",
cal_filters: "Filtros" / "Filters",
// Días abreviados
cal_mon: "LUN" / "MON",
cal_tue: "MAR" / "TUE",
cal_wed: "MIÉ" / "WED",
cal_thu: "JUE" / "THU",
cal_fri: "VIE" / "FRI",
// Meses abreviados
cal_jan: "ENE" / "JAN", cal_feb: "FEB", cal_mar: "MAR",
cal_apr: "ABR" / "APR", cal_may: "MAY", cal_jun: "JUN",
cal_jul: "JUL", cal_aug: "AGO" / "AUG", cal_sep: "SEP",
cal_oct: "OCT", cal_nov: "NOV", cal_dec: "DIC" / "DEC"
```


## Data Models

### Backend Models

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class QuarterlyReport:
    """Reporte trimestral histórico extraído de Tiingo Statements."""
    year: int
    quarter: int
    date: str              # YYYY-MM-DD (fecha del reporte/filing)
    eps: float
    revenue: float

@dataclass
class EarningsEstimate:
    """Resultado de la estimación del motor."""
    symbol: str
    estimated_date: str    # YYYY-MM-DD
    hour: str              # "BMO" | "AMC" | "TBD"
    confidence: str        # "high" | "low"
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
    quarterly_history: list[QuarterlyReport]
    company_metrics: dict  # marketCap, peRatio, roe, revenueGrowth
```

### Frontend Types

```typescript
interface EarningsEntry {
  symbol: string;
  name: string;
  estimated_date: string;
  hour: "BMO" | "AMC" | "TBD";
  marketCap: number;
  sector: string;
  industry: string;
  eps: number;
  price: number;
  change_pct: number;
}

interface EarningsDetail {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  estimated_date: string;
  hour: string;
  quarterly_history: {
    year: number;
    quarter: number;
    date: string;
    eps: number;
    revenue: number;
  }[];
  company_metrics: {
    marketCap: number;
    peRatio: number;
    roe: number;
    revenueGrowth: number;
  };
}

interface WeekDay {
  date: Date;
  label: string;        // "LUN 21 ABR"
  bmoEarnings: EarningsEntry[];
  amcEarnings: EarningsEntry[];
  tbdEarnings: EarningsEntry[];
}
```

### Mapeo Tiingo Statements → QuarterlyReport

Los datos crudos de `_fetch_all_statements` retornan objetos con:
```json
{
  "year": 2024,
  "quarter": 3,
  "statementData": {
    "incomeStatement": [
      {"dataCode": "eps", "value": 1.46},
      {"dataCode": "revenue", "value": 94930000000}
    ]
  }
}
```

El campo `date` del reporte se extrae del array crudo como la fecha del filing. Dado que Tiingo Statements no incluye una fecha explícita de publicación del earnings, se usa la combinación `year-quarter` para reconstruir la fecha aproximada del final del trimestre fiscal, y se compara con `statementLastUpdated` del endpoint Meta para refinar.

**Estrategia de extracción de fechas:**
1. Obtener los raw statements del ticker via `_fetch_all_statements`
2. Para cada entry, usar el campo `date` si existe, o reconstruir desde `year`/`quarter` (Q1→Mar 31, Q2→Jun 30, Q3→Sep 30, Q4→Dec 31)
3. Ordenar cronológicamente
4. Tomar los últimos 8 trimestres

