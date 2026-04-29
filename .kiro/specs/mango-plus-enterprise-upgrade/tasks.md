# Tasks — Mango+ Enterprise Upgrade (Fase 1)

## Task List

- [x] 1. Backend: Error Handler y schemas base
  - [x] 1.1 Crear `backend/api/error_handler.py` con función `handle_httpx_error(exc, api_name)` que mapea `httpx.TimeoutException` → 504, `httpx.HTTPStatusError` → 502, `Exception` genérica → 500 (con logging del stack trace)
  - [x] 1.2 Agregar modelos Pydantic `ScreenerItem`, `QuoteData`, `QuoteErrorEntry`, `HealthResponse` a `backend/api/schemas.py`

- [x] 2. Backend: Env Validator
  - [x] 2.1 Crear `backend/api/env_validator.py` con función `validate_env() -> dict[str, bool]` que verifica `ALPHA_VANTAGE_API_KEY`, `FINNHUB_API_KEY`, `SEC_API_KEY` y loguea WARNING por cada una ausente o vacía
  - [x] 2.2 Registrar `validate_env()` en el evento `startup` de `backend/main.py`

- [x] 3. Backend: Endpoint GET /api/v1/market/screener
  - [x] 3.1 Agregar endpoint `GET /screener` en `backend/api/routers/market.py` que llama a `FinnhubClient.get_quote()` para una lista de tickers default usando `asyncio.gather` con `httpx.AsyncClient`
  - [x] 3.2 Aplicar `handle_httpx_error` en el endpoint `/screener` para mapear excepciones a 502/503/504/500
  - [x] 3.3 Retornar `List[ScreenerItem]` con los campos requeridos; campos opcionales (`pe_ratio`, `eps`, `dividend_yield`, `beta`) pueden ser `null` si no están disponibles

- [x] 4. Backend: Endpoint GET /api/v1/market/quotes
  - [x] 4.1 Agregar endpoint `GET /quotes` en `backend/api/routers/market.py` que acepta query param `tickers` (string separado por comas)
  - [x] 4.2 Validar que `tickers` no esté vacío (→ 422) y que la lista no supere 50 elementos (→ 400)
  - [x] 4.3 Implementar llamadas concurrentes con `asyncio.gather`; si un ticker individual falla, incluirlo con `{"error": "not_found"}` sin fallar toda la petición
  - [x] 4.4 Aplicar `handle_httpx_error` para errores globales del endpoint

- [x] 5. Backend: CORS y Health endpoint
  - [x] 5.1 Modificar `backend/main.py` para leer `ALLOWED_ORIGINS` desde `.env`; si no está definida usar `["http://localhost:3000"]`; filtrar URLs con formato inválido y loguear WARNING por cada una omitida
  - [x] 5.2 Actualizar el endpoint `GET /health` para incluir campo `env_status: dict[str, bool]` con el estado de cada variable requerida (sin exponer los valores)

- [x] 6. Frontend: ApiClient centralizado
  - [x] 6.1 Crear `frontend/src/lib/apiClient.ts` con clase `ApiClient` que implementa `get<T>(endpoint, options?)` con timeout de 10s via `AbortController`, lanza `ApiError` tipado (`{status, message, endpoint}`) para cualquier respuesta con status >= 400 o error de red

- [x] 7. Frontend: Toast system global
  - [x] 7.1 Crear `frontend/src/context/ToastContext.tsx` con `ToastProvider`, hook `useToast()`, y estado de toasts con auto-dismiss a los 5 segundos
  - [x] 7.2 Crear componente `ToastContainer` que renderiza los toasts activos con estilos diferenciados por tipo (`error`, `warning`, `info`, `success`)
  - [x] 7.3 Agregar `ToastProvider` y `ToastContainer` al layout raíz de la app (`frontend/src/app/layout.tsx`)

- [x] 8. Frontend: Tipos compartidos
  - [x] 8.1 Crear `frontend/src/types/market.ts` con interfaces `ScreenerItem`, `QuoteData`, `QuoteErrorEntry`, `QuotesResponse`, `ApiError`

- [x] 9. Frontend: Refactor Screener.tsx
  - [x] 9.1 Eliminar `MOCK_RESULTS` y reemplazar con estado `data: ScreenerItem[]`, `loading: boolean`, `error: string | null`
  - [x] 9.2 Agregar `useEffect` que llama a `apiClient.get<ScreenerItem[]>("/market/screener")` al montar; en error, llamar a `showToast("error", ...)` y mantener `lastData`
  - [x] 9.3 Renderizar skeleton de tabla (filas con `animate-pulse`) mientras `loading === true`
  - [x] 9.4 Adaptar la lógica de filtrado para operar sobre `data` en lugar de `MOCK_RESULTS`

- [x] 10. Frontend: Refactor Watchlist.tsx
  - [x] 10.1 Eliminar `MOCK_PRICES` y `DEFAULT_WATCHLIST` con precios hardcodeados
  - [x] 10.2 Modificar `addTicker` para llamar a `apiClient.get<QuotesResponse>("/market/quotes?tickers=<t>")` antes de persistir; si la respuesta contiene `{"error": "not_found"}`, mostrar toast y no persistir
  - [x] 10.3 Al montar el componente, si hay tickers en localStorage, llamar a `apiClient.get<QuotesResponse>("/market/quotes?tickers=<lista>")` para obtener precios actualizados; mostrar loading state por fila mientras carga
  - [x] 10.4 Manejar errores HTTP del endpoint con `showToast("warning", "N/A para ticker: <t>")` y mostrar "N/A" en los campos de precio/cambio del ticker afectado

- [x] 11. Frontend: Refactor Dashboard.tsx
  - [x] 11.1 Reemplazar los dos `console.error` en los `useEffect` de `fetchArgData` y `fetchMarketData` por llamadas a `showToast("warning", ...)`
  - [x] 11.2 Si `/argentina/metrics` falla, mostrar "—" en todos los campos del card "Argentina Macro" (Merval, Inflación Mensual, Reservas BCRA)
  - [x] 11.3 Si `/market-data/overview` falla, mostrar "—" en los valores de los índices de mercado (S&P 500, Nasdaq)

- [x] 12. Tests: Backend
  - [x] 12.1 Crear `backend/tests/test_error_handler.py` con unit tests para cada tipo de excepción → código HTTP esperado
  - [x] 12.2 Crear `backend/tests/test_market_router.py` con tests de integración para `/screener` y `/quotes` usando `TestClient` y mocks de `httpx`
  - [x] 12.3 Crear `backend/tests/test_env_validator.py` con tests para combinaciones de variables presentes/ausentes
  - [x] 12.4 Crear `backend/tests/test_health.py` verificando que `env_status` contiene booleanos y no valores de claves
  - [x] 12.5 Escribir property test con `hypothesis` para Property 12 (fallo parcial de tickers no falla toda la petición) — `# Feature: mango-plus-enterprise-upgrade, Property 12`
  - [x] 12.6 Escribir property test con `hypothesis` para Property 13 (lista > 50 tickers → 400) — `# Feature: mango-plus-enterprise-upgrade, Property 13`
  - [x] 12.7 Escribir property test con `hypothesis` para Property 6 (mapeo de excepciones httpx → códigos HTTP) — `# Feature: mango-plus-enterprise-upgrade, Property 6`

- [x] 13. Tests: Frontend
  - [x] 13.1 Crear `frontend/src/__tests__/apiClient.test.ts` con unit tests para respuestas 200, 400, 500, timeout, y error de red
  - [x] 13.2 Crear `frontend/src/__tests__/ToastContext.test.tsx` verificando aparición y auto-dismiss a los 5 segundos
  - [x] 13.3 Crear `frontend/src/__tests__/Screener.test.tsx` verificando loading state, datos renderizados, y comportamiento en error (datos previos mantenidos)
  - [x] 13.4 Crear `frontend/src/__tests__/Watchlist.test.tsx` verificando que ticker inválido no persiste en localStorage
  - [x] 13.5 Crear `frontend/src/__tests__/Dashboard.test.tsx` verificando que campos muestran "—" cuando los endpoints fallan
  - [x] 13.6 Escribir property test con `fast-check` para Property 16 (ApiClient lanza ApiError tipado para cualquier status >= 400) — `# Feature: mango-plus-enterprise-upgrade, Property 16`
  - [x] 13.7 Escribir property test con `fast-check` para Property 20 (CORS filtra URLs inválidas) — `# Feature: mango-plus-enterprise-upgrade, Property 20`
