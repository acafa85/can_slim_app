# Requirements Document — Mango+ Unified Data & Backtesting

## Introducción

Mango+ es una terminal financiera construida sobre Next.js (frontend) y FastAPI (backend).
Este documento define los requisitos para implementar un sistema unificado de datos de mercado
y un motor de backtesting integrado. El feature abarca cuatro pilares:

1. **DataCore Unificado**: Módulo central que gestiona dos canales de Tiingo (REST para datos
   históricos y WebSocket IEX para feed en vivo), exponiendo datos normalizados al resto del
   sistema.
2. **Fallback Macro**: Adaptador secundario basado en `pandas-datareader` para datos
   macroeconómicos (FRED) o activos sin cobertura en Tiingo.
3. **Motor de Backtesting (LEAN)**: Integración con el motor de simulación LEAN de
   QuantConnect, ejecutado en un proceso Worker separado para no degradar la API.
4. **Interfaz de Backtesting**: Nueva sección en el frontend con dashboard de simulación,
   gráfico de equity curve vs benchmark, y panel de métricas cuantitativas.

Reglas de oro del sistema:
- Cero latencia innecesaria: optimizar cada loop de datos.
- Resiliencia: reconexión automática de WebSocket con backoff exponencial.
- Tipado estricto: Python Type Hints en todo el backend.

---

## Glosario

- **DataCore**: Módulo de FastAPI (`backend/api/services/data_core.py`) que centraliza el acceso a datos de mercado históricos y en vivo.
- **Canal_REST**: Componente de DataCore que usa `TiingoClient` con sesión persistente (Keep-Alive) para obtener datos históricos vía HTTP.
- **Canal_WebSocket**: Componente de DataCore que usa `TiingoWebsocketClient` suscrito al endpoint IEX para recibir ticks en tiempo real.
- **Adaptador_Macro**: Módulo secundario (`backend/api/services/macro_adapter.py`) que usa `pandas-datareader` para obtener datos de FRED u otros proveedores cuando Tiingo no tiene cobertura.
- **DataFrame_Normalizado**: Estructura `pandas.DataFrame` con columnas estándar: `date`, `open`, `high`, `low`, `close`, `volume`, `adjClose`.
- **LeanDataBridge**: Módulo (`backend/api/services/lean_bridge.py`) que convierte datos de DataCore al formato requerido por LEAN.
- **Motor_LEAN**: Motor de simulación de backtesting de QuantConnect (LEAN) ejecutado como proceso separado.
- **Worker_Backtesting**: Proceso independiente (subprocess o thread pool) que ejecuta simulaciones LEAN sin bloquear el event loop de FastAPI.
- **Equity_Curve**: Serie temporal del valor del portfolio durante una simulación de backtesting.
- **Benchmark**: Activo de referencia (por defecto SPY) contra el cual se compara la Equity_Curve.
- **Panel_Métricas**: Componente del frontend que muestra Sharpe Ratio, Sortino Ratio, Max Drawdown y Win Rate.
- **Dashboard_Backtesting**: Componente de Next.js (`frontend/src/components/BacktestingDashboard.tsx`) que contiene el formulario de simulación, el gráfico de equity y el panel de métricas.
- **Sidebar**: Barra lateral de navegación del frontend definida en `LayoutContent.tsx`.
- **Toast**: Notificación visual no bloqueante mostrada en la UI al usuario.
- **API_Client**: Módulo de Next.js (`frontend/src/lib/apiClient.ts`) responsable de todas las llamadas HTTP al Backend.
- **Backend**: Servidor FastAPI corriendo en `http://localhost:8000`.

---

## Requirements

### Requirement 1: Canal REST de Datos Históricos (DataCore)

**User Story:** Como desarrollador del backend, quiero un canal REST centralizado que obtenga datos históricos de Tiingo con sesión persistente y llamadas batch, para maximizar el rendimiento y reducir conexiones redundantes.

#### Acceptance Criteria

1. THE DataCore SHALL inicializar un `TiingoClient` con sesión HTTP persistente (Keep-Alive) al arrancar el servidor FastAPI, reutilizando la misma sesión para todas las llamadas REST subsiguientes.
2. WHEN el DataCore recibe una solicitud de datos históricos para múltiples tickers, THE Canal_REST SHALL agrupar los tickers en llamadas batch de hasta 20 tickers por solicitud, respetando el límite configurado en `TIINGO_BULK_MAX_TICKERS`.
3. THE Canal_REST SHALL solicitar datos a Tiingo con el parámetro `fmt='object'` para obtener respuestas optimizadas en memoria que se conviertan directamente a DataFrame_Normalizado.
4. WHEN el Canal_REST recibe datos de Tiingo, THE DataCore SHALL retornar un DataFrame_Normalizado con las columnas: `date`, `open`, `high`, `low`, `close`, `volume`, `adjClose`.
5. IF la API de Tiingo retorna un error HTTP o no responde en 30 segundos, THEN THE Canal_REST SHALL registrar el error con nivel `ERROR` en el logger y lanzar una excepción tipada `TiingoAPIError` con el código de estado y mensaje descriptivo.
6. IF la variable de entorno `TIINGO_API` está vacía o ausente, THEN THE DataCore SHALL registrar un `WARNING` al inicio y deshabilitar el Canal_REST, delegando todas las solicitudes al Adaptador_Macro.

---

### Requirement 2: Canal WebSocket IEX para Feed en Vivo (DataCore)

**User Story:** Como trader, quiero recibir actualizaciones de precios en tiempo real desde Tiingo IEX a través de WebSocket, para ver movimientos de mercado sin necesidad de refrescar la página.

#### Acceptance Criteria

1. WHEN un cliente del frontend abre una conexión WebSocket al endpoint `/api/v1/ws/live-prices`, THE DataCore SHALL suscribirse al endpoint IEX de Tiingo usando `TiingoWebsocketClient` para los tickers solicitados.
2. WHEN el Canal_WebSocket recibe un tick de Tiingo IEX, THE DataCore SHALL reenviar el tick al frontend a través de la conexión WebSocket de FastAPI con un payload JSON que contenga: `ticker`, `price`, `timestamp`, `volume`.
3. WHILE la conexión WebSocket con Tiingo IEX está activa, THE Canal_WebSocket SHALL procesar cada tick recibido en menos de 50 milisegundos antes de reenviarlo al frontend.
4. IF la conexión WebSocket con Tiingo IEX se interrumpe, THEN THE Canal_WebSocket SHALL intentar reconexión automática usando backoff exponencial con base de 1 segundo, máximo de 60 segundos, y un máximo de 10 reintentos antes de notificar al frontend con un mensaje de tipo `{"type": "error", "message": "Connection lost"}`.
5. WHEN el cliente del frontend cierra la conexión WebSocket, THE DataCore SHALL desuscribirse de los tickers correspondientes en Tiingo IEX y liberar los recursos asociados a esa conexión.
6. IF múltiples clientes del frontend solicitan el mismo ticker, THEN THE DataCore SHALL mantener una única suscripción a Tiingo IEX para ese ticker y distribuir los ticks a todos los clientes conectados (fan-out).

---

### Requirement 3: Adaptador de Datos Macro (Fallback)

**User Story:** Como analista, quiero acceder a datos macroeconómicos de FRED y a activos sin cobertura en Tiingo, para complementar mis análisis con indicadores económicos globales.

#### Acceptance Criteria

1. THE Adaptador_Macro SHALL usar `pandas-datareader` para obtener datos de la fuente FRED cuando el DataCore recibe una solicitud de un indicador macroeconómico (identificado por prefijo `FRED:` en el símbolo).
2. WHEN Tiingo no tiene cobertura para un ticker solicitado (respuesta HTTP 404), THE DataCore SHALL delegar automáticamente la solicitud al Adaptador_Macro como fuente secundaria.
3. THE Adaptador_Macro SHALL normalizar la salida de `pandas-datareader` al mismo formato DataFrame_Normalizado que usa el Canal_REST, mapeando las columnas del proveedor original a: `date`, `open`, `high`, `low`, `close`, `volume`, `adjClose`.
4. IF el Adaptador_Macro no puede obtener datos del proveedor secundario, THEN THE Adaptador_Macro SHALL retornar un error tipado `DataNotAvailableError` con el nombre del ticker y el proveedor consultado.
5. FOR ALL DataFrame_Normalizado producidos por el Adaptador_Macro, parsear y luego serializar a JSON y luego parsear nuevamente SHALL producir un DataFrame equivalente al original (propiedad round-trip).

---

### Requirement 4: Endpoint REST de Datos Históricos Unificados

**User Story:** Como desarrollador del frontend, quiero un único endpoint REST que me devuelva datos históricos normalizados sin importar la fuente, para simplificar la lógica del cliente.

#### Acceptance Criteria

1. THE Backend SHALL exponer el endpoint `GET /api/v1/data/historical` que acepta los parámetros: `tickers` (lista separada por comas), `start_date` (formato ISO 8601), `end_date` (formato ISO 8601), y `frequency` (valores: `daily`, `weekly`, `monthly`).
2. WHEN el endpoint recibe una solicitud válida, THE DataCore SHALL intentar obtener los datos del Canal_REST primero; IF Tiingo no tiene cobertura para un ticker, THEN THE DataCore SHALL delegar al Adaptador_Macro de forma transparente.
3. THE Backend SHALL retornar los datos en formato JSON con la estructura: `{"data": {"<ticker>": [{"date": "...", "open": ..., "high": ..., "low": ..., "close": ..., "volume": ..., "adjClose": ...}]}, "source": {"<ticker>": "tiingo"|"fred"|"pandas-datareader"}}`.
4. IF el parámetro `tickers` está vacío o ausente, THEN THE Backend SHALL retornar HTTP 422 con `{"detail": "El parámetro 'tickers' es requerido"}`.
5. IF el parámetro `start_date` o `end_date` tiene formato inválido, THEN THE Backend SHALL retornar HTTP 422 con `{"detail": "Formato de fecha inválido. Use ISO 8601 (YYYY-MM-DD)"}`.
6. THE Backend SHALL responder al endpoint de datos históricos en un máximo de 15 segundos; IF el tiempo es superado, THEN THE Backend SHALL retornar HTTP 504 con `{"detail": "Upstream timeout"}`.

---

### Requirement 5: Puente de Datos para LEAN (LeanDataBridge)

**User Story:** Como desarrollador del motor de backtesting, quiero un puente que convierta los datos normalizados de DataCore al formato que LEAN requiere, para alimentar simulaciones sin transformaciones manuales.

#### Acceptance Criteria

1. THE LeanDataBridge SHALL convertir un DataFrame_Normalizado a archivos CSV en el formato de datos de LEAN: columnas `Date,Open,High,Low,Close,Volume` con fecha en formato `yyyyMMdd HH:mm`.
2. WHEN el LeanDataBridge recibe datos para un ticker, THE LeanDataBridge SHALL escribir los archivos en el directorio temporal de trabajo del Worker_Backtesting siguiendo la convención de rutas de LEAN: `<base_dir>/equity/usa/daily/<ticker>.csv`.
3. THE LeanDataBridge SHALL validar que el DataFrame_Normalizado contenga al menos 30 filas de datos antes de generar el archivo para LEAN; IF el DataFrame tiene menos de 30 filas, THEN THE LeanDataBridge SHALL retornar un error `InsufficientDataError` con el ticker y la cantidad de filas disponibles.
4. FOR ALL DataFrame_Normalizado válidos, convertir a formato LEAN y luego parsear el CSV resultante de vuelta a DataFrame SHALL producir valores numéricos equivalentes al original con tolerancia de 0.0001 (propiedad round-trip).

---

### Requirement 6: Ejecución de Backtesting en Worker Separado

**User Story:** Como usuario de la terminal, quiero que las simulaciones de backtesting se ejecuten sin degradar el rendimiento de la API principal, para seguir consultando datos de mercado mientras corro simulaciones.

#### Acceptance Criteria

1. WHEN el usuario solicita una simulación de backtesting, THE Backend SHALL ejecutar el Motor_LEAN en un Worker_Backtesting separado (subprocess) que no comparta el event loop de FastAPI.
2. THE Backend SHALL exponer el endpoint `POST /api/v1/backtesting/run` que acepta un cuerpo JSON con: `tickers` (lista de strings), `start_date` (ISO 8601), `end_date` (ISO 8601), `initial_capital` (número positivo), y `benchmark` (string, por defecto `"SPY"`).
3. WHEN el endpoint de backtesting recibe una solicitud válida, THE Backend SHALL retornar inmediatamente HTTP 202 con `{"job_id": "<uuid>", "status": "queued"}` y procesar la simulación de forma asíncrona en el Worker_Backtesting.
4. THE Backend SHALL exponer el endpoint `GET /api/v1/backtesting/status/{job_id}` que retorna el estado actual de la simulación: `queued`, `running`, `completed`, o `failed`.
5. IF el Worker_Backtesting no completa la simulación en 300 segundos, THEN THE Backend SHALL terminar el proceso Worker, marcar el job como `failed`, y registrar el timeout con nivel `ERROR` en el logger.
6. IF el parámetro `initial_capital` es menor o igual a cero, THEN THE Backend SHALL retornar HTTP 422 con `{"detail": "El capital inicial debe ser un número positivo"}`.
7. IF el parámetro `tickers` contiene más de 10 elementos, THEN THE Backend SHALL retornar HTTP 400 con `{"detail": "Máximo 10 tickers por simulación"}`.

---

### Requirement 7: Resultados de Backtesting y Métricas

**User Story:** Como trader, quiero obtener los resultados detallados de una simulación de backtesting incluyendo equity curve y métricas cuantitativas, para evaluar la viabilidad de mi estrategia.

#### Acceptance Criteria

1. WHEN una simulación de backtesting se completa exitosamente, THE Backend SHALL almacenar los resultados y exponerlos en el endpoint `GET /api/v1/backtesting/results/{job_id}`.
2. THE Backend SHALL retornar los resultados con la estructura: `{"job_id": "...", "status": "completed", "equity_curve": [{"date": "...", "value": ...}], "benchmark_curve": [{"date": "...", "value": ...}], "metrics": {"sharpe_ratio": ..., "sortino_ratio": ..., "max_drawdown": ..., "win_rate": ...}, "summary": {"initial_capital": ..., "final_value": ..., "total_return": ..., "total_trades": ...}}`.
3. THE Backend SHALL calcular el Sharpe Ratio usando la fórmula: `(retorno_anualizado - tasa_libre_riesgo) / volatilidad_anualizada`, con tasa libre de riesgo configurable vía variable de entorno `RISK_FREE_RATE` (por defecto 0.04).
4. THE Backend SHALL calcular el Sortino Ratio usando solo la desviación de retornos negativos (downside deviation) en el denominador.
5. THE Backend SHALL calcular el Max Drawdown como el porcentaje de caída máxima desde un pico hasta un valle en la Equity_Curve.
6. THE Backend SHALL calcular el Win Rate como el porcentaje de operaciones con retorno positivo sobre el total de operaciones ejecutadas.
7. IF el `job_id` solicitado no existe, THEN THE Backend SHALL retornar HTTP 404 con `{"detail": "Simulación no encontrada"}`.
8. IF la simulación tiene estado `failed`, THEN THE Backend SHALL retornar HTTP 200 con `{"job_id": "...", "status": "failed", "error": "<descripción del error>"}`.

---

### Requirement 8: Sección de Backtesting en el Sidebar del Frontend

**User Story:** Como usuario de Mango+, quiero acceder a la sección de Backtesting desde la barra lateral de navegación, para encontrar la funcionalidad de simulación de forma intuitiva.

#### Acceptance Criteria

1. THE Sidebar SHALL incluir un nuevo item de navegación "Backtesting" con un ícono de laboratorio (FlaskConical de lucide-react) en el grupo de herramientas de análisis.
2. WHEN el usuario hace clic en el item "Backtesting" del Sidebar, THE Sidebar SHALL activar la vista `backtesting` en el ViewContext y renderizar el Dashboard_Backtesting.
3. THE ViewContext SHALL incluir `"backtesting"` como valor válido en el tipo `View` para soportar la nueva sección.
4. WHILE la vista activa es `backtesting`, THE Sidebar SHALL resaltar visualmente el item "Backtesting" con el mismo estilo de selección usado por los demás items del Sidebar.

---

### Requirement 9: Dashboard de Simulación de Backtesting

**User Story:** Como trader, quiero un formulario donde pueda configurar los parámetros de mi simulación (tickers, fechas, capital), para ejecutar backtests personalizados.

#### Acceptance Criteria

1. THE Dashboard_Backtesting SHALL mostrar un formulario con los campos: campo de texto para tickers (separados por coma), selector de fecha de inicio, selector de fecha de fin, campo numérico para capital inicial (por defecto 100000), y campo de texto para benchmark (por defecto "SPY").
2. WHEN el usuario completa el formulario y presiona "Ejecutar Simulación", THE Dashboard_Backtesting SHALL enviar una solicitud POST al endpoint `/api/v1/backtesting/run` con los parámetros del formulario.
3. WHILE la simulación está en estado `queued` o `running`, THE Dashboard_Backtesting SHALL mostrar un indicador de progreso y consultar el endpoint `/api/v1/backtesting/status/{job_id}` cada 3 segundos mediante polling.
4. IF el campo de tickers está vacío al momento de enviar el formulario, THEN THE Dashboard_Backtesting SHALL mostrar un mensaje de validación "Ingrese al menos un ticker" sin realizar la llamada al Backend.
5. IF el capital inicial ingresado es menor o igual a cero, THEN THE Dashboard_Backtesting SHALL mostrar un mensaje de validación "El capital inicial debe ser mayor a cero" sin realizar la llamada al Backend.
6. IF el Backend retorna un error HTTP al ejecutar la simulación, THEN THE Dashboard_Backtesting SHALL mostrar un Toast con el mensaje de error recibido del Backend.

---

### Requirement 10: Gráfico de Equity Curve vs Benchmark

**User Story:** Como trader, quiero visualizar la curva de equity de mi simulación comparada con el benchmark SPY, para evaluar gráficamente el rendimiento de mi estrategia.

#### Acceptance Criteria

1. WHEN la simulación se completa exitosamente, THE Dashboard_Backtesting SHALL renderizar un gráfico de líneas usando `recharts` con dos series: la Equity_Curve del portfolio y la curva del Benchmark, ambas normalizadas al capital inicial.
2. THE Dashboard_Backtesting SHALL mostrar el eje X con fechas formateadas y el eje Y con valores monetarios, incluyendo tooltip interactivo que muestre fecha, valor del portfolio y valor del benchmark al pasar el cursor.
3. THE Dashboard_Backtesting SHALL diferenciar visualmente las dos curvas usando colores distintos (verde para equity, gris para benchmark) con una leyenda visible.
4. IF los datos de la Equity_Curve están vacíos, THEN THE Dashboard_Backtesting SHALL mostrar un mensaje "Sin datos de simulación disponibles" en lugar del gráfico.

---

### Requirement 11: Panel de Métricas Cuantitativas

**User Story:** Como trader, quiero ver las métricas clave de mi simulación (Sharpe, Sortino, Drawdown, Win Rate) en un panel claro, para evaluar numéricamente la calidad de mi estrategia.

#### Acceptance Criteria

1. WHEN la simulación se completa exitosamente, THE Dashboard_Backtesting SHALL mostrar un panel con cuatro tarjetas de métricas: Sharpe Ratio, Sortino Ratio, Max Drawdown (en porcentaje), y Win Rate (en porcentaje).
2. THE Dashboard_Backtesting SHALL aplicar formato condicional a las métricas: color verde para Sharpe > 1.0, amarillo para Sharpe entre 0.5 y 1.0, rojo para Sharpe < 0.5; y rojo para Max Drawdown > 20%.
3. THE Dashboard_Backtesting SHALL mostrar un resumen adicional con: capital inicial, valor final del portfolio, retorno total (en porcentaje), y número total de operaciones.
4. IF la simulación tiene estado `failed`, THEN THE Dashboard_Backtesting SHALL mostrar un mensaje de error descriptivo en lugar del panel de métricas.

---

### Requirement 12: Serialización y Deserialización de Resultados de Backtesting

**User Story:** Como desarrollador, quiero que los resultados de backtesting se serialicen y deserialicen correctamente entre backend y frontend, para garantizar integridad de datos en la comunicación.

#### Acceptance Criteria

1. THE Backend SHALL serializar los resultados de backtesting a JSON usando el esquema Pydantic `BacktestResult` con validación de tipos estricta para todos los campos numéricos (float para métricas, int para conteos).
2. THE API_Client SHALL deserializar la respuesta JSON del endpoint de resultados a un tipo TypeScript `BacktestResult` con campos tipados que correspondan al esquema del Backend.
3. FOR ALL resultados de backtesting válidos, serializar a JSON y luego deserializar SHALL producir un objeto con valores numéricos equivalentes al original (propiedad round-trip).
4. THE Backend SHALL usar `datetime.date.isoformat()` para serializar fechas en la Equity_Curve y THE API_Client SHALL parsear esas fechas con `new Date()` de JavaScript, garantizando que la fecha parseada corresponda al mismo día calendario.

---

### Requirement 13: Resiliencia de Conexión WebSocket

**User Story:** Como usuario de la terminal, quiero que la conexión de precios en vivo se recupere automáticamente ante desconexiones, para no perder el feed de datos durante la sesión.

#### Acceptance Criteria

1. IF la conexión WebSocket entre el frontend y el Backend se interrumpe, THEN THE API_Client SHALL intentar reconexión automática con backoff exponencial: 1s, 2s, 4s, 8s, 16s, 32s, hasta un máximo de 60 segundos entre intentos.
2. WHILE el API_Client está intentando reconexión, THE Dashboard_Backtesting SHALL mostrar un indicador visual "Reconectando..." en la barra de estado de precios en vivo.
3. WHEN la reconexión WebSocket es exitosa, THE API_Client SHALL re-suscribirse automáticamente a todos los tickers que estaban activos antes de la desconexión.
4. IF el API_Client agota 10 intentos de reconexión sin éxito, THEN THE API_Client SHALL mostrar un Toast con "Conexión perdida. Verifique su red e intente recargar la página." y detener los reintentos.

---

### Requirement 14: Tipado Estricto en el Backend

**User Story:** Como desarrollador, quiero que todo el código nuevo del backend use Python Type Hints, para mejorar la mantenibilidad y detectar errores en tiempo de desarrollo.

#### Acceptance Criteria

1. THE DataCore SHALL declarar Type Hints en todas las firmas de funciones públicas y privadas, incluyendo parámetros y tipos de retorno.
2. THE LeanDataBridge SHALL declarar Type Hints en todas las firmas de funciones, usando tipos genéricos de `typing` (`List`, `Dict`, `Optional`, `Union`) donde corresponda.
3. THE Worker_Backtesting SHALL usar modelos Pydantic con `BaseModel` para validar los parámetros de entrada de cada simulación de backtesting.
4. THE Backend SHALL definir los esquemas Pydantic `BacktestRequest`, `BacktestStatus`, y `BacktestResult` en el módulo de schemas con validación de tipos estricta.

---

### Requirement 15: Validación End-to-End, Estética Profesional y Production Readiness

**User Story:** Como product owner, quiero que la aplicación completa sea levantada con `docker-compose up --build`, probada navegando cada sección en el navegador, y corregida automáticamente hasta que todo funcione de forma profesional y production-ready, para garantizar calidad antes de cualquier release.

#### Acceptance Criteria

1. AFTER completar la implementación de todos los requisitos anteriores, THE Developer SHALL ejecutar `docker-compose up --build` y verificar que tanto el Backend como el Frontend arranquen sin errores en los logs de Docker.
2. THE Developer SHALL abrir la aplicación en el navegador y navegar secuencialmente cada sección del Sidebar (incluyendo la nueva sección "Backtesting"), verificando que ninguna vista produzca errores de consola JavaScript, pantallas en blanco, o spinners infinitos.
3. FOR EACH sección de la aplicación, THE Developer SHALL verificar que todos los campos y componentes muestren información correcta y coherente: datos de mercado reales o de prueba en los gráficos, formularios con valores por defecto funcionales, y métricas con formato numérico correcto.
4. THE Developer SHALL evaluar la estética visual de cada sección y, IF algún componente presenta problemas de alineación, espaciado inconsistente, tipografía ilegible, colores sin contraste adecuado, o apariencia no profesional, THEN THE Developer SHALL corregir los estilos CSS/Tailwind hasta lograr una interfaz visualmente pulida y coherente con el diseño general de Mango+.
5. THE Developer SHALL verificar que la aplicación sea performante: las páginas deben cargar en menos de 3 segundos, las transiciones entre vistas deben ser fluidas sin lag visible, y el Dashboard_Backtesting no debe bloquear la UI durante el polling de estado.
6. IF durante la navegación se detecta cualquier error (crash, datos faltantes, componente roto, endpoint que falla, error de CORS, o cualquier comportamiento inesperado), THEN THE Developer SHALL diagnosticar la causa raíz usando las herramientas del navegador (DevTools, consola, network tab) y aplicar la corrección inmediatamente sin esperar instrucciones adicionales.
7. THE Developer SHALL verificar que los endpoints del Backend respondan correctamente usando las herramientas de red del navegador: `GET /api/v1/data/historical` debe retornar datos válidos, `POST /api/v1/backtesting/run` debe retornar HTTP 202, y `GET /api/v1/backtesting/status/{job_id}` debe retornar el estado correcto.
8. THE Developer SHALL verificar que la conexión WebSocket para precios en vivo se establezca correctamente y, IF falla, THEN SHALL revisar la configuración de proxy/CORS y corregirla.
9. AFTER todas las correcciones, THE Developer SHALL ejecutar un ciclo final de validación completa: reiniciar los contenedores con `docker-compose down && docker-compose up --build`, navegar todas las secciones nuevamente, y confirmar que no quedan errores pendientes.
10. THE aplicación final SHALL cumplir estándares de production readiness: sin warnings en consola del navegador, sin errores 500 en el Backend, respuestas JSON bien formateadas, y una experiencia de usuario fluida y profesional en todas las secciones.
