# Plan de Implementación: Mango+ Unified Data & Backtesting

## Visión General

Implementación incremental del sistema unificado de datos de mercado y motor de backtesting para Mango+. Se construyen primero los servicios backend (DataCore, MacroAdapter, LeanDataBridge, MetricsCalculator), luego los routers y schemas, después el frontend (tipos, dashboard, sidebar), y finalmente la validación end-to-end con docker-compose.

## Tareas

- [x] 1. Schemas Pydantic y excepciones tipadas
  - [x] 1.1 Definir excepciones tipadas `TiingoAPIError`, `DataNotAvailableError`, `InsufficientDataError` en `backend/api/services/data_core.py`, `backend/api/services/macro_adapter.py`, y `backend/api/services/lean_bridge.py` respectivamente
    - Cada excepción con atributos descriptivos (status_code, message, ticker, provider, rows)
    - Type Hints en todos los constructores
    - _Requisitos: 1.5, 3.4, 5.3, 14.1, 14.2_
  - [x] 1.2 Agregar schemas Pydantic `BacktestRequest`, `BacktestStatus`, `EquityCurvePoint`, `BacktestMetrics`, `BacktestSummary`, `BacktestResult` en `backend/api/schemas.py`
    - Validación estricta: `initial_capital` con `Field(..., gt=0)`, `tickers` con `min_length=1, max_length=10`
    - Usar `Literal["queued", "running", "completed", "failed"]` para status
    - _Requisitos: 6.2, 6.6, 6.7, 7.2, 14.4_
  - [ ]* 1.3 Escribir property test para validación de parámetros de backtesting
    - **Propiedad 11: Validación de parámetros de backtesting**
    - Verificar que `initial_capital <= 0` falla validación Pydantic y que `tickers` con >10 elementos falla
    - **Valida: Requisitos 6.6, 6.7**
  - [ ]* 1.4 Escribir property test para round-trip de BacktestResult
    - **Propiedad 13: Round-trip de BacktestResult (serialización/deserialización)**
    - Generar objetos `BacktestResult` aleatorios, serializar a JSON y deserializar, verificar equivalencia numérica y fechas
    - **Valida: Requisitos 12.3, 12.4**

- [x] 2. DataCore — Canal REST y normalización
  - [x] 2.1 Implementar clase `DataCore` en `backend/api/services/data_core.py`
    - Inicializar `TiingoClient` con sesión HTTP persistente (Keep-Alive)
    - Método `_batch_tickers(tickers: list[str]) -> list[list[str]]` que agrupa en batches de `TIINGO_BULK_MAX_TICKERS`
    - Método `_normalize_dataframe(raw_data: list[dict]) -> pd.DataFrame` con columnas estándar: `date`, `open`, `high`, `low`, `close`, `volume`, `adjClose`
    - Método `async get_historical(tickers, start_date, end_date, frequency) -> dict[str, tuple[pd.DataFrame, str]]` con fallback a MacroAdapter
    - Solicitar datos con `fmt='object'` para optimización de memoria
    - Timeout de 30s con `TiingoAPIError` en caso de fallo
    - WARNING si `TIINGO_API` está vacía, deshabilitando Canal REST
    - Type Hints completos en todas las funciones
    - _Requisitos: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 4.2, 14.1_
  - [ ]* 2.2 Escribir property test para agrupación batch de tickers
    - **Propiedad 1: Agrupación batch de tickers**
    - Para cualquier lista de N tickers, verificar `ceil(N / MAX)` batches, cada uno con ≤ MAX elementos, y unión = original
    - **Valida: Requisito 1.2**
  - [ ]* 2.3 Escribir property test para normalización de DataFrame
    - **Propiedad 2: Normalización de DataFrame produce columnas estándar**
    - Para cualquier respuesta de datos válida, verificar exactamente las 7 columnas estándar
    - **Valida: Requisitos 1.4, 3.3**
  - [ ]* 2.4 Escribir property test para round-trip DataFrame a JSON
    - **Propiedad 6: Round-trip de DataFrame a JSON**
    - Serializar DataFrame normalizado a JSON y deserializar, verificar equivalencia numérica con tolerancia 0.0001
    - **Valida: Requisito 3.5**

- [x] 3. DataCore — Canal WebSocket IEX y Fan-out
  - [x] 3.1 Implementar Canal WebSocket en `DataCore` (`backend/api/services/data_core.py`)
    - Método `async subscribe_live(tickers: list[str], ws: WebSocket) -> None` con fan-out (una suscripción upstream por ticker)
    - Método `async unsubscribe(ws: WebSocket) -> None` que limpia suscripciones sin clientes
    - Diccionario `_ws_subscriptions: dict[str, set[WebSocket]]` para fan-out
    - Reenvío de ticks con payload `{"ticker", "price", "timestamp", "volume"}`
    - Reconexión automática con backoff exponencial: base 1s, máximo 60s, 10 reintentos
    - Mensaje `{"type": "error", "message": "Connection lost"}` tras agotar reintentos
    - _Requisitos: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 14.1_
  - [ ]* 3.2 Escribir property test para payload de tick WebSocket
    - **Propiedad 3: Payload de tick WebSocket contiene campos requeridos**
    - Verificar que todo tick reenviado contiene exactamente `ticker` (str), `price` (num), `timestamp` (ISO 8601), `volume` (num)
    - **Valida: Requisito 2.2**
  - [ ]* 3.3 Escribir property test para backoff exponencial backend
    - **Propiedad 4: Backoff exponencial de reconexión WebSocket (Backend)**
    - Para cualquier intento n (0 ≤ n ≤ 20), delay = min(2^n, 60), siempre ≥ 1s y ≤ 60s
    - **Valida: Requisito 2.4**
  - [ ]* 3.4 Escribir property test para fan-out de suscripción única
    - **Propiedad 5: Fan-out mantiene suscripción única por ticker**
    - Para N clientes suscritos a un conjunto de tickers, exactamente una suscripción upstream por ticker único
    - **Valida: Requisito 2.6**

- [x] 4. Checkpoint — Verificar DataCore
  - Asegurar que todos los tests pasan, preguntar al usuario si surgen dudas.

- [x] 5. Adaptador Macro
  - [x] 5.1 Implementar clase `MacroAdapter` en `backend/api/services/macro_adapter.py`
    - Método `async get_data(ticker: str, start_date: str, end_date: str) -> pd.DataFrame`
    - Detectar prefijo `FRED:` para usar fuente FRED vía `pandas-datareader`
    - Normalizar salida al formato DataFrame_Normalizado (mismas 7 columnas)
    - Lanzar `DataNotAvailableError(ticker, provider)` si no hay datos
    - Type Hints completos
    - _Requisitos: 3.1, 3.2, 3.3, 3.4, 14.1_

- [x] 6. LeanDataBridge
  - [x] 6.1 Implementar clase `LeanDataBridge` en `backend/api/services/lean_bridge.py`
    - Método `convert_to_lean_csv(df: pd.DataFrame, ticker: str, base_dir: Path) -> Path`
    - Escribir CSV en `<base_dir>/equity/usa/daily/<ticker_lowercase>.csv`
    - Formato: `Date,Open,High,Low,Close,Volume` con fecha `yyyyMMdd HH:mm`
    - Validar mínimo 30 filas, lanzar `InsufficientDataError(ticker, rows)` si no cumple
    - Método `parse_lean_csv(csv_path: Path) -> pd.DataFrame` para validación round-trip
    - Type Hints completos
    - _Requisitos: 5.1, 5.2, 5.3, 5.4, 14.2_
  - [ ]* 6.2 Escribir property test para convención de rutas LEAN
    - **Propiedad 8: Convención de rutas LEAN**
    - Para cualquier ticker válido, verificar ruta `<base_dir>/equity/usa/daily/<ticker_lowercase>.csv`
    - **Valida: Requisito 5.2**
  - [ ]* 6.3 Escribir property test para validación de mínimo de filas
    - **Propiedad 9: Validación de mínimo de filas para LEAN**
    - DataFrame con <30 filas → `InsufficientDataError`; ≥30 filas → éxito
    - **Valida: Requisito 5.3**
  - [ ]* 6.4 Escribir property test para round-trip LEAN CSV
    - **Propiedad 10: Round-trip de conversión LEAN**
    - Convertir DataFrame a CSV LEAN y parsear de vuelta, verificar equivalencia numérica con tolerancia 0.0001
    - **Valida: Requisito 5.4**

- [x] 7. MetricsCalculator y Worker Backtesting
  - [x] 7.1 Implementar clase `MetricsCalculator` en `backend/api/services/metrics.py`
    - `sharpe_ratio(returns: pd.Series) -> float`: `(retorno_anualizado - risk_free_rate) / volatilidad_anualizada`
    - `sortino_ratio(returns: pd.Series) -> float`: solo downside deviation en denominador
    - `max_drawdown(equity_curve: pd.Series) -> float`: porcentaje caída máxima pico-a-valle
    - `win_rate(trades: list[float]) -> float`: operaciones positivas / total
    - `risk_free_rate` configurable vía `RISK_FREE_RATE` env var (default 0.04)
    - Type Hints completos
    - _Requisitos: 7.3, 7.4, 7.5, 7.6, 14.1_
  - [x] 7.2 Implementar lógica del Worker Backtesting en `backend/api/services/lean_bridge.py` o módulo dedicado
    - Job store in-memory: `dict[str, dict]` con estados `queued`, `running`, `completed`, `failed`
    - Ejecución en subprocess separado (no bloquear event loop de FastAPI)
    - Timeout de 300s: terminar proceso y marcar como `failed`
    - Generar equity_curve, benchmark_curve, métricas y summary
    - Usar modelos Pydantic para validar parámetros de entrada
    - _Requisitos: 6.1, 6.3, 6.4, 6.5, 7.1, 7.2, 14.3_
  - [ ]* 7.3 Escribir property test para cálculo de métricas
    - **Propiedad 12: Cálculo correcto de métricas de backtesting**
    - Verificar fórmulas de Sharpe, Sortino, Max Drawdown y Win Rate con series de retornos aleatorias
    - **Valida: Requisitos 7.3, 7.4, 7.5, 7.6**

- [x] 8. Checkpoint — Verificar servicios backend
  - Asegurar que todos los tests pasan, preguntar al usuario si surgen dudas.

- [x] 9. Routers del Backend
  - [x] 9.1 Implementar router de datos en `backend/api/routers/data.py`
    - `GET /historical` con parámetros: `tickers` (coma-separated), `start_date`, `end_date`, `frequency`
    - Respuesta JSON: `{"data": {ticker: [...]}, "source": {ticker: "tiingo"|"fred"|"pandas-datareader"}}`
    - Validación: tickers vacío → 422, fecha inválida → 422, timeout 15s → 504
    - _Requisitos: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_
  - [x] 9.2 Implementar router de backtesting en `backend/api/routers/backtesting.py`
    - `POST /run` → 202 con `{"job_id", "status": "queued"}`
    - `GET /status/{job_id}` → `BacktestStatus`
    - `GET /results/{job_id}` → `BacktestResult` o 404 si no existe, o 200 con error si `failed`
    - Validación: `initial_capital <= 0` → 422, `tickers > 10` → 400
    - _Requisitos: 6.2, 6.3, 6.4, 6.6, 6.7, 7.1, 7.2, 7.7, 7.8_
  - [x] 9.3 Implementar endpoint WebSocket en `backend/api/routers/data.py` o router dedicado
    - `WS /ws/live-prices` que conecta con DataCore para suscripción y fan-out
    - _Requisitos: 2.1, 2.5_
  - [ ]* 9.4 Escribir property test para validación de formato de fecha
    - **Propiedad 7: Validación de formato de fecha**
    - Para cualquier string que no sea ISO 8601 válido, el endpoint retorna 422
    - **Valida: Requisito 4.5**

- [x] 10. Registrar routers en main.py
  - Importar y registrar `data.router` con prefijo `/api/v1/data` y `backtesting.router` con prefijo `/api/v1/backtesting` en `backend/main.py`
  - Agregar dependencias nuevas a `backend/requirements.txt` si es necesario (`tiingo`, `pandas-datareader`, `quantconnect-lean` o similar)
  - _Requisitos: 4.1, 6.2_

- [x] 11. Checkpoint — Verificar endpoints backend
  - Asegurar que todos los tests pasan, preguntar al usuario si surgen dudas.

- [x] 12. Tipos TypeScript del Frontend
  - [x] 12.1 Crear archivo de tipos `frontend/src/types/backtest.ts`
    - Interfaces: `EquityCurvePoint`, `BacktestMetrics`, `BacktestSummary`, `BacktestResult`, `BacktestRequest`
    - Campos tipados que correspondan al schema Pydantic del backend
    - _Requisitos: 12.2_

- [x] 13. Funciones API del Frontend
  - [x] 13.1 Agregar funciones de backtesting en `frontend/src/lib/apiClient.ts`
    - `runBacktest(request: BacktestRequest): Promise<{job_id: string, status: string}>`
    - `getBacktestStatus(jobId: string): Promise<BacktestStatus>`
    - `getBacktestResults(jobId: string): Promise<BacktestResult>`
    - Método POST para `/backtesting/run`, GET para `/backtesting/status` y `/backtesting/results`
    - _Requisitos: 9.2, 12.2_
  - [x] 13.2 Implementar clase `LivePriceSocket` con resiliencia WebSocket en `frontend/src/lib/apiClient.ts`
    - Backoff exponencial: 1s, 2s, 4s, 8s, 16s, 32s, máximo 60s
    - Re-suscripción automática a tickers activos tras reconexión
    - Máximo 10 intentos, luego Toast "Conexión perdida..."
    - _Requisitos: 13.1, 13.2, 13.3, 13.4_
  - [ ]* 13.3 Escribir property test para backoff exponencial frontend
    - **Propiedad 15: Backoff exponencial de reconexión WebSocket (Frontend)**
    - Para cualquier intento n (0 ≤ n ≤ 9), delay = min(2^n * 1000, 60000) ms
    - **Valida: Requisito 13.1**

- [x] 14. Dashboard de Backtesting
  - [x] 14.1 Crear componente `BacktestingDashboard` en `frontend/src/components/BacktestingDashboard.tsx`
    - Formulario: tickers (texto, separados por coma), fecha inicio, fecha fin, capital inicial (default 100000), benchmark (default "SPY")
    - Validación client-side: tickers vacío → "Ingrese al menos un ticker", capital ≤ 0 → "El capital inicial debe ser mayor a cero"
    - Enviar POST a `/api/v1/backtesting/run` al presionar "Ejecutar Simulación"
    - Polling cada 3s a `/api/v1/backtesting/status/{job_id}` mientras estado es `queued` o `running`
    - Indicador de progreso durante polling
    - Toast con error si el backend retorna error HTTP
    - _Requisitos: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6_
  - [x] 14.2 Implementar gráfico de Equity Curve vs Benchmark con `recharts`
    - Dos `<Line>`: equity (verde) y benchmark (gris), normalizadas al capital inicial
    - Eje X con fechas formateadas, eje Y con valores monetarios
    - `<Tooltip>` interactivo con fecha, valor portfolio, valor benchmark
    - Leyenda visible
    - Mensaje "Sin datos de simulación disponibles" si equity_curve está vacío
    - _Requisitos: 10.1, 10.2, 10.3, 10.4_
  - [x] 14.3 Implementar panel de métricas cuantitativas
    - 4 tarjetas: Sharpe Ratio, Sortino Ratio, Max Drawdown (%), Win Rate (%)
    - Formato condicional: Sharpe > 1.0 verde, 0.5-1.0 amarillo, < 0.5 rojo; Drawdown > 20% rojo
    - Resumen: capital inicial, valor final, retorno total (%), total operaciones
    - Mensaje de error si simulación `failed`
    - _Requisitos: 11.1, 11.2, 11.3, 11.4_
  - [ ]* 14.4 Escribir property test para formato condicional de métricas
    - **Propiedad 14: Formato condicional de métricas**
    - Para cualquier Sharpe: >1.0 → verde, 0.5-1.0 → amarillo, <0.5 → rojo; Drawdown >20% → rojo
    - **Valida: Requisito 11.2**

- [x] 15. Integración en Sidebar y ViewContext
  - [x] 15.1 Agregar `"backtesting"` al tipo `View` en `frontend/src/context/ViewContext.tsx`
    - _Requisitos: 8.3_
  - [x] 15.2 Agregar item "Backtesting" en `SIDEBAR_GROUPS` bajo `nav_analysis` en `frontend/src/components/LayoutContent.tsx`
    - Ícono `FlaskConical` de `lucide-react`
    - Vista `backtesting`, labelKey `backtesting`
    - _Requisitos: 8.1, 8.2, 8.4_
  - [x] 15.3 Renderizar `BacktestingDashboard` cuando la vista activa sea `backtesting` en `frontend/src/app/page.tsx`
    - _Requisitos: 8.2_
  - [x] 15.4 Agregar traducción para `backtesting` en `frontend/src/translations/index.ts`
    - _Requisitos: 8.1_

- [x] 16. Checkpoint — Verificar frontend completo
  - Asegurar que todos los tests pasan, preguntar al usuario si surgen dudas.

- [x] 17. Validación End-to-End, Estética y Production Readiness
  - [x] 17.1 Ejecutar `docker-compose up --build` y verificar que backend y frontend arranquen sin errores en logs
    - _Requisitos: 15.1_
  - [x] 17.2 Navegar cada sección del Sidebar en el navegador, verificar que no haya errores de consola JS, pantallas en blanco, ni spinners infinitos
    - _Requisitos: 15.2_
  - [x] 17.3 Verificar datos correctos en cada sección: gráficos con datos reales/prueba, formularios con defaults funcionales, métricas con formato numérico correcto
    - _Requisitos: 15.3_
  - [x] 17.4 Evaluar y corregir estética visual: alineación, espaciado, tipografía, colores, contraste, coherencia con diseño Mango+
    - _Requisitos: 15.4_
  - [x] 17.5 Verificar performance: páginas cargan en <3s, transiciones fluidas, Dashboard no bloquea UI durante polling
    - _Requisitos: 15.5_
  - [x] 17.6 Diagnosticar y corregir cualquier error encontrado (crash, datos faltantes, componente roto, endpoint fallido, CORS) usando DevTools
    - _Requisitos: 15.6_
  - [x] 17.7 Verificar endpoints con herramientas de red: `GET /api/v1/data/historical` retorna datos, `POST /api/v1/backtesting/run` retorna 202, `GET /api/v1/backtesting/status/{job_id}` retorna estado correcto
    - _Requisitos: 15.7_
  - [x] 17.8 Verificar conexión WebSocket para precios en vivo, corregir proxy/CORS si falla
    - _Requisitos: 15.8_
  - [x] 17.9 Ciclo final: `docker-compose down && docker-compose up --build`, navegar todas las secciones, confirmar cero errores pendientes
    - _Requisitos: 15.9_
  - [x] 17.10 Validar production readiness: sin warnings en consola, sin errores 500, JSON bien formateado, UX fluida y profesional
    - _Requisitos: 15.10_

## Notas

- Las tareas marcadas con `*` son opcionales y pueden omitirse para un MVP más rápido
- Cada tarea referencia requisitos específicos para trazabilidad
- Los checkpoints aseguran validación incremental
- Los property tests validan propiedades universales de correctitud definidas en el diseño
- Los unit tests validan ejemplos específicos y casos borde
- hypothesis (backend) y fast-check (frontend) ya están instalados en el proyecto
