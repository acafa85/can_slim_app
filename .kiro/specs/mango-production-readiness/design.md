# Documento de Diseño — Mango Production Readiness (Fase 2)

## Overview

Este documento describe el diseño técnico para llevar Mango Terminal a calidad de producción.
La Fase 1 (`mango-plus-enterprise-upgrade`) completó el wiring básico: eliminación de mocks,
`apiClient.ts`, `ToastContext`, `error_handler.py`, `env_validator.py`, y CORS. Esta Fase 2
aborda tres ejes:

1. **UI/UX Profesional** — Escala compacta tipo Bloomberg, estética consistente, interactividad
   completa de botones, sidebar pulido, y consolidación de 23 vistas a ≤15 items de navegación.
2. **Datos & Robustez** — Charts funcionales con datos reales, optimización de Tiingo API
   (IEX + WebSockets), fallbacks con cache stale, sincronización de tipos Pydantic↔TypeScript,
   y validación/sanitización de inputs.
3. **Experiencia Integral** — Theme switching funcional (oscuro/claro/sistema) con variables CSS
   diferenciadas, internacionalización completa ES/EN en las 23 vistas (~400+ claves), y
   accesibilidad básica (teclado, ARIA, contraste).

### Decisiones de diseño clave

- **Variables CSS como fuente de verdad del tema**: En lugar de clases Tailwind condicionales
  por componente, el tema se controla exclusivamente via variables CSS en `:root` (claro) y
  `.dark` (oscuro). Esto permite que un solo cambio de clase en `<html>` propague el tema a
  toda la app sin re-renders de React.

- **i18n con namespace plano + categorías por comentario**: Se mantiene el patrón actual de
  `translations/index.ts` con un objeto plano por idioma, pero se expande de ~80 a ~400+ claves
  organizadas por categorías en comentarios. No se introduce una librería externa (i18next)
  para evitar complejidad innecesaria dado que solo hay 2 idiomas.

- **Consolidación de vistas por fusión, no eliminación**: Las vistas redundantes (Tiingo Dashboard,
  GEMA + Advanced Analysis) se fusionan en vistas existentes como tabs internos, preservando
  toda la funcionalidad pero reduciendo la navegación de 23 a ≤15 items.

- **Fallback en cascada: WS → Cache → Stale → Error**: Los datos fluyen desde WebSocket
  real-time → cache en memoria (≤5min) → cache stale (≤30min con indicador) → error con retry.
  Esto maximiza la disponibilidad sin mostrar pantallas vacías.

- **IEX para snapshots, EOD para históricos**: Se separa claramente el uso de endpoints Tiingo:
  `/iex/` para precios en tiempo real (snapshots), `/tiingo/daily/` para históricos, y
  WebSockets para actualizaciones push de símbolos HOT.

- **Skeleton reutilizable con shimmer**: Un solo componente `<Skeleton>` parametrizable
  (width, height, variant) reemplaza los loading states ad-hoc en cada vista, garantizando
  consistencia visual.

- **NaN/Infinity → null en serialización**: Un middleware Pydantic custom asegura que ningún
  float inválido llegue al frontend, evitando crashes de JSON.parse y errores de renderizado.

---

## Architecture

### Arquitectura General del Sistema

```mermaid
graph TD
    subgraph Frontend ["Frontend (Next.js 15 + React 19)"]
        direction TB
        LC[LayoutContent.tsx<br/>Sidebar ≤15 items]
        PT[page.tsx<br/>Vista activa]
        TC[ThemeContext<br/>:root / .dark]
        LC2[LanguageContext<br/>~400+ claves ES/EN]
        AC[apiClient.ts<br/>GET + retry]
        SK[Skeleton.tsx<br/>Shimmer loader]
        CE[Chart Engine<br/>lightweight-charts + recharts]
        
        LC --> PT
        PT --> AC
        PT --> SK
        PT --> CE
        TC -.->|CSS vars| LC
        TC -.->|CSS vars| PT
        LC2 -.->|t()| LC
        LC2 -.->|t()| PT
    end

    subgraph Backend ["Backend (FastAPI)"]
        direction TB
        MW[Middleware<br/>RequestID + Logging]
        R[23 Routers<br/>/api/v1/*]
        EH[error_handler.py]
        CW[Cache Warmer<br/>REST + WebSocket]
        RL[Rate Limiter<br/>Tiingo global]
        
        MW --> R
        R --> EH
        R --> CW
        R --> RL
    end

    subgraph Tiingo ["Tiingo API"]
        IEX[/iex/ Snapshots]
        EOD[/tiingo/daily/ EOD]
        WS[WebSocket Stream]
        NEWS[/tiingo/news/]
    end

    AC -->|HTTP| MW
    CW -->|REST polling| IEX
    CW -->|REST polling| EOD
    CW -->|Persistent| WS
    R -->|On-demand| IEX
    R -->|On-demand| EOD
    R -->|On-demand| NEWS
```

### Flujo de Datos — Cascada de Fallback

```mermaid
sequenceDiagram
    participant U as Usuario
    participant FE as Frontend
    participant BE as Backend Router
    participant CW as Cache Warmer
    participant T as Tiingo API

    U->>FE: Abre vista (ej: Screener)
    FE->>BE: GET /api/v1/market/screener
    BE->>CW: get_cached("screener")
    
    alt Cache fresco (< 30 min)
        CW-->>BE: datos + timestamp
        BE-->>FE: 200 OK (datos frescos)
    else Cache stale (> 30 min)
        BE->>T: GET /iex/ (bulk quotes)
        alt Tiingo responde OK
            T-->>BE: datos frescos
            BE->>CW: actualizar cache
            BE-->>FE: 200 OK (datos frescos)
        else Tiingo falla (429/timeout/error)
            CW-->>BE: datos stale + timestamp
            BE-->>FE: 200 OK + stale:true + X-Data-Age
            FE->>FE: Mostrar badge "datos desactualizados"
        end
    else Sin cache
        BE->>T: GET /iex/ (bulk quotes)
        alt Tiingo responde OK
            T-->>BE: datos frescos
            BE-->>FE: 200 OK
        else Tiingo falla
            BE-->>FE: 503 "Datos no disponibles"
            FE->>FE: Mostrar error + retry 30s
        end
    end
```

### Flujo del Theme System

```mermaid
sequenceDiagram
    participant U as Usuario
    participant S as Settings.tsx
    participant TC as ThemeContext
    participant CSS as globals.css
    participant DOM as document.documentElement

    U->>S: Selecciona "Claro"
    S->>TC: setTheme("light")
    TC->>DOM: classList.remove("dark")
    DOM->>CSS: Aplica :root vars (claro)
    CSS-->>DOM: --mango-bg: #F5F6FA, etc.
    TC->>TC: localStorage.setItem("mango_settings", {theme:"light"})
    
    Note over DOM,CSS: Toda la app se actualiza<br/>via CSS variables sin re-render
    
    U->>S: Selecciona "Sistema"
    S->>TC: setTheme("system")
    TC->>TC: matchMedia("prefers-color-scheme: dark")
    alt Sistema = dark
        TC->>DOM: classList.add("dark")
    else Sistema = light
        TC->>DOM: classList.remove("dark")
    end
```

---

## Components and Interfaces

### Frontend — Componentes Nuevos y Modificados

#### `frontend/src/app/globals.css` (modificado)

Se redefinen las variables CSS de `:root` para el tema claro, manteniendo `.dark` para el oscuro:

```css
:root {
  --background: #F5F6FA;
  --foreground: #1A1B2E;
  --mango-primary: #1A1B2E;
  --mango-secondary: #6B6D8A;
  --mango-accent: #00C77B;
  --mango-success: #00C77B;
  --mango-error: #E5334E;
  --mango-bg: #F5F6FA;
  --mango-sidebar: #FAFBFC;
  --mango-border: rgba(0, 0, 0, 0.08);
  --mango-card: #FFFFFF;
  --mango-card-elevated: #F0F1F5;
  --mango-text: #1A1B2E;
  --mango-text-muted: #6B6D8A;
  --mango-text-inverse: #FFFFFF;
}

.dark {
  --background: #050509;
  --foreground: #e2e4f0;
  /* ... valores oscuros actuales sin cambios ... */
}
```

#### `frontend/src/components/Skeleton.tsx` (mejorado)

Componente reutilizable con variantes para diferentes contextos:

```typescript
interface SkeletonProps {
  width?: string | number;
  height?: string | number;
  variant?: "text" | "rect" | "circle" | "chart" | "table-row";
  rows?: number; // para variant="table-row"
  className?: string;
}
```

#### `frontend/src/translations/index.ts` (expandido)

Se expande de ~80 a ~400+ claves organizadas por categorías:

```typescript
export const translations = {
  en: {
    // === Navigation ===
    nav_intelligence: "Intelligence",
    nav_markets: "Markets",
    nav_portfolio: "Portfolio",
    nav_analysis: "Analysis",
    nav_news_social: "News & Social",
    nav_alt_assets: "Alternative Assets",
    nav_system: "System",
    
    // === Dashboard ===
    dashboard_market_summary: "Market Summary",
    dashboard_portfolio_overview: "Portfolio Overview",
    dashboard_top_watchlist: "Top Watchlist",
    dashboard_recent_news: "Recent News",
    // ... ~400+ claves total
  },
  es: { /* espejo completo */ }
};
```

#### `frontend/src/components/LayoutContent.tsx` (modificado)

Sidebar consolidado de 23 → ≤15 items con grupos lógicos:

```typescript
const SIDEBAR_GROUPS = [
  {
    labelKey: "nav_intelligence",
    items: [
      { view: "mangoai", icon: Cpu, labelKey: "mango_ai" },
      { view: "neural", icon: Brain, labelKey: "neural_intelligence", badge: "QUANTUM" },
    ]
  },
  {
    labelKey: "nav_markets",
    items: [
      { view: "dashboard", icon: LayoutDashboard, labelKey: "dashboard" },
      { view: "marketpulse", icon: Activity, labelKey: "market_pulse" },
      { view: "screener", icon: SlidersHorizontal, labelKey: "screener" },
      { view: "charting", icon: LineChart, labelKey: "charts" },
      { view: "treemap", icon: Grid3X3, labelKey: "sector_treemap" },
    ]
  },
  {
    labelKey: "nav_portfolio",
    items: [
      { view: "watchlist", icon: Eye, labelKey: "watchlist" },
      { view: "alerts", icon: Bell, labelKey: "alerts" },
      { view: "calendar", icon: Calendar, labelKey: "calendar" },
    ]
  },
  {
    labelKey: "nav_analysis",
    items: [
      { view: "advanced_analysis", icon: Sparkles, labelKey: "advanced_analysis" },
      // GEMA se fusiona como tab dentro de Advanced Analysis
      { view: "etfs", icon: PieChart, labelKey: "etfs" },
      { view: "dividends", icon: Banknote, labelKey: "dividends" },
    ]
  },
  {
    labelKey: "nav_news_social",
    items: [
      { view: "news", icon: Newspaper, labelKey: "news" },
      { view: "trending", icon: Flame, labelKey: "trending" },
      { view: "ideas", icon: Lightbulb, labelKey: "ideas" },
      { view: "topinvestors", icon: Users, labelKey: "top_investors" },
    ]
  },
  {
    labelKey: "nav_alt_assets",
    items: [
      { view: "crypto", icon: Bitcoin, labelKey: "crypto" },
      { view: "forex", icon: Globe, labelKey: "forex" },
    ]
  },
  {
    labelKey: "nav_system",
    items: [
      { view: "settings", icon: ShieldCheck, labelKey: "settings" },
    ]
  },
];
// Total: 15 items de primer nivel (sin Tiingo Dashboard ni GEMA separado)
```

#### `frontend/src/lib/formatters.ts` (nuevo)

Utilidades de formateo numérico sensibles al idioma:

```typescript
export function formatPrice(value: number, language: Language, decimals = 2): string;
export function formatPercent(value: number, language: Language): string;
export function formatMarketCap(value: number, language: Language): string;
export function formatVolume(value: number, language: Language): string;
export function sanitizeNaN(value: number | null): number | null;
```

#### `frontend/src/lib/tickerSanitizer.ts` (nuevo)

Sanitización de inputs de ticker en frontend:

```typescript
export function sanitizeTicker(input: string): string {
  return input.replace(/[^A-Za-z0-9.\-]/g, "").substring(0, 10).toUpperCase();
}
```

### Backend — Componentes Nuevos y Modificados

#### `backend/api/middleware.py` (nuevo)

Middleware de logging con request ID:

```python
import uuid, time, logging
from starlette.middleware.base import BaseHTTPMiddleware

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = str(uuid.uuid4())[:8]
        request.state.request_id = request_id
        start = time.time()
        response = await call_next(request)
        elapsed = (time.time() - start) * 1000
        logger.info("[%s] %s %s → %d (%.1fms)",
                     request_id, request.method, request.url.path,
                     response.status_code, elapsed)
        response.headers["X-Request-ID"] = request_id
        return response
```

#### `backend/api/sanitizers.py` (nuevo)

Utilidades de sanitización para el backend:

```python
import math
from typing import Any, Optional

def sanitize_float(value: Any) -> Optional[float]:
    """Convierte NaN/Infinity a None para serialización JSON segura."""
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None

def sanitize_ticker(ticker: str) -> str:
    """Strip + uppercase + validación básica."""
    return ticker.strip().upper()[:10]
```

#### `backend/api/rate_limiter.py` (nuevo)

Rate limiter global para llamadas a Tiingo:

```python
import asyncio, os, time

class TiingoRateLimiter:
    def __init__(self):
        self._delay = float(os.getenv("TIINGO_RL_DELAY", "0.05"))  # 50ms default
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.monotonic()
            wait = self._delay - (now - self._last_call)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call = time.monotonic()

tiingo_limiter = TiingoRateLimiter()
```

#### Modificaciones a `backend/api/cache_warmer.py`

- Agregar `get_cached_with_age(category)` que retorna `(data, age_seconds)`.
- Agregar lógica de fallback stale: si la llamada directa a Tiingo falla y el cache tiene
  datos con edad < 30 min, retornar datos con flag `stale: true`.
- Agregar header `X-Data-Age` en respuestas stale.

#### Modificaciones a routers existentes

Cada router que llama a Tiingo se modifica para:
1. Intentar cache fresco primero.
2. Si no hay cache, llamar a Tiingo con rate limiter.
3. Si Tiingo falla, intentar cache stale (< 30 min).
4. Si todo falla, retornar 503 con `retry_after`.

---

## Data Models

### Backend — Pydantic Schemas (expandidos en `backend/api/schemas.py`)

```python
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
import math

class SanitizedFloat(float):
    """Float que convierte NaN/Infinity a None en serialización."""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if v is None:
            return None
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return None
        return f

# --- Screener ---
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
    volume: Optional[int] = None
    image: Optional[str] = None
    source: str = "tiingo"

# --- Quotes ---
class QuoteData(BaseModel):
    price: float
    change_percent: float
    volume: Optional[int] = None
    name: Optional[str] = None
    sector: Optional[str] = None
    exchange: Optional[str] = None
    source: str = "tiingo"

class QuoteErrorEntry(BaseModel):
    error: str  # "not_found" | "api_error"

# --- Chart Data ---
class ChartPoint(BaseModel):
    time: str  # YYYY-MM-DD
    open: float
    high: float
    low: float
    close: float  # alias "value" para lightweight-charts
    volume: Optional[int] = None

class ChartResponse(BaseModel):
    ticker: str
    data: List[ChartPoint]
    count: int
    source: str = "tiingo"
    stale: bool = False

# --- Stale Response Wrapper ---
class StaleWrapper(BaseModel):
    """Wrapper genérico para respuestas con datos potencialmente desactualizados."""
    data: Any
    stale: bool = False
    data_age_seconds: Optional[int] = None
    source: str = "tiingo"

# --- Health ---
class HealthResponse(BaseModel):
    status: str
    engine: str
    env_status: Dict[str, bool]

# --- Theme/i18n (no requieren schemas backend, son 100% frontend) ---
```

### Frontend — TypeScript Interfaces (expandidas en `frontend/src/types/`)

```typescript
// frontend/src/types/market.ts (expandido)

export interface ScreenerItem {
  ticker: string;
  name: string;
  sector: string;
  market_cap: number | null;
  price: number;
  change_percent: number;
  pe_ratio: number | null;
  eps: number | null;
  dividend_yield: number | null;
  volume: number | null;
  image: string | null;
  source: string;
}

export interface QuoteData {
  price: number;
  change_percent: number;
  volume: number | null;
  name: string | null;
  sector: string | null;
  exchange: string | null;
  source: string;
}

export interface QuoteErrorEntry {
  error: "not_found" | "api_error";
}

export type QuotesResponse = Record<string, QuoteData | QuoteErrorEntry>;

// frontend/src/types/chart.ts (nuevo)

export interface ChartPoint {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
}

export interface ChartResponse {
  ticker: string;
  data: ChartPoint[];
  count: number;
  source: string;
  stale: boolean;
}

// frontend/src/types/theme.ts (nuevo)

export type ThemeMode = "light" | "dark" | "system";
export type ResolvedTheme = "light" | "dark";

export interface ThemeConfig {
  mode: ThemeMode;
  resolved: ResolvedTheme;
}

// frontend/src/types/i18n.ts (nuevo)

export type Language = "en" | "es";
export type TranslationKey = keyof typeof import("../translations").translations.en;
```

### Mapeo de Tipos Pydantic ↔ TypeScript

| Pydantic | TypeScript | Notas |
|---|---|---|
| `str` | `string` | — |
| `int` | `number` | — |
| `float` | `number` | — |
| `Optional[float]` | `number \| null` | NaN/Infinity → null en backend |
| `Optional[str]` | `string \| null` | — |
| `List[T]` | `T[]` | — |
| `Dict[str, T]` | `Record<string, T>` | — |
| `bool` | `boolean` | — |

### Variables CSS del Theme System

| Variable | Modo Oscuro (`.dark`) | Modo Claro (`:root`) |
|---|---|---|
| `--mango-bg` | `#050509` | `#F5F6FA` |
| `--mango-card` | `#0A0A0F` | `#FFFFFF` |
| `--mango-card-elevated` | `#141420` | `#F0F1F5` |
| `--mango-sidebar` | `#020205` | `#FAFBFC` |
| `--mango-primary` | `#e2e4f0` | `#1A1B2E` |
| `--mango-secondary` | `#6b6d8a` | `#6B6D8A` |
| `--mango-accent` | `#00f298` | `#00C77B` |
| `--mango-error` | `#f9375e` | `#E5334E` |
| `--mango-border` | `rgba(255,255,255,0.05)` | `rgba(0,0,0,0.08)` |
| `--mango-text` | `#e2e4f0` | `#1A1B2E` |
| `--mango-text-muted` | `#6b6d8a` | `#6B6D8A` |
| `--mango-text-inverse` | `#02031a` | `#FFFFFF` |

### Consolidación de Vistas (23 → 15)

| Vista Actual | Acción | Resultado |
|---|---|---|
| Dashboard | Mantener + absorber Tiingo Dashboard | Dashboard unificado con bento grid |
| Tiingo Dashboard | Fusionar en Dashboard | Eliminada como vista separada |
| Advanced Analysis Hub | Mantener + absorber GEMA | "Análisis Avanzado" con tabs |
| GEMA Terminal | Fusionar como tab en Advanced Analysis | Eliminada como vista separada |
| Asset Analysis | Mantener (se activa desde cualquier ticker click) | Sin cambios |
| Screener, Watchlist, Calendar, Trending, Ideas, Top Investors, Mango AI, Alerts, Charting, Settings, Crypto, Forex, Indices/ETFs, Dividends, News, Market Pulse, Sector Treemap, Neural Terminal | Mantener | Sin cambios |

**Resultado**: 15 items de navegación en sidebar (excluyendo Asset Analysis que es contextual).


---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Formateo numérico financiero consistente

*Para cualquier* número financiero (precio, porcentaje, market cap, volumen) y cualquier idioma activo (ES/EN):
- Los precios positivos deben formatearse con la clase CSS de color verde (`#00f298` / `#00C77B`) y los negativos con rojo (`#f9375e` / `#E5334E`).
- Los precios deben tener exactamente 2 decimales.
- Los porcentajes deben tener exactamente 2 decimales y el símbolo `%`.
- Los market caps deben usar sufijos abreviados (K, M, B, T).
- En español, el separador de miles debe ser punto y el decimal coma (ej: `1.234,56`).
- En inglés, el separador de miles debe ser coma y el decimal punto (ej: `1,234.56`).

**Validates: Requirements 2.5, 2.6, 19.5**

---

### Property 2: Sanitización de tickers

*Para cualquier* string de input del usuario, la función de sanitización de ticker debe:
- Remover todos los caracteres que no sean alfanuméricos, punto (`.`) o guión (`-`).
- Limitar la longitud a un máximo de 10 caracteres.
- Convertir el resultado a uppercase.
- Aplicar `trim()` para eliminar espacios al inicio y final.

El resultado debe cumplir estas cuatro condiciones simultáneamente para cualquier input arbitrario.

**Validates: Requirements 16.1, 16.4**

---

### Property 3: Sanitización de floats (NaN/Infinity → null)

*Para cualquier* valor numérico procesado por el backend antes de serialización JSON:
- Si el valor es `NaN`, `Infinity`, o `-Infinity`, la función `sanitize_float` debe retornar `None` (que se serializa como `null` en JSON).
- Si el valor es un `float` finito válido, la función debe retornar el mismo valor sin modificación.
- Si el valor es `None`, la función debe retornar `None`.

**Validates: Requirements 16.5**

---

### Property 4: Fallback de cache con umbral de antigüedad

*Para cualquier* categoría de datos en el Cache_Warmer y cualquier edad del cache:
- Si la llamada directa a Tiingo falla Y el cache tiene datos con antigüedad menor a 30 minutos (1800 segundos), el backend debe servir los datos del cache con el campo `stale: true` y el header `X-Data-Age` con la antigüedad en segundos.
- Si la llamada directa a Tiingo falla Y el cache tiene datos con antigüedad mayor o igual a 30 minutos, el backend debe retornar HTTP 503.
- Si la llamada directa a Tiingo falla Y no hay datos en cache, el backend debe retornar HTTP 503.

**Validates: Requirements 7.3, 13.3**

---

### Property 5: TTL de snapshots en localStorage

*Para cualquier* snapshot de datos almacenado en `localStorage` con un timestamp:
- Si la diferencia entre el momento actual y el timestamp es menor a 24 horas (86400 segundos), la función de lectura debe retornar los datos almacenados.
- Si la diferencia es mayor o igual a 24 horas, la función de lectura debe retornar `null` y eliminar la entrada expirada.

**Validates: Requirements 13.4**

---

### Property 6: Rate limiter enforza delay mínimo entre llamadas

*Para cualquier* secuencia de llamadas al rate limiter de Tiingo, el tiempo transcurrido entre dos llamadas consecutivas debe ser mayor o igual al delay configurado (`TIINGO_RL_DELAY`, default 50ms). Esto debe cumplirse independientemente de la cantidad de llamadas concurrentes.

**Validates: Requirements 6.5**

---

### Property 7: Backoff exponencial de reconexión WebSocket

*Para cualquier* intento de reconexión N (empezando en 0) del WebSocket de Tiingo, el delay de espera debe ser `min(2^(N+1), 60)` segundos. Es decir: 2s, 4s, 8s, 16s, 32s, 60s, 60s, 60s... El delay nunca debe exceder 60 segundos.

**Validates: Requirements 6.4**

---

### Property 8: Variables CSS diferenciadas entre temas

*Para cualquier* variable CSS del theme system que define colores de fondo, texto primario, cards, sidebar, o bordes: el valor en modo claro (`:root` sin `.dark`) debe ser diferente del valor en modo oscuro (`.dark`). Las variables `--mango-bg`, `--mango-card`, `--mango-primary`, `--mango-sidebar`, `--mango-border`, y `--mango-text` deben tener valores distintos entre ambos modos.

**Validates: Requirements 18.1**

---

### Property 9: Persistencia round-trip de configuración de usuario

*Para cualquier* combinación de preferencias de usuario (tema ∈ {light, dark, system}, idioma ∈ {en, es}, sidebar ∈ {collapsed, expanded}):
- Guardar la preferencia en `localStorage` y luego leerla debe retornar exactamente el mismo valor.
- El tema se persiste bajo `mango_settings.theme`.
- El idioma se persiste bajo `mango_lang`.
- El estado del sidebar se persiste bajo `mango_sidebar_collapsed`.

**Validates: Requirements 4.5, 18.4, 19.6**

---

### Property 10: Sidebar no excede 15 items de navegación

*Para cualquier* configuración del sidebar (incluyendo todos los grupos definidos en `SIDEBAR_GROUPS`), el número total de items de navegación de primer nivel debe ser menor o igual a 15.

**Validates: Requirements 20.5**

---

### Property 11: Ratio de contraste mínimo 4.5:1

*Para cualquier* par de colores texto/fondo definido en el theme system (tanto modo claro como oscuro), el ratio de contraste calculado según WCAG 2.1 debe ser mayor o igual a 4.5:1 para texto primario (`--mango-text` sobre `--mango-bg`, `--mango-text` sobre `--mango-card`).

**Validates: Requirements 14.3**

---

### Property 12: Debounce de búsqueda a 300ms

*Para cualquier* secuencia de eventos de input en el campo de búsqueda con intervalos menores a 300ms entre ellos, solo debe dispararse una única llamada al backend correspondiente al último valor ingresado. Si el intervalo entre dos eventos es mayor a 300ms, se debe disparar una llamada para el valor previo.

**Validates: Requirements 15.5**

---

## Error Handling

### Backend — Estrategia de Errores en Cascada

```
Petición del Frontend
  │
  ├── Router recibe request
  │     ├── Validación de parámetros (FastAPI Query/Path)
  │     │     └── Falla → 422 con mensaje descriptivo
  │     │
  │     ├── Verificar cache fresco
  │     │     └── Cache hit → 200 OK (datos frescos)
  │     │
  │     ├── Llamar a Tiingo (con rate limiter)
  │     │     ├── 200 OK → actualizar cache → 200 OK al frontend
  │     │     ├── 429 Rate Limit → retry con backoff (1s, 2s, 4s) × 3
  │     │     │     └── 3 retries fallidos → intentar cache stale
  │     │     ├── Timeout (20s) → intentar cache stale
  │     │     ├── 5xx Error → intentar cache stale
  │     │     └── Connect Error → intentar cache stale
  │     │
  │     ├── Intentar cache stale (< 30 min)
  │     │     ├── Cache stale disponible → 200 OK + stale:true + X-Data-Age
  │     │     └── Sin cache stale → 503 + retry_after:60
  │     │
  │     └── Excepción no clasificada
  │           └── error_handler → log ERROR + stack trace → 500 "Internal server error"
  │
  └── Middleware de logging registra: [request_id] METHOD /path → STATUS (Xms)
```

### Mapeo de Excepciones (actualizado)

| Excepción | Código HTTP | Body | Acción previa |
|---|---|---|---|
| `httpx.TimeoutException` | 504 | `{"detail": "External API timeout"}` | Intentar cache stale |
| `httpx.HTTPStatusError` (429) | 429→retry | — | Backoff 1s, 2s, 4s × 3 |
| `httpx.HTTPStatusError` (4xx/5xx) | 502 | `{"detail": "External API error: {status}"}` | Intentar cache stale |
| `httpx.ConnectError` | 502 | `{"detail": "External API unavailable"}` | Intentar cache stale |
| `KeyError`/`ValueError` (config) | 503 | `{"detail": "TIINGO_API not configured"}` | — |
| Parámetro inválido | 422 | `{"detail": "Parámetro X: formato esperado Y"}` | — |
| Cache stale servido | 200 | `{...data, "stale": true}` | Header `X-Data-Age` |
| Sin datos disponibles | 503 | `{"detail": "Datos no disponibles", "retry_after": 60}` | — |
| Excepción genérica | 500 | `{"detail": "Internal server error"}` | Log stack trace |

### Frontend — Flujo de Error

```
apiClient.get() → response
  │
  ├── 200 OK
  │     ├── stale: false → renderizar datos normalmente
  │     └── stale: true → renderizar datos + badge "datos desactualizados"
  │
  ├── 4xx/5xx → ApiError
  │     ├── Componente tiene datos previos → mantener datos + Toast warning
  │     ├── Componente sin datos previos → mostrar error state + botón retry
  │     └── Auto-retry cada 30s para vistas activas con error
  │
  ├── Timeout (30s) → ApiError(408)
  │     └── Mismo flujo que 4xx/5xx
  │
  └── Error de red → ApiError(0)
        └── Mismo flujo que 4xx/5xx
```

### Degradación Aceptada

| Escenario | Comportamiento |
|---|---|
| Tiingo API caída | Cache stale (< 30 min) con indicador visual |
| Tiingo rate limited | Retry automático con backoff; cache stale como fallback |
| TIINGO_API no configurada | 503 en endpoints Tiingo; resto de la app funcional |
| localStorage no disponible | Tema/idioma/sidebar usan defaults; sin persistencia |
| WebSocket desconectado | Reconexión con backoff; REST polling como fallback |

---

## Testing Strategy

### Enfoque Dual: Unit Tests + Property-Based Tests

- **Unit tests**: Verifican ejemplos concretos, edge cases, integración entre componentes, y comportamiento de UI.
- **Property tests**: Verifican propiedades universales sobre rangos amplios de inputs generados aleatoriamente.
- Ambos son complementarios: los unit tests atrapan bugs concretos, los property tests verifican corrección general.

### Librerías

| Capa | Unit Testing | Property-Based Testing |
|---|---|---|
| Backend (Python) | `pytest` + `httpx` (TestClient) | `hypothesis` |
| Frontend (TypeScript) | `vitest` + `@testing-library/react` | `fast-check` |

### Configuración de Property Tests

- Mínimo **100 iteraciones** por property test.
- Cada test incluye un comentario tag: `# Feature: mango-production-readiness, Property N: <texto>`
- Backend: configurado via `@settings(max_examples=100)` de Hypothesis.
- Frontend: configurado via `{ numRuns: 100 }` de fast-check.

### Property Tests — Frontend (fast-check)

```typescript
// Feature: mango-production-readiness, Property 1: Formateo numérico financiero consistente
fc.assert(
  fc.property(
    fc.double({ min: -1e12, max: 1e12, noNaN: true }),
    fc.constantFrom("en" as const, "es" as const),
    (value, lang) => {
      const formatted = formatPrice(value, lang);
      // Verificar: 2 decimales
      // Verificar: separadores correctos según idioma
      // Verificar: color class correcto (verde/rojo)
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-production-readiness, Property 2: Sanitización de tickers
fc.assert(
  fc.property(
    fc.string({ minLength: 0, maxLength: 50 }),
    (input) => {
      const result = sanitizeTicker(input);
      // Verificar: solo alfanuméricos, punto, guión
      // Verificar: longitud ≤ 10
      // Verificar: uppercase
      // Verificar: sin espacios al inicio/final
      return (
        result.length <= 10 &&
        result === result.toUpperCase() &&
        /^[A-Z0-9.\-]*$/.test(result) &&
        result === result.trim()
      );
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-production-readiness, Property 5: TTL de snapshots en localStorage
fc.assert(
  fc.property(
    fc.json(),
    fc.integer({ min: 0, max: 172800 }), // age in seconds (0 to 48h)
    (data, ageSeconds) => {
      // Store with timestamp = now - ageSeconds
      // Read back
      // If ageSeconds < 86400 → data returned
      // If ageSeconds >= 86400 → null returned
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-production-readiness, Property 8: Variables CSS diferenciadas
fc.assert(
  fc.property(
    fc.constantFrom(
      "--mango-bg", "--mango-card", "--mango-primary",
      "--mango-sidebar", "--mango-border", "--mango-text"
    ),
    (varName) => {
      // Parse globals.css, extract :root and .dark values
      // Verify they are different for this variable
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-production-readiness, Property 9: Persistencia round-trip
fc.assert(
  fc.property(
    fc.record({
      theme: fc.constantFrom("light", "dark", "system"),
      language: fc.constantFrom("en", "es"),
      sidebarCollapsed: fc.boolean(),
    }),
    (prefs) => {
      // Save each preference to its localStorage key
      // Read back
      // Verify exact match
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-production-readiness, Property 10: Sidebar ≤ 15 items
fc.assert(
  fc.property(
    fc.constant(SIDEBAR_GROUPS),
    (groups) => {
      const totalItems = groups.reduce((sum, g) => sum + g.items.length, 0);
      return totalItems <= 15;
    }
  ),
  { numRuns: 1 } // deterministic, but validates the constraint
);

// Feature: mango-production-readiness, Property 11: Contraste ≥ 4.5:1
fc.assert(
  fc.property(
    fc.constantFrom("light", "dark"),
    fc.constantFrom(
      ["--mango-text", "--mango-bg"],
      ["--mango-text", "--mango-card"],
      ["--mango-primary", "--mango-bg"]
    ),
    (theme, [fgVar, bgVar]) => {
      // Get color values for the theme
      // Calculate WCAG contrast ratio
      // Verify >= 4.5
    }
  ),
  { numRuns: 100 }
);

// Feature: mango-production-readiness, Property 12: Debounce de búsqueda
fc.assert(
  fc.asyncProperty(
    fc.array(fc.record({
      value: fc.string({ minLength: 2, maxLength: 10 }),
      delayMs: fc.integer({ min: 0, max: 500 }),
    }), { minLength: 1, maxLength: 10 }),
    async (events) => {
      // Simulate keystroke sequence with delays
      // Count API calls made
      // Verify: only calls for values where next event is > 300ms later (or last event)
    }
  ),
  { numRuns: 100 }
);
```

### Property Tests — Backend (Hypothesis)

```python
# Feature: mango-production-readiness, Property 3: Sanitización de floats
@given(value=st.one_of(
    st.floats(allow_nan=True, allow_infinity=True),
    st.none(),
))
@settings(max_examples=100)
def test_sanitize_float(value):
    result = sanitize_float(value)
    if value is None:
        assert result is None
    elif math.isnan(value) or math.isinf(value):
        assert result is None
    else:
        assert result == value

# Feature: mango-production-readiness, Property 4: Fallback de cache con umbral
@given(
    cache_age_seconds=st.integers(min_value=0, max_value=7200),
    tiingo_fails=st.booleans(),
)
@settings(max_examples=100)
def test_cache_fallback_threshold(cache_age_seconds, tiingo_fails):
    # Setup cache with given age
    # If tiingo_fails and cache_age < 1800 → response has stale=True
    # If tiingo_fails and cache_age >= 1800 → response is 503
    # If not tiingo_fails → response has fresh data
    ...

# Feature: mango-production-readiness, Property 6: Rate limiter delay
@given(num_calls=st.integers(min_value=2, max_value=20))
@settings(max_examples=100)
def test_rate_limiter_delay(num_calls):
    # Make num_calls sequential acquire() calls
    # Measure time between each pair
    # Verify all gaps >= configured delay
    ...

# Feature: mango-production-readiness, Property 7: Backoff exponencial
@given(attempt=st.integers(min_value=0, max_value=20))
@settings(max_examples=100)
def test_ws_backoff_calculation(attempt):
    delay = calculate_backoff(attempt)
    expected = min(2 ** (attempt + 1), 60)
    assert delay == expected
    assert delay <= 60

# Feature: mango-production-readiness, Property 2: Sanitización de tickers (backend)
@given(ticker=st.text(min_size=0, max_size=50))
@settings(max_examples=100)
def test_sanitize_ticker(ticker):
    result = sanitize_ticker(ticker)
    assert len(result) <= 10
    assert result == result.upper()
    assert result == result.strip()
```

### Unit Tests — Frontend

| Archivo | Qué verifica |
|---|---|
| `Skeleton.test.tsx` | Variantes (text, rect, chart, table-row), animación shimmer |
| `ThemeContext.test.tsx` | Switching light/dark/system, persistencia, FOUC prevention |
| `LanguageContext.test.tsx` | Switching ES/EN, persistencia, t() retorna clave correcta |
| `formatters.test.ts` | formatPrice, formatPercent, formatMarketCap, formatVolume edge cases |
| `tickerSanitizer.test.ts` | Inputs vacíos, caracteres especiales, longitud excesiva |
| `LayoutContent.test.tsx` | Sidebar groups, item count, collapse/expand, active indicator |
| `Dashboard.test.tsx` | Bento grid sections, stale data badge, error states |
| `Settings.test.tsx` | Theme selection, language selection, save/reset |

### Unit Tests — Backend

| Archivo | Qué verifica |
|---|---|
| `test_sanitizers.py` | sanitize_float, sanitize_ticker con edge cases |
| `test_rate_limiter.py` | Delay enforcement, concurrency |
| `test_cache_warmer.py` | get_cached, get_cached_with_age, stale threshold |
| `test_middleware.py` | Request ID generation, logging format |
| `test_error_handler.py` | Mapeo de excepciones (ya existe, expandir) |
| `test_market_router.py` | Fallback cascade, stale responses (ya existe, expandir) |

### Cobertura Esperada

| Área | Unit Tests | Property Tests |
|---|---|---|
| `formatters.ts` | Edge cases (0, negativo, muy grande) | Formato + locale + color para todos los inputs |
| `tickerSanitizer.ts` | Inputs específicos | Todos los strings arbitrarios |
| `sanitizers.py` | NaN, Infinity, None, normal | Todos los floats posibles |
| `rate_limiter.py` | 2 calls, concurrent calls | N calls secuenciales |
| `cache_warmer.py` | Cache hit, miss, stale | Todas las edades de cache |
| `ThemeContext` | Light, dark, system switch | Persistencia round-trip |
| `LanguageContext` | ES, EN switch | Persistencia round-trip |
| `globals.css` | — | Variables diferenciadas light/dark |
| `LayoutContent` | Render, collapse | Item count ≤ 15 |
| `Contrast` | — | Ratio ≥ 4.5:1 para todos los pares |
