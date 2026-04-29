# Design Document — Mango+ Enterprise Upgrade (Fase 1)

## Overview

Este documento describe el diseño técnico para la **Fase 1: Auditoría de Conexiones y Wiring**
del upgrade enterprise de Mango+. El objetivo es eliminar todos los datos mock del frontend,
conectar los componentes `Screener.tsx` y `Watchlist.tsx` al backend FastAPI real, implementar
manejo de errores profesional en ambas capas, y asegurar la configuración de CORS y variables
de entorno para producción.

El sistema actual tiene una brecha crítica: los componentes de UI operan con datos hardcodeados
(`MOCK_RESULTS`, `MOCK_PRICES`) sin ninguna integración real con el backend. Esta fase cierra
esa brecha de forma sistemática.

### Decisiones de diseño clave

- **API_Client centralizado**: En lugar de que cada componente use `axios` directamente, se
  introduce un módulo `apiClient.ts` con interceptores que normalizan errores antes de que
  lleguen a los componentes. Esto evita duplicar lógica de error handling en cada componente.
- **Toast system global**: Se implementa un `ToastContext` global en lugar de toasts por
  componente, para que cualquier parte de la app pueda disparar notificaciones sin prop drilling.
- **Degraded mode en backend**: El `Env_Validator` no detiene el servidor si faltan claves;
  registra warnings y permite que el sistema opere parcialmente. Esto es preferible a un
  crash en arranque que bloquee funcionalidades no relacionadas.
- **Finnhub como fuente primaria de quotes**: Finnhub tiene un free tier de 60 calls/min y
  provee quotes real-time. Alpha Vantage se usa como fallback para datos fundamentales
  (P/E, EPS) dado su límite de 25 requests/día.
- **asyncio.gather para concurrencia**: El endpoint `/quotes` usa `asyncio.gather` con
  `httpx.AsyncClient` para paralelizar las llamadas a la External_API, reduciendo la latencia
  de N tickers de O(N) a O(1) en tiempo de red.

---

## Architecture

```mermaid
graph TD
    subgraph Frontend ["Frontend (Next.js)"]
        SC[Screener.tsx]
        WL[Watchlist.tsx]
        DB[Dashboard.tsx]
        AC[apiClient.ts]
        TC[ToastContext.tsx]
        SC --> AC
        WL --> AC
        DB --> AC
        AC -->|error tipado| TC
    end

    subgraph Backend ["Backend (FastAPI)"]
        MR[market.py router]
        EH[error_handler.py]
        EV[env_validator.py]
        MR --> EH
        EV -->|startup event| MR
    end

    subgraph External ["External APIs"]
        FH[Finnhub API]
        AV[Alpha Vantage API]
    end

    AC -->|GET /api/v1/market/screener| MR
    AC -->|GET /api/v1/market/quotes| MR
    MR -->|asyncio.gather| FH
    MR -->|fundamentals fallback| AV

    subgraph Config ["Configuración"]
        ENV[.env file]
        ENV --> EV
        ENV -->|ALLOWED_ORIGINS| CORS[CORS Middleware]
    end
```

### Flujo de datos — Screener

```mermaid
sequenceDiagram
    participant U as Usuario
    participant S as Screener.tsx
    participant AC as apiClient.ts
    participant B as FastAPI /market/screener
    participant F as Finnhub

    U->>S: Abre vista Screener
    S->>S: setLoading(true) → muestra skeleton
    S->>AC: GET /api/v1/market/screener
    AC->>B: HTTP GET (timeout 15s)
    B->>F: asyncio.gather(quotes para tickers default)
    F-->>B: quotes + fundamentals
    B-->>AC: 200 OK [{ticker, name, sector, ...}]
    AC-->>S: datos tipados
    S->>S: setData(results), setLoading(false)
    S-->>U: Tabla con datos reales

    alt Error de red o 4xx/5xx
        B-->>AC: HTTP 502/503/504/500
        AC->>AC: lanza ApiError tipado
        AC->>TC: toast.error(message)
        S->>S: mantiene lastSuccessfulData
    end
```

### Flujo de datos — Watchlist (agregar ticker)

```mermaid
sequenceDiagram
    participant U as Usuario
    participant W as Watchlist.tsx
    participant AC as apiClient.ts
    participant B as FastAPI /market/quotes

    U->>W: Ingresa ticker "AAPL" y presiona Agregar
    W->>AC: GET /api/v1/market/quotes?tickers=AAPL
    AC->>B: HTTP GET
    B->>B: Valida ticker (no vacío, ≤50)
    B-->>AC: 200 OK {"AAPL": {price, change, ...}}
    AC-->>W: datos del ticker
    W->>W: Persiste en localStorage
    W-->>U: Fila nueva en tabla con precio real

    alt Ticker no encontrado
        B-->>AC: 200 OK {"AAPL": {"error": "not_found"}}
        W->>TC: toast.error("Ticker no encontrado: AAPL")
        W->>W: NO persiste en localStorage
    end
```

---

## Components and Interfaces

### Backend

#### `backend/api/routers/market.py` (modificado)

Agrega dos nuevos endpoints al router existente:

```python
GET /api/v1/market/screener
  → Response: List[ScreenerItem]
  → Errors: 502 (External API), 503 (missing key), 504 (timeout), 500 (unexpected)

GET /api/v1/market/quotes?tickers=AAPL,MSFT,GGAL
  → Response: Dict[str, QuoteData | ErrorEntry]
  → Errors: 400 (>50 tickers), 422 (tickers vacío), 502, 503, 504, 500
```

#### `backend/api/error_handler.py` (nuevo)

Módulo con funciones helper para normalizar excepciones `httpx` en respuestas HTTP estándar:

```python
def handle_httpx_error(exc: Exception, api_name: str) -> HTTPException
  # httpx.TimeoutException → 504
  # httpx.HTTPStatusError (status >= 400) → 502
  # Exception genérica → 500 (loguea stack trace)
```

#### `backend/api/env_validator.py` (nuevo)

Módulo que se ejecuta en el evento `startup` de FastAPI:

```python
REQUIRED_VARS = ["ALPHA_VANTAGE_API_KEY", "FINNHUB_API_KEY", "SEC_API_KEY"]

def validate_env() -> dict[str, bool]
  # Retorna {VAR_NAME: True/False} para cada variable requerida
  # Loguea WARNING por cada variable ausente o vacía
```

#### `backend/main.py` (modificado)

- Reemplaza `allow_origins=["*"]` por lectura de `ALLOWED_ORIGINS` desde `.env`
- Registra `validate_env()` en el evento `startup`
- Actualiza el endpoint `/health` para incluir `env_status`

### Frontend

#### `frontend/src/lib/apiClient.ts` (nuevo)

Módulo centralizado para todas las llamadas HTTP:

```typescript
interface ApiError {
  status: number;
  message: string;
  endpoint: string;
}

class ApiClient {
  private baseUrl: string;
  
  async get<T>(endpoint: string, options?: RequestInit): Promise<T>
  // - Aplica timeout de 10s via AbortController
  // - Si response.ok === false → lanza ApiError tipado
  // - Si fetch lanza (red caída) → lanza ApiError con status 0
}

export const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL);
```

#### `frontend/src/context/ToastContext.tsx` (nuevo)

Context global para el sistema de notificaciones:

```typescript
interface Toast {
  id: string;
  type: "error" | "warning" | "info" | "success";
  message: string;
}

interface ToastContextType {
  toasts: Toast[];
  showToast: (type: Toast["type"], message: string) => void;
  dismissToast: (id: string) => void;
}
```

Los toasts se auto-descartan a los 5 segundos. El componente `ToastContainer` se renderiza
en el layout raíz para estar disponible en toda la app.

#### `frontend/src/components/Screener.tsx` (modificado)

- Elimina `MOCK_RESULTS`
- Agrega estado `loading: boolean` y `error: string | null`
- En `useEffect`, llama a `apiClient.get<ScreenerItem[]>("/market/screener")`
- Muestra skeleton de tabla mientras `loading === true`
- Filtra en memoria sobre `data` (no re-fetches)

#### `frontend/src/components/Watchlist.tsx` (modificado)

- Elimina `MOCK_PRICES`
- `addTicker`: llama a `apiClient.get<QuotesResponse>("/market/quotes?tickers=<t>")`
  antes de persistir en localStorage
- Muestra loading state por fila mientras se carga el precio
- Maneja `error: "not_found"` en la respuesta → toast + no persiste

#### `frontend/src/components/Dashboard.tsx` (modificado)

- Reemplaza los dos `console.error` por llamadas a `showToast("warning", ...)`
- Si `/argentina/metrics` falla → muestra "—" en todos los campos del card
- Si `/market-data/overview` falla → muestra "—" en los índices

---

## Data Models

### Backend — Pydantic Schemas (en `backend/api/schemas.py`)

```python
class ScreenerItem(BaseModel):
    ticker: str
    name: str
    sector: str
    market_cap: Optional[float] = None   # en USD
    price: float
    change_percent: float
    pe_ratio: Optional[float] = None
    eps: Optional[float] = None
    dividend_yield: Optional[float] = None
    beta: Optional[float] = None

class QuoteData(BaseModel):
    price: float
    change_percent: float
    pe_ratio: Optional[float] = None
    market_cap: Optional[float] = None

class QuoteErrorEntry(BaseModel):
    error: str  # "not_found" | "api_error"

class QuotesResponse(BaseModel):
    # Dict[ticker, QuoteData | QuoteErrorEntry]
    # Se serializa como objeto JSON plano
    pass

class HealthResponse(BaseModel):
    status: str
    engine: str
    env_status: Dict[str, bool]  # {"ALPHA_VANTAGE_API_KEY": True, "FINNHUB_API_KEY": False, ...}
```

### Frontend — TypeScript Interfaces

```typescript
// En frontend/src/types/market.ts (nuevo)

interface ScreenerItem {
  ticker: string;
  name: string;
  sector: string;
  market_cap: number | null;
  price: number;
  change_percent: number;
  pe_ratio: number | null;
  eps: number | null;
  dividend_yield: number | null;
  beta: number | null;
}

interface QuoteData {
  price: number;
  change_percent: number;
  pe_ratio: number | null;
  market_cap: number | null;
}

interface QuoteErrorEntry {
  error: "not_found" | "api_error";
}

type QuotesResponse = Record<string, QuoteData | QuoteErrorEntry>;

interface ApiError {
  status: number;
  message: string;
  endpoint: string;
}
```

### Variables de entorno requeridas

| Variable | Uso | Comportamiento si ausente |
|---|---|---|
| `ALPHA_VANTAGE_API_KEY` | Datos fundamentales (P/E, EPS) | WARNING en startup; endpoint retorna 503 |
| `FINNHUB_API_KEY` | Quotes real-time | WARNING en startup; endpoint retorna 503 |
| `SEC_API_KEY` | Filings (no usado en Fase 1) | WARNING en startup; funcionalidad degradada |
| `ALLOWED_ORIGINS` | CORS whitelist | Default: `["http://localhost:3000"]` |

---


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Screener dispara fetch al montar

*Para cualquier* instancia del componente `Screener`, al montarse en el DOM debe realizarse exactamente una llamada HTTP GET al endpoint `/api/v1/market/screener`, independientemente del estado previo de la aplicación.

**Validates: Requirements 1.1**

---

### Property 2: Loading state durante fetch pendiente

*Para cualquier* componente (`Screener` o `Watchlist`) mientras su petición HTTP al backend está pendiente, el componente debe renderizar su estado de carga (skeleton o indicador por fila) y no mostrar datos de una carga anterior ni datos vacíos sin indicación visual.

**Validates: Requirements 1.2, 3.2**

---

### Property 3: Screener mantiene datos previos en error

*Para cualquier* código de respuesta HTTP >= 400 recibido por el Screener, el componente debe mostrar un Toast con el mensaje de error Y mantener visible la última lista cargada exitosamente (o estado vacío si es la primera carga). El estado de la tabla no debe quedar en blanco por un error.

**Validates: Requirements 1.3**

---

### Property 4: Filtrado en memoria sin re-fetch

*Para cualquier* combinación de filtros (sector, búsqueda por ticker) aplicados sobre datos ya cargados en el Screener, el número de llamadas HTTP al backend no debe incrementar respecto al momento en que los datos fueron cargados inicialmente.

**Validates: Requirements 1.5**

---

### Property 5: Estructura de respuesta del endpoint Screener

*Para cualquier* respuesta exitosa del endpoint `GET /api/v1/market/screener`, cada elemento de la lista debe contener los campos `ticker` (string), `name` (string), `sector` (string), `price` (number), y `change_percent` (number). Los campos opcionales (`market_cap`, `pe_ratio`, `eps`, `dividend_yield`, `beta`) pueden ser `null` pero deben estar presentes en el schema.

**Validates: Requirements 2.1**

---

### Property 6: Mapeo de excepciones httpx a códigos HTTP

*Para cualquier* excepción capturada en los routers de FastAPI, el `Error_Handler` debe mapearla al código HTTP correcto: `httpx.TimeoutException` → 504, `httpx.HTTPStatusError` con status >= 400 → 502, excepción genérica no clasificada → 500. El body de respuesta debe seguir el formato `{"detail": "<mensaje>"}` en todos los casos.

**Validates: Requirements 5.1, 5.2, 5.3**

---

### Property 7: Errores internos no exponen detalles de implementación

*Para cualquier* excepción no clasificada capturada por el `Error_Handler`, la respuesta HTTP 500 enviada al cliente debe contener exactamente `{"detail": "Internal server error"}` y no debe incluir el stack trace, nombre de módulo, ni ningún detalle interno del sistema.

**Validates: Requirements 5.4**

---

### Property 8: Watchlist dispara fetch al montar

*Para cualquier* estado de la Watchlist con N tickers almacenados en `localStorage` (N >= 1), al montar el componente debe realizarse exactamente una llamada HTTP GET al endpoint `/api/v1/market/quotes?tickers=<lista_de_N_tickers>`.

**Validates: Requirements 3.1**

---

### Property 9: Ticker inválido no se persiste en Watchlist

*Para cualquier* ticker cuya respuesta del endpoint `/api/v1/market/quotes` contenga `{"error": "not_found"}`, el componente Watchlist no debe agregar ese ticker a `localStorage` y debe mostrar un Toast de error con el nombre del ticker. El estado de la lista no debe cambiar.

**Validates: Requirements 3.3, 3.6**

---

### Property 10: API llamada antes de persistir en localStorage

*Para cualquier* ticker nuevo ingresado por el usuario en la Watchlist, el ticker no debe aparecer en `localStorage` hasta que la llamada al endpoint `/api/v1/market/quotes` haya retornado exitosamente con datos válidos.

**Validates: Requirements 3.5**

---

### Property 11: Estructura de respuesta del endpoint Quotes

*Para cualquier* lista de tickers válidos enviada al endpoint `GET /api/v1/market/quotes`, la respuesta debe ser un objeto JSON donde cada ticker de la lista de entrada es una clave, y su valor es un objeto con al menos los campos `price` (number) y `change_percent` (number).

**Validates: Requirements 4.1**

---

### Property 12: Fallo parcial de ticker no falla toda la petición

*Para cualquier* lista de tickers que contenga una mezcla de tickers válidos e inválidos, el endpoint `/api/v1/market/quotes` debe retornar HTTP 200 con los tickers válidos conteniendo sus datos y los tickers inválidos conteniendo `{"error": "not_found"}`. La petición completa no debe retornar 4xx ni 5xx por el fallo de un ticker individual.

**Validates: Requirements 4.3**

---

### Property 13: Validación de límite de tickers

*Para cualquier* lista de tickers con más de 50 elementos enviada al endpoint `/api/v1/market/quotes`, el backend debe retornar HTTP 400 con `{"detail": "Máximo 50 tickers por solicitud"}`.

**Validates: Requirements 4.5**

---

### Property 14: Env_Validator no bloquea el arranque del servidor

*Para cualquier* combinación de variables de entorno requeridas ausentes o vacías (`ALPHA_VANTAGE_API_KEY`, `FINNHUB_API_KEY`, `SEC_API_KEY`), el servidor FastAPI debe completar su arranque sin lanzar excepciones en el evento `startup`. El servidor debe quedar en estado `online` y responder a peticiones.

**Validates: Requirements 6.1, 6.3**

---

### Property 15: Health endpoint incluye env_status con booleanos

*Para cualquier* estado de configuración del servidor, la respuesta del endpoint `GET /health` debe incluir un campo `env_status` que sea un objeto con las claves `ALPHA_VANTAGE_API_KEY`, `FINNHUB_API_KEY`, `SEC_API_KEY`, cada una con valor booleano (`true` si está presente y no vacía, `false` si no). Los valores reales de las claves no deben aparecer en la respuesta.

**Validates: Requirements 6.4**

---

### Property 16: ApiClient lanza ApiError tipado para cualquier respuesta de error

*Para cualquier* respuesta HTTP con status >= 400 recibida por el `apiClient`, el módulo debe lanzar un objeto `ApiError` con los campos `status` (number), `message` (string), y `endpoint` (string). Ningún componente de React debe recibir la respuesta HTTP cruda de un error.

**Validates: Requirements 7.1, 7.2**

---

### Property 17: Toast se auto-descarta después de 5 segundos

*Para cualquier* Toast mostrado por el sistema de notificaciones, el Toast debe desaparecer automáticamente después de exactamente 5 segundos desde su aparición, sin requerir interacción del usuario.

**Validates: Requirements 7.3**

---

### Property 18: Dashboard muestra "—" en campos cuando el endpoint falla

*Para cualquier* fallo (error de red, 4xx, 5xx) en las llamadas a `/api/v1/argentina/metrics` o `/api/v1/market-data/overview`, todos los campos del card correspondiente en el Dashboard deben mostrar el valor "—" y debe dispararse un Toast de advertencia. Los campos no deben quedar en estado de carga indefinida.

**Validates: Requirements 7.5, 7.6**

---

### Property 19: CORS usa orígenes desde variable de entorno

*Para cualquier* valor de la variable `ALLOWED_ORIGINS` en el entorno, el middleware CORS del servidor FastAPI debe usar exactamente esa lista de orígenes (después de filtrar URLs inválidas). Si `ALLOWED_ORIGINS` no está definida, debe usarse `["http://localhost:3000"]`.

**Validates: Requirements 8.1, 8.2**

---

### Property 20: CORS filtra URLs con formato inválido

*Para cualquier* lista de orígenes en `ALLOWED_ORIGINS` que contenga una mezcla de URLs válidas e inválidas, solo las URLs con formato válido deben quedar en la configuración CORS activa del servidor. Las URLs inválidas deben ser omitidas y registradas como WARNING en el log.

**Validates: Requirements 8.3**

---

## Error Handling

### Backend — Jerarquía de errores

| Excepción capturada | Código HTTP | Body de respuesta |
|---|---|---|
| `httpx.TimeoutException` | 504 | `{"detail": "External API timeout"}` |
| `httpx.HTTPStatusError` (status >= 400) | 502 | `{"detail": "External API error: <status>"}` |
| `httpx.ConnectError` | 502 | `{"detail": "External API unavailable: <api_name>"}` |
| `KeyError` / `ValueError` (config) | 503 | `{"detail": "<VAR_NAME> not configured"}` |
| `fastapi.HTTPException` (re-raised) | el que tenga | el que tenga |
| Cualquier otra `Exception` | 500 | `{"detail": "Internal server error"}` |

El `Error_Handler` se implementa como funciones helper (no como middleware global) para mantener
el control explícito en cada router. Esto facilita el testing unitario de cada caso.

### Frontend — Flujo de error

```
fetch() → apiClient.get()
  ├── response.ok === false → throw ApiError(status, message, endpoint)
  ├── fetch throws (red caída) → throw ApiError(0, "Network error", endpoint)
  └── AbortController timeout → throw ApiError(408, "Tiempo de espera agotado...", endpoint)

Componente catch(err):
  ├── err instanceof ApiError → showToast("error", err.message)
  └── err desconocido → showToast("error", "Error inesperado")
```

### Casos de degradación aceptados

- Si `FINNHUB_API_KEY` está ausente: el endpoint `/screener` retorna 503. El Screener muestra
  Toast de error y tabla vacía.
- Si `ALPHA_VANTAGE_API_KEY` está ausente: los campos fundamentales (`pe_ratio`, `eps`) retornan
  `null` en lugar de fallar toda la petición.
- Si `SEC_API_KEY` está ausente: no afecta la Fase 1 (no se usa en screener ni quotes).

---

## Testing Strategy

### Enfoque dual: Unit tests + Property-based tests

Ambos tipos son complementarios y necesarios:
- **Unit tests**: verifican ejemplos concretos, casos de integración, y edge cases específicos.
- **Property tests**: verifican propiedades universales sobre rangos amplios de inputs generados.

### Librerías seleccionadas

| Capa | Testing | Property-Based Testing |
|---|---|---|
| Backend (Python) | `pytest` + `httpx` (TestClient) | `hypothesis` |
| Frontend (TypeScript) | `vitest` + `@testing-library/react` | `fast-check` |

### Configuración de property tests

- Mínimo **100 iteraciones** por property test (configurado en `hypothesis.settings` y `fc.assert`).
- Cada test debe incluir un comentario con el tag de referencia al diseño:
  `# Feature: mango-plus-enterprise-upgrade, Property N: <texto>`

### Tests unitarios — Backend

Ubicación: `backend/tests/`

- `test_market_router.py`: tests de integración para `/screener` y `/quotes` usando `TestClient`
  con mocks de `httpx` para simular respuestas de External_API.
- `test_error_handler.py`: ejemplos concretos de cada tipo de excepción → código HTTP esperado.
- `test_env_validator.py`: ejemplos con diferentes combinaciones de variables de entorno.
- `test_health.py`: verifica que `/health` retorna `env_status` con booleanos.

Edge cases a cubrir con unit tests:
- Lista de tickers vacía → 422
- Lista de tickers con exactamente 50 elementos → 200 OK
- Lista de tickers con 51 elementos → 400
- `ALPHA_VANTAGE_API_KEY` vacía (string vacío) → tratada como ausente
- `ALLOWED_ORIGINS` con URL sin esquema (ej: `localhost:3000`) → omitida con WARNING

### Tests unitarios — Frontend

Ubicación: `frontend/src/__tests__/`

- `apiClient.test.ts`: verifica que respuestas con status >= 400 lanzan `ApiError` tipado.
- `ToastContext.test.tsx`: verifica auto-dismiss a los 5 segundos.
- `Screener.test.tsx`: verifica loading state, datos renderizados, y comportamiento en error.
- `Watchlist.test.tsx`: verifica que ticker inválido no persiste en localStorage.
- `Dashboard.test.tsx`: verifica que campos muestran "—" cuando los endpoints fallan.

### Property tests — Backend

```python
# Feature: mango-plus-enterprise-upgrade, Property 12: Fallo parcial de ticker no falla toda la petición
@given(
    valid_tickers=st.lists(st.sampled_from(["AAPL", "MSFT", "GOOGL"]), min_size=1, max_size=10),
    invalid_tickers=st.lists(st.text(min_size=1, max_size=6, alphabet=st.characters(whitelist_categories=("Lu",))), min_size=1, max_size=5)
)
@settings(max_examples=100)
def test_quotes_partial_failure(valid_tickers, invalid_tickers):
    # Mockear External_API: válidos retornan datos, inválidos retornan error
    # Verificar: response.status_code == 200
    # Verificar: todos los valid_tickers tienen price y change_percent
    # Verificar: todos los invalid_tickers tienen {"error": "not_found"}
    ...

# Feature: mango-plus-enterprise-upgrade, Property 13: Validación de límite de tickers
@given(tickers=st.lists(st.text(min_size=1, max_size=6), min_size=51, max_size=200))
@settings(max_examples=100)
def test_quotes_max_tickers_exceeded(tickers):
    # Verificar: response.status_code == 400
    ...

# Feature: mango-plus-enterprise-upgrade, Property 6: Mapeo de excepciones httpx a códigos HTTP
@given(exc_type=st.sampled_from(["timeout", "http_error_4xx", "http_error_5xx", "connect_error", "generic"]))
@settings(max_examples=100)
def test_error_handler_mapping(exc_type):
    # Generar la excepción correspondiente y verificar el código HTTP de respuesta
    ...
```

### Property tests — Frontend

```typescript
// Feature: mango-plus-enterprise-upgrade, Property 16: ApiClient lanza ApiError tipado
fc.assert(
  fc.asyncProperty(
    fc.integer({ min: 400, max: 599 }),
    fc.string(),
    async (status, endpoint) => {
      // Mock fetch para retornar response con ese status
      // Verificar que apiClient.get() lanza ApiError con status, message, endpoint
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-plus-enterprise-upgrade, Property 20: CORS filtra URLs con formato inválido
fc.assert(
  fc.property(
    fc.array(fc.oneof(
      fc.webUrl(),                          // URLs válidas
      fc.string({ minLength: 1 })           // strings inválidos
    ), { minLength: 1, maxLength: 20 }),
    (origins) => {
      const result = parseAllowedOrigins(origins.join(","));
      // Verificar: todos los elementos de result son URLs válidas
      // Verificar: ningún elemento inválido está en result
    }
  ),
  { numRuns: 100 }
);
```

### Cobertura esperada

| Área | Unit tests | Property tests |
|---|---|---|
| `error_handler.py` | Todos los tipos de excepción | Mapeo exhaustivo de tipos |
| `market.py /screener` | Respuesta exitosa, 502, 503, 504 | Estructura de respuesta |
| `market.py /quotes` | Vacío, 1 ticker, 50 tickers, 51 tickers | Fallo parcial, límite |
| `env_validator.py` | Todas las vars presentes, ninguna, combinaciones | Combinaciones de presencia |
| `apiClient.ts` | 200, 400, 500, timeout, red caída | Todos los status >= 400 |
| `ToastContext.tsx` | Aparece, desaparece a los 5s | Auto-dismiss |
| `Screener.tsx` | Loading, datos, error | — |
| `Watchlist.tsx` | Add válido, add inválido, remove | Ticker inválido no persiste |
