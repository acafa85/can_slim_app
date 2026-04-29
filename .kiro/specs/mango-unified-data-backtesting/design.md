# Documento de Diseño — Mango+ Unified Data & Backtesting

## Visión General

Este diseño describe la arquitectura para implementar un sistema unificado de datos de mercado y un motor de backtesting integrado en Mango+. El sistema se compone de cuatro pilares:

1. **DataCore**: Módulo central en `backend/api/services/data_core.py` que gestiona dos canales de datos de Tiingo — REST (históricos) y WebSocket IEX (tiempo real) — exponiendo DataFrames normalizados al resto del sistema.
2. **Adaptador Macro**: Módulo secundario en `backend/api/services/macro_adapter.py` que usa `pandas-datareader` como fallback para datos FRED y activos sin cobertura en Tiingo.
3. **Motor de Backtesting**: Integración con LEAN de QuantConnect ejecutado en subprocess separado, con puente de datos (`LeanDataBridge`) y cálculo de métricas cuantitativas.
4. **Interfaz de Backtesting**: Nueva sección en el frontend con dashboard de simulación, gráfico de equity curve vs benchmark (recharts), y panel de métricas.

### Decisiones de Diseño Clave

- **Sesión HTTP persistente**: El `TiingoClient` reutiliza una sesión Keep-Alive para minimizar overhead de conexión TCP.
- **Fan-out WebSocket**: Una única suscripción upstream por ticker, distribuida a N clientes frontend, para respetar los límites de Tiingo.
- **Worker subprocess**: Las simulaciones LEAN corren en procesos separados para no bloquear el event loop de FastAPI.
- **Pydantic estricto**: Todos los schemas de backtesting usan validación de tipos estricta para garantizar integridad de datos.

---

## Arquitectura

```mermaid
graph TB
    subgraph Frontend["Frontend (Next.js)"]
        Sidebar["Sidebar + ViewContext"]
        Dashboard["BacktestingDashboard"]
        EquityChart["EquityChart (recharts)"]
        MetricsPanel["MetricsPanel"]
        ApiClient["apiClient.ts"]
    end

    subgraph Backend["Backend (FastAPI)"]
        DataRouter["data router"]
        BTRouter["backtesting router"]
        WSEndpoint["WS /ws/live-prices"]
        
        subgraph DataCore["DataCore Service"]
            CanalREST["Canal REST (TiingoClient)"]
            CanalWS["Canal WebSocket (IEX)"]
            FanOut["Fan-Out Manager"]
        end
        
        MacroAdapter["Adaptador Macro (pandas-datareader)"]
        LeanBridge["LeanDataBridge"]
        Worker["Worker Backtesting (subprocess)"]
        Metrics["Metrics Calculator"]
    end

    subgraph External["Servicios Externos"]
        TiingoREST["Tiingo REST API"]
        TiingoIEX["Tiingo IEX WebSocket"]
        FRED["FRED (pandas-datareader)"]
        LEAN["Motor LEAN"]
    end

    Sidebar --> Dashboard
    Dashboard --> EquityChart
    Dashboard --> MetricsPanel
    Dashboard --> ApiClient
    ApiClient -->|HTTP| DataRouter
    ApiClient -->|HTTP| BTRouter
    ApiClient -->|WebSocket| WSEndpoint

    DataRouter --> DataCore
    DataCore --> MacroAdapter
    CanalREST --> TiingoREST
    CanalWS --> TiingoIEX
    MacroAdapter --> FRED
    WSEndpoint --> FanOut

    BTRouter --> LeanBridge
    LeanBridge --> DataCore
    BTRouter --> Worker
    Worker --> LEAN
    Worker --> Metrics
```

### Flujo de Datos Principal

1. **Datos Históricos**: `GET /api/v1/data/historical` → DataRouter → DataCore (Canal REST → Tiingo, fallback → MacroAdapter → FRED) → DataFrame normalizado → JSON response.
2. **Datos en Vivo**: Frontend WS → `/api/v1/ws/live-prices` → DataCore (Canal WS → Tiingo IEX) → Fan-out → N clientes.
3. **Backtesting**: `POST /api/v1/backtesting/run` → BTRouter → LeanDataBridge (convierte datos) → Worker subprocess (ejecuta LEAN) → Métricas → Resultados almacenados → `GET /api/v1/backtesting/results/{job_id}`.

---

## Componentes e Interfaces

### Backend

#### 1. DataCore (`backend/api/services/data_core.py`)

```python
class TiingoAPIError(Exception):
    def __init__(self, status_code: int, message: str): ...

class DataCore:
    _client: TiingoClient          # Sesión HTTP persistente (Keep-Alive)
    _ws_subscriptions: dict[str, set[WebSocket]]  # ticker → clientes conectados
    _ws_client: TiingoWebsocketClient | None

    async def get_historical(
        self, tickers: list[str], start_date: str, end_date: str, frequency: str
    ) -> dict[str, tuple[pd.DataFrame, str]]:
        """Retorna {ticker: (DataFrame_Normalizado, source)} usando Canal REST + fallback Macro."""

    async def subscribe_live(self, tickers: list[str], ws: WebSocket) -> None:
        """Suscribe un cliente WS a tickers. Fan-out si ya hay suscripción upstream."""

    async def unsubscribe(self, ws: WebSocket) -> None:
        """Desuscribe un cliente y limpia suscripciones upstream sin clientes."""

    def _batch_tickers(self, tickers: list[str]) -> list[list[str]]:
        """Agrupa tickers en batches de hasta TIINGO_BULK_MAX_TICKERS."""

    def _normalize_dataframe(self, raw_data: list[dict]) -> pd.DataFrame:
        """Convierte respuesta Tiingo a DataFrame con columnas estándar."""
```

#### 2. Adaptador Macro (`backend/api/services/macro_adapter.py`)

```python
class DataNotAvailableError(Exception):
    def __init__(self, ticker: str, provider: str): ...

class MacroAdapter:
    async def get_data(
        self, ticker: str, start_date: str, end_date: str
    ) -> pd.DataFrame:
        """Obtiene datos de FRED (prefijo FRED:) o pandas-datareader genérico.
        Retorna DataFrame_Normalizado."""
```

#### 3. LeanDataBridge (`backend/api/services/lean_bridge.py`)

```python
class InsufficientDataError(Exception):
    def __init__(self, ticker: str, rows: int): ...

class LeanDataBridge:
    def convert_to_lean_csv(
        self, df: pd.DataFrame, ticker: str, base_dir: Path
    ) -> Path:
        """Convierte DataFrame a CSV LEAN en <base_dir>/equity/usa/daily/<ticker>.csv.
        Valida mínimo 30 filas. Formato: Date,Open,High,Low,Close,Volume con fecha yyyyMMdd HH:mm."""

    def parse_lean_csv(self, csv_path: Path) -> pd.DataFrame:
        """Parsea CSV LEAN de vuelta a DataFrame para validación round-trip."""
```

#### 4. Worker Backtesting y Métricas

```python
# Schemas Pydantic (backend/api/schemas.py)
class BacktestRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=1, max_length=10)
    start_date: str  # ISO 8601
    end_date: str    # ISO 8601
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
```

```python
# Metrics Calculator (backend/api/services/metrics.py)
class MetricsCalculator:
    def __init__(self, risk_free_rate: float = 0.04): ...

    def sharpe_ratio(self, returns: pd.Series) -> float:
        """(retorno_anualizado - risk_free_rate) / volatilidad_anualizada"""

    def sortino_ratio(self, returns: pd.Series) -> float:
        """Usa solo downside deviation en denominador."""

    def max_drawdown(self, equity_curve: pd.Series) -> float:
        """Porcentaje de caída máxima pico-a-valle."""

    def win_rate(self, trades: list[float]) -> float:
        """Porcentaje de operaciones con retorno positivo."""
```

#### 5. Routers

```python
# backend/api/routers/data.py
router = APIRouter()

@router.get("/historical")
async def get_historical(
    tickers: str,        # separados por coma
    start_date: str,     # ISO 8601
    end_date: str,       # ISO 8601
    frequency: str = "daily"
) -> dict: ...

# backend/api/routers/backtesting.py
router = APIRouter()

@router.post("/run", status_code=202)
async def run_backtest(request: BacktestRequest) -> dict: ...

@router.get("/status/{job_id}")
async def get_status(job_id: str) -> BacktestStatus: ...

@router.get("/results/{job_id}")
async def get_results(job_id: str) -> BacktestResult: ...
```

### Frontend

#### 1. Tipos TypeScript (`frontend/src/types/backtest.ts`)

```typescript
interface EquityCurvePoint {
  date: string;
  value: number;
}

interface BacktestMetrics {
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown: number;
  win_rate: number;
}

interface BacktestSummary {
  initial_capital: number;
  final_value: number;
  total_return: number;
  total_trades: number;
}

interface BacktestResult {
  job_id: string;
  status: string;
  equity_curve: EquityCurvePoint[];
  benchmark_curve: EquityCurvePoint[];
  metrics: BacktestMetrics;
  summary: BacktestSummary;
}

interface BacktestRequest {
  tickers: string[];
  start_date: string;
  end_date: string;
  initial_capital: number;
  benchmark: string;
}
```

#### 2. BacktestingDashboard (`frontend/src/components/BacktestingDashboard.tsx`)

Componente principal que contiene:
- **Formulario de simulación**: tickers, fechas, capital, benchmark.
- **EquityChart**: Gráfico recharts con dos `<Line>` (equity verde, benchmark gris), `<Tooltip>` interactivo, ejes formateados.
- **MetricsPanel**: 4 tarjetas con formato condicional (verde/amarillo/rojo según umbrales de Sharpe y Drawdown).
- **Resumen**: Capital inicial, valor final, retorno total, total operaciones.

#### 3. Cambios en ViewContext y Sidebar

- Agregar `"backtesting"` al tipo `View`.
- Agregar item en `SIDEBAR_GROUPS` bajo `nav_analysis` con ícono `FlaskConical`.

#### 4. WebSocket Resilience en apiClient

```typescript
class LivePriceSocket {
  private ws: WebSocket | null;
  private activeTickers: Set<string>;
  private attempt: number;
  private maxAttempts: number = 10;

  private backoff(attempt: number): number {
    return Math.min(Math.pow(2, attempt) * 1000, 60000);
  }

  connect(tickers: string[]): void { ... }
  private reconnect(): void { ... }
  disconnect(): void { ... }
}
```

---

## Modelos de Datos

### DataFrame Normalizado

| Columna   | Tipo     | Descripción                    |
|-----------|----------|--------------------------------|
| date      | datetime | Fecha del registro             |
| open      | float64  | Precio de apertura             |
| high      | float64  | Precio máximo                  |
| low       | float64  | Precio mínimo                  |
| close     | float64  | Precio de cierre               |
| volume    | int64    | Volumen de operaciones         |
| adjClose  | float64  | Precio de cierre ajustado      |

### Formato CSV LEAN

| Columna | Tipo   | Formato              |
|---------|--------|----------------------|
| Date    | string | yyyyMMdd HH:mm       |
| Open    | float  | Precio de apertura   |
| High    | float  | Precio máximo        |
| Low     | float  | Precio mínimo        |
| Close   | float  | Precio de cierre     |
| Volume  | int    | Volumen              |

### Tick WebSocket IEX

```json
{
  "ticker": "AAPL",
  "price": 178.52,
  "timestamp": "2024-01-15T14:30:00Z",
  "volume": 1234567
}
```

### Job Store (in-memory dict)

```python
_jobs: dict[str, dict] = {}
# Estructura: {job_id: {"status": "queued"|"running"|"completed"|"failed", "result": BacktestResult|None, "error": str|None}}
```

---

## Propiedades de Correctitud

*Una propiedad es una característica o comportamiento que debe mantenerse verdadero en todas las ejecuciones válidas de un sistema — esencialmente, una declaración formal sobre lo que el sistema debe hacer. Las propiedades sirven como puente entre especificaciones legibles por humanos y garantías de correctitud verificables por máquinas.*

### Propiedad 1: Agrupación batch de tickers

*Para cualquier* lista de tickers de longitud N, la función `_batch_tickers` del DataCore SHALL producir `ceil(N / TIINGO_BULK_MAX_TICKERS)` batches donde cada batch tiene como máximo `TIINGO_BULK_MAX_TICKERS` elementos, y la unión de todos los batches contiene exactamente los mismos tickers que la lista original.

**Validates: Requirements 1.2**

### Propiedad 2: Normalización de DataFrame produce columnas estándar

*Para cualquier* respuesta de datos válida (ya sea de Tiingo REST o de pandas-datareader), la normalización SHALL producir un DataFrame con exactamente las columnas `date`, `open`, `high`, `low`, `close`, `volume`, `adjClose`, sin columnas adicionales ni faltantes.

**Validates: Requirements 1.4, 3.3**

### Propiedad 3: Payload de tick WebSocket contiene campos requeridos

*Para cualquier* tick recibido de Tiingo IEX, el payload reenviado al frontend SHALL contener exactamente los campos `ticker` (string), `price` (número), `timestamp` (string ISO 8601), y `volume` (número).

**Validates: Requirements 2.2**

### Propiedad 4: Backoff exponencial de reconexión WebSocket (Backend)

*Para cualquier* número de intento `n` (0 ≤ n ≤ 20), el delay de reconexión del Canal_WebSocket SHALL ser igual a `min(2^n, 60)` segundos, siempre ≥ 1 segundo y nunca excediendo 60 segundos.

**Validates: Requirements 2.4**

### Propiedad 5: Fan-out mantiene suscripción única por ticker

*Para cualquier* combinación de N clientes WebSocket suscritos a un conjunto de tickers, el DataCore SHALL mantener exactamente una suscripción upstream a Tiingo IEX por cada ticker único, independientemente del número de clientes.

**Validates: Requirements 2.6**

### Propiedad 6: Round-trip de DataFrame a JSON

*Para cualquier* DataFrame_Normalizado válido, serializar a JSON y luego deserializar de vuelta a DataFrame SHALL producir un DataFrame con valores numéricos equivalentes al original (tolerancia de 0.0001 para floats).

**Validates: Requirements 3.5**

### Propiedad 7: Validación de formato de fecha

*Para cualquier* string que no sea un formato ISO 8601 válido (YYYY-MM-DD), el endpoint `/api/v1/data/historical` SHALL retornar HTTP 422 con mensaje de error descriptivo.

**Validates: Requirements 4.5**

### Propiedad 8: Convención de rutas LEAN

*Para cualquier* ticker válido, el LeanDataBridge SHALL escribir el archivo CSV en la ruta `<base_dir>/equity/usa/daily/<ticker_lowercase>.csv`, siguiendo exactamente la convención de directorios de LEAN.

**Validates: Requirements 5.2**

### Propiedad 9: Validación de mínimo de filas para LEAN

*Para cualquier* DataFrame con menos de 30 filas, el LeanDataBridge SHALL lanzar `InsufficientDataError`. *Para cualquier* DataFrame con 30 o más filas, el LeanDataBridge SHALL generar el archivo CSV exitosamente.

**Validates: Requirements 5.3**

### Propiedad 10: Round-trip de conversión LEAN

*Para cualquier* DataFrame_Normalizado válido con ≥30 filas, convertir a formato CSV LEAN y luego parsear el CSV de vuelta a DataFrame SHALL producir valores numéricos equivalentes al original con tolerancia de 0.0001.

**Validates: Requirements 5.4**

### Propiedad 11: Validación de parámetros de backtesting

*Para cualquier* valor de `initial_capital` ≤ 0, el endpoint SHALL retornar HTTP 422. *Para cualquier* lista de tickers con más de 10 elementos, el endpoint SHALL retornar HTTP 400.

**Validates: Requirements 6.6, 6.7**

### Propiedad 12: Cálculo correcto de métricas de backtesting

*Para cualquier* serie de retornos diarios y lista de operaciones válidas:
- El Sharpe Ratio SHALL ser igual a `(retorno_anualizado - risk_free_rate) / volatilidad_anualizada`.
- El Sortino Ratio SHALL usar solo la desviación de retornos negativos en el denominador.
- El Max Drawdown SHALL ser igual al porcentaje de caída máxima pico-a-valle en la equity curve.
- El Win Rate SHALL ser igual al número de operaciones con retorno positivo dividido por el total de operaciones.

**Validates: Requirements 7.3, 7.4, 7.5, 7.6**

### Propiedad 13: Round-trip de BacktestResult (serialización/deserialización)

*Para cualquier* objeto `BacktestResult` válido (incluyendo fechas en equity_curve), serializar a JSON con Pydantic y luego deserializar de vuelta SHALL producir un objeto con valores numéricos equivalentes y fechas que correspondan al mismo día calendario.

**Validates: Requirements 12.3, 12.4**

### Propiedad 14: Formato condicional de métricas

*Para cualquier* valor de Sharpe Ratio, el color aplicado SHALL ser verde si Sharpe > 1.0, amarillo si 0.5 ≤ Sharpe ≤ 1.0, y rojo si Sharpe < 0.5. *Para cualquier* valor de Max Drawdown, el color SHALL ser rojo si Drawdown > 20%.

**Validates: Requirements 11.2**

### Propiedad 15: Backoff exponencial de reconexión WebSocket (Frontend)

*Para cualquier* número de intento `n` (0 ≤ n ≤ 9), el delay de reconexión del API_Client SHALL ser igual a `min(2^n * 1000, 60000)` milisegundos, siguiendo la secuencia 1s, 2s, 4s, 8s, 16s, 32s, hasta un máximo de 60s.

**Validates: Requirements 13.1**

---

## Manejo de Errores

### Excepciones Tipadas del Backend

| Excepción               | Módulo         | HTTP Code | Cuándo                                      |
|--------------------------|----------------|-----------|----------------------------------------------|
| `TiingoAPIError`        | DataCore       | 502/504   | Error HTTP o timeout de Tiingo REST          |
| `DataNotAvailableError` | MacroAdapter   | 404       | Ni Tiingo ni pandas-datareader tienen datos  |
| `InsufficientDataError` | LeanDataBridge | 422       | DataFrame con <30 filas para LEAN            |
| `HTTPException(422)`    | Routers        | 422       | Parámetros inválidos (fechas, capital, etc.) |
| `HTTPException(400)`    | Routers        | 400       | >10 tickers en backtesting                   |
| `HTTPException(404)`    | Routers        | 404       | job_id no encontrado                         |
| `HTTPException(504)`    | Routers        | 504       | Timeout de upstream (15s datos, 300s backtest)|

### Estrategia de Fallback

1. **Canal REST falla** → Delegar a Adaptador Macro automáticamente.
2. **Adaptador Macro falla** → Retornar `DataNotAvailableError` al cliente.
3. **WebSocket se desconecta** → Backoff exponencial (backend y frontend).
4. **Worker timeout (300s)** → Terminar subprocess, marcar job como `failed`.

### Errores del Frontend

- Errores HTTP del backend → Toast con mensaje descriptivo.
- Validación client-side → Mensajes inline sin llamar al backend.
- WebSocket perdido → Indicador "Reconectando..." + backoff + Toast tras 10 intentos fallidos.

---

## Estrategia de Testing

### Testing Dual: Unit Tests + Property Tests

Este feature es adecuado para property-based testing porque contiene lógica pura de transformación de datos, cálculos matemáticos, y propiedades de round-trip que se benefician de la generación aleatoria de inputs.

### Property-Based Testing

- **Backend**: `hypothesis` (ya instalado en el proyecto, ver `.hypothesis/`)
- **Frontend**: `fast-check` (ya en `devDependencies` del `package.json`)
- **Mínimo 100 iteraciones** por propiedad
- **Tag format**: `Feature: mango-unified-data-backtesting, Property {N}: {título}`

#### Propiedades Backend (hypothesis)

| Propiedad | Descripción | Módulo bajo test |
|-----------|-------------|------------------|
| 1 | Agrupación batch de tickers | `DataCore._batch_tickers` |
| 2 | Normalización produce columnas estándar | `DataCore._normalize_dataframe`, `MacroAdapter` |
| 3 | Payload de tick WS contiene campos requeridos | `DataCore` tick forwarding |
| 4 | Backoff exponencial backend | `DataCore` reconnection logic |
| 5 | Fan-out suscripción única | `DataCore._ws_subscriptions` |
| 6 | Round-trip DataFrame ↔ JSON | `DataCore` serialization |
| 7 | Validación formato de fecha | `data` router |
| 8 | Convención rutas LEAN | `LeanDataBridge` |
| 9 | Validación mínimo filas LEAN | `LeanDataBridge` |
| 10 | Round-trip LEAN CSV | `LeanDataBridge` |
| 11 | Validación parámetros backtesting | `backtesting` router |
| 12 | Cálculo métricas | `MetricsCalculator` |
| 13 | Round-trip BacktestResult | Pydantic schemas |

#### Propiedades Frontend (fast-check)

| Propiedad | Descripción | Módulo bajo test |
|-----------|-------------|------------------|
| 14 | Formato condicional métricas | `MetricsPanel` color logic |
| 15 | Backoff exponencial frontend | `LivePriceSocket.backoff` |

### Unit Tests (example-based)

#### Backend (pytest)
- Endpoint smoke tests: verificar que los endpoints existen y aceptan parámetros.
- Fallback Tiingo → Macro: mock 404 de Tiingo, verificar delegación.
- Error handling: TiingoAPIError, DataNotAvailableError, InsufficientDataError.
- Job lifecycle: queued → running → completed/failed.
- Job not found: 404 para job_id inexistente.

#### Frontend (vitest + testing-library)
- Sidebar: item "Backtesting" presente con ícono correcto.
- Dashboard: formulario renderiza todos los campos.
- Validación client-side: tickers vacíos, capital ≤ 0.
- Chart: renderiza con datos, muestra mensaje vacío sin datos.
- Métricas: 4 tarjetas presentes, resumen visible.
- Toast: se muestra ante error del backend.
- Polling: se activa durante queued/running.
- WebSocket: indicador "Reconectando..." durante reconexión.

### Integración
- `docker-compose up --build`: backend y frontend arrancan sin errores.
- Endpoint `/api/v1/data/historical` retorna datos válidos.
- Endpoint `/api/v1/backtesting/run` retorna 202.
- WebSocket `/api/v1/ws/live-prices` se establece correctamente.
