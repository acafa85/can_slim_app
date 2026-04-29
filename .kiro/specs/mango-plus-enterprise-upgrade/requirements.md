# Requirements Document — Mango+ Enterprise Upgrade

## Introduction

Mango+ es una terminal financiera SaaS construida sobre Next.js (frontend) y FastAPI (backend).
El objetivo de este upgrade es elevar la calidad del sistema a nivel enterprise en cuatro fases:
auditoría de conexiones y wiring, persistencia de datos en base de datos relacional, optimización
cuantitativa con caché, y hardening de UI. Este documento cubre la **Fase 1: Auditoría de
Conexiones y Wiring**.

El sistema actual presenta las siguientes deficiencias identificadas en la auditoría inicial:
- `Screener.tsx` y `Watchlist.tsx` operan 100% con datos mock (`MOCK_RESULTS`, `MOCK_PRICES`),
  sin ninguna llamada al backend de FastAPI.
- `Dashboard.tsx` (Portfolio) persiste en `localStorage` y calcula Unrealised P/L con un
  hardcode de `totalValue * 0.12` en lugar de datos reales.
- `Dashboard.tsx` llama a `/api/v1/argentina/metrics` y `/api/v1/market-data/overview` pero
  no maneja errores de forma visible al usuario (solo `console.error`).
- Los routers de FastAPI (`analysis.py`, `argentina.py`, `market.py`) capturan excepciones
  genéricas y las re-lanzan como HTTP 500, sin distinguir errores de cliente (400) vs servidor (500).
- `ALPHA_VANTAGE_API_KEY` se lee en `market_data.py` con `os.getenv` en tiempo de módulo,
  sin validación de presencia al arrancar el servidor.
- `allow_origins=["*"]` en CORS es inseguro para producción.

---

## Glossary

- **API_Client**: Módulo de Next.js responsable de todas las llamadas HTTP al Backend.
- **Backend**: Servidor FastAPI corriendo en `http://localhost:8000`.
- **External_API**: Proveedor financiero externo (Alpha Vantage, Finnhub, SEC-API, DolarAPI, yfinance).
- **Screener**: Componente `Screener.tsx` que lista y filtra activos financieros.
- **Watchlist**: Componente `Watchlist.tsx` que gestiona la lista de seguimiento del usuario.
- **Portfolio_Dashboard**: Componente `Dashboard.tsx` que muestra el portfolio del usuario.
- **Router**: Módulo de FastAPI que agrupa endpoints bajo un prefijo de ruta.
- **Toast**: Notificación visual no bloqueante mostrada en la UI al usuario.
- **Env_Validator**: Módulo de FastAPI que verifica la presencia de variables de entorno requeridas al inicio.
- **Error_Handler**: Middleware o función de FastAPI que normaliza las respuestas de error HTTP.
- **Loading_State**: Estado visual de carga (skeleton o spinner) mostrado mientras se espera una respuesta asíncrona.

---

## Requirements

### Requirement 1: Conexión del Screener al Backend

**User Story:** Como trader, quiero que el Screener muestre datos reales de mercado obtenidos
del backend, para tomar decisiones basadas en precios y métricas actualizadas.

#### Acceptance Criteria

1. WHEN el usuario abre la vista Screener, THE Screener SHALL realizar una llamada HTTP GET
   al endpoint `/api/v1/market/screener` del Backend para obtener la lista de activos.
2. WHILE la respuesta del Backend está pendiente, THE Screener SHALL mostrar un Loading_State
   (skeleton de tabla) en lugar de datos vacíos o mock.
3. IF el Backend responde con un código HTTP 4xx o 5xx, THEN THE Screener SHALL mostrar un
   Toast de error con el mensaje recibido del Backend y mantener visible la última lista cargada
   exitosamente (o un estado vacío si es la primera carga).
4. IF el Backend no responde en 10 segundos, THEN THE API_Client SHALL cancelar la petición
   y THE Screener SHALL mostrar un Toast indicando "Tiempo de espera agotado. Reintentando...".
5. WHEN el usuario aplica un filtro de sector o búsqueda por ticker, THE Screener SHALL
   filtrar los datos ya cargados en memoria sin realizar una nueva llamada al Backend.
6. THE Screener SHALL eliminar todos los datos definidos en `MOCK_RESULTS` y operar
   exclusivamente con datos provenientes del Backend.

---

### Requirement 2: Endpoint de Screener en FastAPI

**User Story:** Como desarrollador, quiero un endpoint dedicado en FastAPI que sirva datos
de activos para el Screener, para desacoplar la lógica de datos de la UI.

#### Acceptance Criteria

1. THE Backend SHALL exponer el endpoint `GET /api/v1/market/screener` que retorna una lista
   de activos con los campos: `ticker`, `name`, `sector`, `market_cap`, `price`, `change_percent`,
   `pe_ratio`, `eps`, `dividend_yield`, `beta`.
2. WHEN el endpoint `/api/v1/market/screener` es invocado, THE Router SHALL obtener los datos
   de cotización usando las claves definidas en el archivo `.env` del proyecto
   (`ALPHA_VANTAGE_API_KEY`, `FINNHUB_API_KEY`).
3. IF la External_API retorna un error o no está disponible, THEN THE Router SHALL retornar
   HTTP 502 con un cuerpo JSON `{"detail": "External API unavailable: <nombre_api>"}`.
4. IF la variable de entorno `ALPHA_VANTAGE_API_KEY` está vacía o ausente al momento de
   procesar la solicitud, THEN THE Router SHALL retornar HTTP 503 con el mensaje
   `{"detail": "ALPHA_VANTAGE_API_KEY not configured"}`.
5. THE Backend SHALL retornar los datos del Screener en un máximo de 15 segundos; IF el
   tiempo es superado, THEN THE Router SHALL retornar HTTP 504 con
   `{"detail": "Upstream timeout"}`.

---

### Requirement 3: Conexión de la Watchlist al Backend

**User Story:** Como inversor, quiero que los precios y métricas de mi Watchlist se obtengan
del backend en tiempo real, para ver datos actualizados sin depender de valores hardcodeados.

#### Acceptance Criteria

1. WHEN el usuario abre la vista Watchlist, THE Watchlist SHALL realizar una llamada HTTP GET
   al endpoint `/api/v1/market/quotes?tickers=<lista>` del Backend para obtener precios
   actualizados de los tickers almacenados en `localStorage`.
2. WHILE la respuesta del Backend está pendiente, THE Watchlist SHALL mostrar un Loading_State
   por cada fila de la tabla cuyo precio aún no ha sido cargado.
3. IF el Backend responde con un código HTTP 4xx o 5xx para un ticker específico, THEN THE
   Watchlist SHALL mostrar "N/A" en los campos de precio y cambio de ese ticker, y mostrar
   un Toast de advertencia indicando qué ticker falló.
4. THE Watchlist SHALL eliminar el objeto `MOCK_PRICES` y obtener precios exclusivamente
   del Backend para tickers no presentes en caché local.
5. WHEN el usuario agrega un nuevo ticker a la Watchlist, THE Watchlist SHALL inmediatamente
   llamar al endpoint `/api/v1/market/quotes?tickers=<nuevo_ticker>` para obtener su precio
   antes de persistir en `localStorage`.
6. IF el ticker ingresado por el usuario no existe en la External_API, THEN THE Watchlist
   SHALL mostrar un Toast de error "Ticker no encontrado: <ticker>" y no agregar el item
   a la lista.

---

### Requirement 4: Endpoint de Cotizaciones en FastAPI

**User Story:** Como desarrollador, quiero un endpoint de cotizaciones en FastAPI que acepte
múltiples tickers, para servir precios actualizados a Watchlist y Screener de forma eficiente.

#### Acceptance Criteria

1. THE Backend SHALL exponer el endpoint `GET /api/v1/market/quotes` que acepta el parámetro
   de query `tickers` (lista separada por comas) y retorna un objeto JSON con cada ticker
   como clave y sus métricas como valor.
2. WHEN el endpoint `/api/v1/market/quotes` recibe una lista de tickers, THE Router SHALL
   realizar las llamadas a la External_API de forma concurrente usando `asyncio.gather`.
3. IF un ticker individual falla en la External_API, THEN THE Router SHALL incluir ese ticker
   en la respuesta con `{"error": "not_found"}` sin fallar toda la petición.
4. IF el parámetro `tickers` está vacío o ausente, THEN THE Router SHALL retornar HTTP 422
   con `{"detail": "El parámetro 'tickers' es requerido"}`.
5. THE Backend SHALL validar que la lista de tickers no supere 50 elementos; IF se supera,
   THEN THE Router SHALL retornar HTTP 400 con `{"detail": "Máximo 50 tickers por solicitud"}`.

---

### Requirement 5: Manejo de Errores Profesional en el Backend

**User Story:** Como desarrollador, quiero que el backend distinga y comunique correctamente
los tipos de error, para que el frontend pueda reaccionar de forma apropiada a cada situación.

#### Acceptance Criteria

1. THE Error_Handler SHALL diferenciar entre errores de validación de entrada (HTTP 400/422),
   errores de configuración del servidor (HTTP 503), errores de External_API (HTTP 502), y
   errores internos inesperados (HTTP 500).
2. WHEN un Router captura una excepción de tipo `httpx.TimeoutException`, THE Error_Handler
   SHALL retornar HTTP 504 con `{"detail": "External API timeout"}`.
3. WHEN un Router captura una excepción de tipo `httpx.HTTPStatusError` con status >= 400
   de una External_API, THE Error_Handler SHALL retornar HTTP 502 con
   `{"detail": "External API error: <status_code>"}`.
4. WHEN un Router captura cualquier excepción no clasificada, THE Error_Handler SHALL
   registrar el stack trace completo en el logger de FastAPI y retornar HTTP 500 con
   `{"detail": "Internal server error"}` sin exponer detalles internos al cliente.
5. THE Backend SHALL usar el módulo `logging` de Python (no `print`) para todos los mensajes
   de diagnóstico, con nivel `ERROR` para excepciones y `INFO` para eventos normales.

---

### Requirement 6: Validación de Variables de Entorno al Inicio

**User Story:** Como operador del sistema, quiero que el servidor FastAPI valide las variables
de entorno requeridas al arrancar, para detectar configuraciones incorrectas antes de recibir
tráfico real.

#### Acceptance Criteria

1. WHEN el servidor FastAPI inicia, THE Env_Validator SHALL verificar la presencia de las
   variables: `ALPHA_VANTAGE_API_KEY`, `FINNHUB_API_KEY`, `SEC_API_KEY`.
2. IF alguna de las variables requeridas está ausente o vacía al inicio, THEN THE Env_Validator
   SHALL registrar un mensaje de advertencia `WARNING: <VAR_NAME> is not set. Some features
   will be degraded.` usando el logger de FastAPI.
3. THE Env_Validator SHALL completar la validación sin detener el arranque del servidor,
   permitiendo que el sistema opere en modo degradado para las funcionalidades que no
   requieran las claves faltantes.
4. WHEN el endpoint `/health` es consultado, THE Backend SHALL incluir en la respuesta un
   campo `env_status` con el estado de cada variable requerida (presente/ausente) sin
   exponer los valores de las claves.

---

### Requirement 7: Manejo de Errores Visible en el Frontend

**User Story:** Como usuario de la terminal, quiero ver notificaciones claras cuando algo
falla, para entender qué ocurrió y no confundirme con pantallas vacías o datos desactualizados.

#### Acceptance Criteria

1. THE API_Client SHALL implementar un interceptor de respuestas HTTP que capture todos los
   errores de red y HTTP antes de que lleguen a los componentes de React.
2. WHEN el API_Client recibe una respuesta con código HTTP >= 400, THE API_Client SHALL
   lanzar un error tipado con los campos `status`, `message` y `endpoint`.
3. WHEN un componente React recibe un error tipado del API_Client, THE componente SHALL
   mostrar un Toast con el mensaje de error durante 5 segundos sin bloquear la interacción
   del usuario con el resto de la UI.
4. THE Portfolio_Dashboard SHALL reemplazar todos los `console.error` existentes por llamadas
   al sistema de Toast para errores visibles al usuario.
5. IF la llamada a `/api/v1/argentina/metrics` falla, THEN THE Portfolio_Dashboard SHALL
   mostrar "—" en todos los campos del card "Argentina Macro" y un Toast de advertencia,
   en lugar de dejar los campos en estado de carga indefinida.
6. IF la llamada a `/api/v1/market-data/overview` falla, THEN THE Portfolio_Dashboard SHALL
   mostrar "—" en los índices de mercado y un Toast de advertencia.

---

### Requirement 8: Seguridad de CORS en Producción

**User Story:** Como operador del sistema, quiero que la configuración de CORS del backend
restrinja los orígenes permitidos, para prevenir accesos no autorizados desde dominios externos.

#### Acceptance Criteria

1. THE Backend SHALL leer la lista de orígenes CORS permitidos desde la variable de entorno
   `ALLOWED_ORIGINS` en lugar de usar el valor hardcodeado `"*"`.
2. WHERE la variable `ALLOWED_ORIGINS` no está definida, THE Backend SHALL usar
   `["http://localhost:3000"]` como valor por defecto para entornos de desarrollo.
3. THE Backend SHALL validar que cada origen en `ALLOWED_ORIGINS` tenga formato de URL válido
   al momento de iniciar el servidor; IF un origen tiene formato inválido, THEN THE
   Env_Validator SHALL registrar una advertencia y omitir ese origen de la lista.
