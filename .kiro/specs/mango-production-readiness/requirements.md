# Documento de Requerimientos — Mango Production Readiness (Fase 2)

## Introducción

Mango es una terminal financiera construida sobre Next.js 15 (frontend) y FastAPI (backend),
con Tiingo como fuente primaria de datos de mercado. La Fase 1 (`mango-plus-enterprise-upgrade`)
completó la auditoría de conexiones y wiring básico: eliminación de datos mock en Screener y
Watchlist, implementación de `apiClient.ts`, `ToastContext`, `error_handler.py`, `env_validator.py`,
y configuración de CORS.

Esta Fase 2 aborda todo lo necesario para llevar la aplicación a calidad de producción:

**Problemas identificados en auditoría:**
- **Escala/Zoom de UI**: Paddings excesivos, fuentes grandes, baja densidad de información.
  La estética actual no alcanza el nivel profesional de Bloomberg/Linear/TradingView.
- **Botones no funcionales**: Múltiples botones en las 23 vistas carecen de feedback visual
  y acciones backend conectadas.
- **Secciones de charts vacías/rotas**: Vistas que deberían mostrar gráficos de mercado
  están vacías o con errores de renderizado.
- **Optimización de Tiingo API**: No se usa IEX para snapshots en tiempo real ni WebSockets
  de forma consistente según la documentación de Tiingo.
- **Manejo de errores**: Errores de consola, fallos de hidratación en Next.js, bloqueo de
  procesos en FastAPI.
- **Navegación del sidebar**: Requiere auditoría para transiciones suaves y vistas pulidas.
- **Fallbacks de API**: La app crashea cuando la API falla o alcanza límites de cuota.
- **Inconsistencias de tipos**: Desincronización entre modelos Pydantic (FastAPI) e interfaces
  TypeScript (Next.js).
- **Theme sin efecto real**: Settings ofrece opciones Claro/Oscuro/Sistema pero `:root` y `.dark`
  en CSS tienen valores idénticos — seleccionar "Claro" no cambia nada visualmente.
- **Internacionalización incompleta**: El sistema i18n (`LanguageContext`) solo cubre ~80 claves
  (sidebar, settings, ideas). La mayoría de las 23 vistas tienen strings hardcodeados en mezcla
  español/inglés. Cambiar idioma en Settings solo afecta una fracción de la UI.
- **Redundancia de vistas**: 23 vistas con solapamiento funcional (Tiingo Dashboard vs Dashboard,
  Advanced Analysis Hub vs GEMA Terminal). La navegación no sigue la lógica de un profesional
  de mercados de capitales.

El documento cubre tres fases lógicas:
1. **Revisión UI/UX y Overhaul Estético** — escala, densidad, interactividad, estética profesional.
2. **Lógica de Negocio y Datos** — charts, optimización Tiingo, error handling robusto,
   sincronización de tipos, estrategias de fallback.
3. **Experiencia de Usuario Integral** — theme switching funcional (oscuro/claro/sistema),
   internacionalización completa (ES/EN) en toda la app, y auditoría de arquitectura de
   información para consolidar secciones redundantes y organizar la navegación como lo haría
   un experto en mercados de capitales.

---

## Glosario

- **Terminal_UI**: Capa de presentación completa de Next.js 15, incluyendo las 23 vistas y el sidebar.
- **Sidebar**: Componente `LayoutContent.tsx` que contiene la navegación lateral con secciones colapsables.
- **Vista**: Cada una de las 23 pantallas principales renderizadas condicionalmente en `page.tsx`.
- **Backend**: Servidor FastAPI con 23 routers registrados bajo `/api/v1/`.
- **Tiingo_Client**: Módulo `src/api_clients/tiingo_client.py` que encapsula todas las llamadas REST a Tiingo.
- **IEX_Endpoint**: Endpoint de Tiingo para snapshots de precios en tiempo real (`/iex/`).
- **WebSocket_Stream**: Conexión WebSocket de Tiingo para actualizaciones de precios en tiempo real.
- **Cache_Warmer**: Módulo `cache_warmer.py` que pre-carga datos de mercado en background.
- **Chart_Engine**: Librerías `lightweight-charts` (4.2.2) y `recharts` (2.15.0) usadas para visualización.
- **Pydantic_Schema**: Modelo de datos definido en `backend/api/schemas.py` usando Pydantic v2.
- **TS_Interface**: Interfaz TypeScript definida en `frontend/src/types/market.ts`.
- **API_Client**: Módulo `frontend/src/lib/apiClient.ts` que centraliza llamadas HTTP al Backend.
- **Toast_System**: Sistema de notificaciones global implementado en `ToastContext.tsx`.
- **Error_Handler**: Módulo `backend/api/error_handler.py` que normaliza excepciones a respuestas HTTP.
- **Skeleton_Loader**: Componente de carga visual que muestra la estructura de la UI mientras se obtienen datos.
- **Glassmorphism**: Estilo visual con `backdrop-filter: blur()` y bordes semi-transparentes.
- **Densidad_Informativa**: Cantidad de datos útiles visibles por unidad de área de pantalla.
- **Theme_System**: Sistema de temas visuales (`ThemeContext.tsx`) que alterna entre modo oscuro, claro y sistema.
- **i18n_System**: Sistema de internacionalización (`LanguageContext.tsx` + `translations/index.ts`) que traduce toda la UI.
- **Translation_Key**: Clave de texto en el archivo `translations/index.ts` que mapea a un string localizado por idioma.
- **IA_Section**: Agrupación lógica de vistas en el Sidebar según su función (Inteligencia, Mercados, Análisis, Configuración).
- **View_Consolidation**: Proceso de fusionar vistas redundantes o solapadas en una sola vista más completa.

---

## Requerimientos

### Requerimiento 1: Corrección de Escala y Densidad de Información

**User Story:** Como trader profesional, quiero que la terminal muestre la máxima cantidad de información útil por pantalla con tipografía compacta y paddings reducidos, para poder analizar mercados eficientemente sin scroll excesivo.

#### Criterios de Aceptación

1. THE Terminal_UI SHALL usar tamaños de fuente base entre 11px y 13px para contenido de tablas y datos numéricos, y entre 13px y 16px para títulos de sección.
2. THE Terminal_UI SHALL usar paddings internos de cards entre 12px y 16px, y gaps entre elementos entre 8px y 12px, para maximizar la Densidad_Informativa.
3. WHEN la ventana del navegador tiene un ancho mayor a 1440px, THE Terminal_UI SHALL mostrar al menos 15 filas de datos visibles en tablas sin necesidad de scroll vertical dentro del card.
4. THE Sidebar SHALL usar un ancho máximo de 240px en estado expandido y 64px en estado colapsado, con items de navegación de altura máxima 40px.
5. THE Terminal_UI SHALL aplicar la fuente Plus Jakarta Sans con pesos 400 (datos), 600 (labels) y 700 (títulos) de forma consistente en las 23 vistas.
6. WHEN el usuario visualiza cualquiera de las 23 vistas, THE Terminal_UI SHALL renderizar el contenido sin overflow horizontal ni elementos cortados en resoluciones de 1280x720 o superiores.

---

### Requerimiento 2: Estética Profesional Bloomberg/Linear

**User Story:** Como usuario de la terminal, quiero una interfaz con estética profesional comparable a Bloomberg Terminal, Linear o TradingView, para tener una experiencia visual coherente y de alta calidad.

#### Criterios de Aceptación

1. THE Terminal_UI SHALL mantener el esquema de colores oscuro con fondo `#050509`, cards `#0A0A0F`, acento `#00f298`, y bordes `rgba(255,255,255,0.05)` de forma consistente en las 23 vistas.
2. THE Terminal_UI SHALL aplicar Glassmorphism (backdrop-blur entre 12px y 30px) exclusivamente en el header superior y modales overlay, evitando su uso en cards de contenido para mantener legibilidad.
3. WHEN un elemento interactivo (botón, fila de tabla, item de sidebar) recibe hover, THE Terminal_UI SHALL mostrar una transición visual suave con duración entre 150ms y 300ms.
4. THE Terminal_UI SHALL usar bordes de 1px con opacidad entre 3% y 8% para separadores entre cards, y bordes de acento `#00f298` con opacidad entre 10% y 30% para elementos activos o seleccionados.
5. THE Terminal_UI SHALL renderizar números financieros positivos en color `#00f298` (verde) y negativos en color `#f9375e` (rojo) de forma consistente en todas las vistas que muestren datos de cambio porcentual.
6. THE Terminal_UI SHALL aplicar formato numérico consistente: precios con 2 decimales, porcentajes con 2 decimales y símbolo `%`, market cap con sufijos abreviados (K, M, B, T), y volúmenes con separadores de miles.

---

### Requerimiento 3: Interactividad de Botones y Acciones

**User Story:** Como usuario, quiero que cada botón visible en la terminal tenga una acción funcional con feedback visual inmediato, para no encontrar elementos decorativos sin funcionalidad.

#### Criterios de Aceptación

1. WHEN el usuario hace click en cualquier botón visible en las 23 vistas, THE Terminal_UI SHALL ejecutar una acción funcional (navegación, llamada API, toggle de estado, o apertura de modal) o mostrar un Toast informativo indicando que la funcionalidad está en desarrollo.
2. WHEN el usuario hace click en un botón que dispara una llamada al Backend, THE Terminal_UI SHALL mostrar un estado de loading (spinner o cambio de opacidad) en el botón durante la duración de la petición HTTP.
3. WHEN un botón completa su acción exitosamente, THE Terminal_UI SHALL proporcionar feedback visual (cambio de color, checkmark temporal, o Toast de éxito) dentro de los 300ms posteriores a la respuesta.
4. IF un botón dispara una acción que falla, THEN THE Terminal_UI SHALL restaurar el estado visual del botón a su estado original y mostrar un Toast de error con el mensaje descriptivo del fallo.
5. THE Terminal_UI SHALL deshabilitar visualmente (opacidad reducida y cursor `not-allowed`) los botones que requieran condiciones previas no cumplidas (ej: botón de análisis sin ticker seleccionado).

---

### Requerimiento 4: Pulido de Navegación del Sidebar

**User Story:** Como usuario, quiero que la navegación del sidebar sea fluida y que cada sección me lleve a una vista completamente funcional, para navegar la terminal sin fricciones.

#### Criterios de Aceptación

1. WHEN el usuario hace click en cualquier item del Sidebar, THE Terminal_UI SHALL renderizar la vista correspondiente en menos de 500ms sin flash de contenido vacío.
2. THE Sidebar SHALL mostrar un indicador visual activo (barra lateral de acento y fondo con gradiente) en el item correspondiente a la vista actual.
3. WHEN el usuario colapsa o expande el Sidebar, THE Terminal_UI SHALL animar la transición con una duración entre 300ms y 500ms usando una curva de easing `cubic-bezier(0.4, 0, 0.2, 1)`.
4. WHILE el Sidebar está colapsado, THE Terminal_UI SHALL mostrar tooltips con el nombre de la sección al hacer hover sobre cada icono.
5. THE Sidebar SHALL persistir su estado (colapsado/expandido) en `localStorage` y restaurarlo al recargar la página.
6. WHEN el usuario navega entre vistas, THE Terminal_UI SHALL preservar el scroll position de la vista anterior para que al volver encuentre el contenido donde lo dejó.

---

### Requerimiento 5: Implementación de Visualizaciones de Charts

**User Story:** Como trader, quiero que todas las vistas que requieren gráficos muestren charts funcionales con datos reales, para analizar tendencias de precios y métricas visualmente.

#### Criterios de Aceptación

1. WHEN el usuario abre una vista que contiene un área de chart (Charting, Asset Analysis, Neural Terminal, Crypto Terminal, Forex Terminal, Market Pulse, GEMA Terminal, Advanced Analysis Hub), THE Chart_Engine SHALL renderizar un gráfico con datos reales obtenidos del Backend dentro de los 3 segundos posteriores al montaje del componente.
2. WHILE los datos del chart están siendo cargados, THE Terminal_UI SHALL mostrar un Skeleton_Loader con las dimensiones exactas del área del chart para evitar layout shift.
3. THE Chart_Engine SHALL soportar al menos los tipos: candlestick, línea, área, y barras de volumen usando `lightweight-charts` para charts de precios y `recharts` para charts estadísticos.
4. WHEN el usuario interactúa con un chart (hover, zoom, pan), THE Chart_Engine SHALL mostrar un crosshair con los valores de precio, fecha y volumen del punto más cercano al cursor.
5. IF los datos para un chart no están disponibles (error de API o ticker sin historial), THEN THE Terminal_UI SHALL mostrar un mensaje descriptivo dentro del área del chart indicando la razón y un botón de reintento.
6. WHEN el usuario cambia el período temporal de un chart (1D, 1W, 1M, 3M, 1Y, 2Y, 5Y), THE Chart_Engine SHALL actualizar los datos sin desmontar y remontar el componente completo del chart.

---

### Requerimiento 6: Optimización de Llamadas a Tiingo API

**User Story:** Como desarrollador, quiero que el backend use los endpoints óptimos de Tiingo (IEX para snapshots, WebSockets para real-time, EOD para históricos), para minimizar el consumo de cuota API y maximizar la frescura de los datos.

#### Criterios de Aceptación

1. WHEN el Backend necesita obtener el precio actual de un ticker de equities, THE Tiingo_Client SHALL usar el endpoint IEX (`/iex/`) para obtener snapshots en tiempo real en lugar del endpoint EOD.
2. WHEN el Backend necesita precios históricos diarios, THE Tiingo_Client SHALL usar el endpoint EOD (`/tiingo/daily/{ticker}/prices`) con los parámetros `startDate` y `endDate`.
3. THE Cache_Warmer SHALL mantener conexiones WebSocket_Stream activas para los símbolos HOT_SYMBOLS y HOT_CRYPTO, actualizando el cache en memoria con cada mensaje recibido.
4. IF la conexión WebSocket_Stream se interrumpe, THEN THE Cache_Warmer SHALL reintentar la conexión con backoff exponencial (2s, 4s, 8s, máximo 60s) y registrar cada intento en el logger con nivel WARNING.
5. THE Backend SHALL implementar un rate limiter global para llamadas REST a Tiingo con un delay mínimo configurable via variable de entorno `TIINGO_RL_DELAY` (default 50ms para tier PRO).
6. WHEN múltiples endpoints del Backend necesitan datos del mismo ticker dentro de una ventana de 5 minutos, THE Tiingo_Client SHALL servir los datos desde el cache global de clase en lugar de realizar una nueva llamada HTTP.

---

### Requerimiento 7: Manejo Robusto de Errores con Fallbacks

**User Story:** Como usuario, quiero que la terminal siga funcionando de forma degradada cuando la API de datos falla o alcanza límites de cuota, para no perder acceso completo a la aplicación.

#### Criterios de Aceptación

1. IF la API de Tiingo retorna HTTP 429 (rate limit), THEN THE Tiingo_Client SHALL reintentar la petición con backoff exponencial (1s, 2s, 4s) hasta un máximo de 3 intentos antes de propagar el error.
2. IF la API de Tiingo no responde en 20 segundos, THEN THE Tiingo_Client SHALL cancelar la petición y lanzar una excepción de timeout que el Error_Handler mapea a HTTP 504.
3. WHEN un endpoint del Backend falla al obtener datos de Tiingo, THE Backend SHALL intentar servir datos del Cache_Warmer si están disponibles con antigüedad menor a 30 minutos, incluyendo un campo `"stale": true` en la respuesta.
4. IF tanto la API de Tiingo como el cache están indisponibles, THEN THE Backend SHALL retornar HTTP 503 con `{"detail": "Datos temporalmente no disponibles", "retry_after": 60}`.
5. WHEN el frontend recibe una respuesta con `"stale": true`, THE Terminal_UI SHALL mostrar un indicador visual sutil (badge o texto en gris) indicando que los datos pueden no estar actualizados.
6. THE Terminal_UI SHALL implementar un mecanismo de retry automático con intervalo de 30 segundos para las vistas activas cuya última carga falló, sin requerir interacción del usuario.
7. IF el Backend detecta que la clave `TIINGO_API` está ausente o vacía, THEN THE Backend SHALL retornar HTTP 503 con `{"detail": "TIINGO_API not configured"}` en todos los endpoints que requieran datos de Tiingo.

---

### Requerimiento 8: Sincronización de Tipos entre Backend y Frontend

**User Story:** Como desarrollador, quiero que los modelos Pydantic del backend y las interfaces TypeScript del frontend estén perfectamente sincronizados, para eliminar errores de tipo en runtime y facilitar el mantenimiento.

#### Criterios de Aceptación

1. THE Backend SHALL definir un Pydantic_Schema con `response_model` explícito para cada endpoint que retorne datos estructurados, cubriendo los 23 routers.
2. THE Frontend SHALL definir una TS_Interface correspondiente para cada Pydantic_Schema del Backend, ubicadas en `frontend/src/types/`.
3. WHEN un campo del Pydantic_Schema es `Optional[T]`, THE TS_Interface correspondiente SHALL declarar ese campo como `T | null`.
4. WHEN un campo del Pydantic_Schema es `float`, THE TS_Interface correspondiente SHALL declarar ese campo como `number`.
5. THE Backend SHALL retornar campos numéricos con tipo consistente: `float` para precios y porcentajes, `int` para volúmenes y conteos, `Optional[float]` para métricas que pueden no estar disponibles.
6. WHEN el Backend agrega o modifica un campo en un Pydantic_Schema, THE TS_Interface correspondiente SHALL ser actualizada en el mismo commit para mantener la sincronización.

---

### Requerimiento 9: Corrección de Errores de Hidratación en Next.js

**User Story:** Como desarrollador, quiero eliminar todos los errores de hidratación de Next.js, para que la aplicación cargue sin warnings en consola y funcione correctamente con Server-Side Rendering.

#### Criterios de Aceptación

1. THE Terminal_UI SHALL renderizar sin errores de hidratación (`Hydration failed because the server rendered HTML didn't match the client`) en la consola del navegador para las 23 vistas.
2. WHEN un componente depende de APIs del navegador (`localStorage`, `window`, `document`), THE Terminal_UI SHALL usar el patrón `useEffect` o `dynamic import` con `{ ssr: false }` para evitar ejecución en el servidor.
3. THE Terminal_UI SHALL usar `suppressHydrationWarning` exclusivamente en el tag `<html>` del layout raíz, y no como solución genérica en componentes individuales.
4. WHEN un componente necesita renderizar contenido diferente en servidor vs cliente (ej: fecha local, preferencias de usuario), THE Terminal_UI SHALL usar un estado `isMounted` que se activa en `useEffect` para renderizar el contenido dinámico solo en el cliente.

---

### Requerimiento 10: Prevención de Bloqueo de Procesos en FastAPI

**User Story:** Como operador del sistema, quiero que el backend FastAPI no se bloquee por operaciones síncronas largas, para mantener la capacidad de respuesta del servidor bajo carga.

#### Criterios de Aceptación

1. WHEN un endpoint del Backend necesita ejecutar una operación síncrona del Tiingo_Client, THE Backend SHALL usar `run_in_threadpool()` o `asyncio.to_thread()` para evitar bloquear el event loop de asyncio.
2. THE Backend SHALL configurar un timeout máximo de 30 segundos para cualquier operación individual del Tiingo_Client, cancelando la operación si se excede.
3. WHEN el Cache_Warmer ejecuta tareas de warm-up en background, THE Cache_Warmer SHALL usar `asyncio.create_task()` y no bloquear el event loop principal del servidor.
4. IF una tarea del Cache_Warmer falla, THEN THE Cache_Warmer SHALL registrar el error con nivel ERROR y continuar con la siguiente tarea programada sin detener el ciclo de warm-up.
5. THE Backend SHALL limitar la concurrencia de llamadas paralelas a Tiingo a un máximo de 20 workers simultáneos usando `ThreadPoolExecutor` para evitar saturar la conexión.

---

### Requerimiento 11: Sistema de Loading States Consistente

**User Story:** Como usuario, quiero ver indicadores de carga claros y consistentes en toda la terminal mientras se obtienen datos, para entender que la aplicación está trabajando y no está rota.

#### Criterios de Aceptación

1. WHILE una vista está cargando datos del Backend, THE Terminal_UI SHALL mostrar un Skeleton_Loader que replica la estructura visual del contenido esperado (tablas, cards, charts).
2. THE Terminal_UI SHALL usar un componente `Skeleton` reutilizable con animación shimmer consistente (gradiente animado de izquierda a derecha) en todas las 23 vistas.
3. WHEN los datos se cargan exitosamente, THE Terminal_UI SHALL transicionar del Skeleton_Loader al contenido real con una animación fade-in de 200ms.
4. IF la carga de datos tarda más de 10 segundos, THEN THE Terminal_UI SHALL mostrar un mensaje adicional debajo del Skeleton_Loader indicando "La carga está tardando más de lo esperado..." con un botón de cancelar/reintentar.
5. THE Terminal_UI SHALL evitar mostrar estados de carga indefinidos: cada loading state debe tener un timeout máximo de 30 segundos tras el cual se muestra un estado de error con opción de reintento.

---

### Requerimiento 12: Logging Profesional en Backend

**User Story:** Como operador del sistema, quiero que el backend use logging estructurado y consistente, para poder diagnosticar problemas en producción de forma eficiente.

#### Criterios de Aceptación

1. THE Backend SHALL usar el módulo `logging` de Python con nivel `INFO` para eventos normales de operación y `ERROR` para excepciones, eliminando todos los `print()` statements existentes.
2. WHEN un endpoint del Backend recibe una petición, THE Backend SHALL registrar un log de nivel INFO con el método HTTP, path, y tiempo de respuesta en milisegundos.
3. WHEN el Error_Handler captura una excepción no clasificada, THE Error_Handler SHALL registrar el stack trace completo con nivel ERROR sin exponer detalles internos en la respuesta HTTP al cliente.
4. THE Backend SHALL incluir un identificador de correlación (request ID) en cada log entry para facilitar el rastreo de peticiones a través de múltiples componentes.
5. THE Backend SHALL configurar el formato de log como: `[%(asctime)s] %(levelname)s %(name)s [%(request_id)s] %(message)s`.

---

### Requerimiento 13: Estrategia de Fallback de Datos

**User Story:** Como usuario, quiero que la terminal muestre los últimos datos conocidos cuando la fuente de datos primaria no está disponible, para no ver pantallas completamente vacías.

#### Criterios de Aceptación

1. WHEN el frontend no puede obtener datos frescos del Backend, THE Terminal_UI SHALL mostrar los últimos datos cargados exitosamente (almacenados en memoria del componente) con un indicador visual de "datos desactualizados".
2. THE Cache_Warmer SHALL mantener en memoria los datos de las categorías: `market_overview`, `screener`, `trending`, `quotes_portfolio`, `tiingo_crypto`, y `argentina_metrics` con timestamps de última actualización.
3. WHEN un endpoint del Backend es consultado y el Cache_Warmer tiene datos con antigüedad menor a 30 minutos, THE Backend SHALL servir esos datos como fallback si la llamada directa a Tiingo falla.
4. THE Terminal_UI SHALL almacenar en `localStorage` un snapshot de los datos del Dashboard y Watchlist con un TTL de 24 horas, para mostrar datos iniciales mientras se cargan datos frescos.
5. IF los datos en cache tienen más de 30 minutos de antigüedad, THEN THE Backend SHALL incluir un header `X-Data-Age` con la antigüedad en segundos para que el frontend pueda informar al usuario.

---

### Requerimiento 14: Accesibilidad Básica de la Terminal

**User Story:** Como usuario con necesidades de accesibilidad, quiero que la terminal sea navegable con teclado y tenga atributos ARIA básicos, para poder usar la aplicación con tecnologías asistivas.

#### Criterios de Aceptación

1. THE Terminal_UI SHALL permitir la navegación del Sidebar usando las teclas Tab y Enter/Space para activar items.
2. WHEN un Toast de notificación aparece, THE Toast_System SHALL usar el atributo `role="alert"` para que lectores de pantalla lo anuncien automáticamente.
3. THE Terminal_UI SHALL mantener un ratio de contraste mínimo de 4.5:1 entre texto y fondo para todo el contenido textual principal (excluyendo texto decorativo y badges).
4. WHEN un modal o dropdown se abre, THE Terminal_UI SHALL atrapar el foco dentro del elemento y restaurarlo al elemento que lo abrió al cerrarse.
5. THE Terminal_UI SHALL incluir atributos `aria-label` descriptivos en todos los botones que solo contienen iconos sin texto visible.

---

### Requerimiento 15: Optimización de Rendimiento del Frontend

**User Story:** Como usuario, quiero que la terminal cargue rápido y responda de forma fluida a mis interacciones, para tener una experiencia de uso profesional sin lag.

#### Criterios de Aceptación

1. THE Terminal_UI SHALL usar `dynamic import` con `{ ssr: false }` para las 23 vistas principales, cargando solo el código de la vista activa.
2. WHEN el usuario cambia de vista, THE Terminal_UI SHALL renderizar el contenido de la nueva vista en menos de 500ms (excluyendo tiempo de carga de datos del Backend).
3. THE Terminal_UI SHALL evitar re-renders innecesarios usando `React.memo` en componentes de lista (filas de tabla, items de sidebar) y `useCallback`/`useMemo` para handlers y cálculos derivados.
4. THE Terminal_UI SHALL implementar virtualización de listas para tablas con más de 50 filas, renderizando solo las filas visibles en el viewport.
5. WHEN el usuario escribe en un campo de búsqueda, THE Terminal_UI SHALL aplicar debounce de 300ms antes de disparar la llamada al Backend para evitar peticiones excesivas.

---

### Requerimiento 16: Validación y Sanitización de Inputs

**User Story:** Como desarrollador, quiero que tanto el frontend como el backend validen y saniticen todos los inputs del usuario, para prevenir errores y vulnerabilidades de seguridad.

#### Criterios de Aceptación

1. WHEN el usuario ingresa un ticker en cualquier campo de búsqueda, THE Terminal_UI SHALL sanitizar el input removiendo caracteres especiales y limitando la longitud a 10 caracteres antes de enviarlo al Backend.
2. THE Backend SHALL validar todos los parámetros de query usando los validadores de FastAPI (`Query`, `Path`) con restricciones de tipo, longitud mínima/máxima, y patrones regex donde aplique.
3. IF el Backend recibe un parámetro con formato inválido, THEN THE Backend SHALL retornar HTTP 422 con un mensaje descriptivo indicando qué parámetro falló y cuál es el formato esperado.
4. THE Backend SHALL sanitizar todos los strings recibidos del usuario aplicando `strip()` y conversión a uppercase para tickers antes de usarlos en llamadas a Tiingo.
5. WHEN el Backend construye respuestas JSON, THE Backend SHALL asegurar que ningún valor de tipo `float` sea `NaN` o `Infinity`, reemplazándolos por `null`.

---

### Requerimiento 17: Consistencia de las 23 Vistas

**User Story:** Como usuario, quiero que todas las 23 vistas de la terminal tengan un nivel de calidad y funcionalidad consistente, para no encontrar vistas a medio terminar o con estilos diferentes.

#### Criterios de Aceptación

1. WHEN el usuario navega a cualquiera de las 23 vistas (Dashboard, Asset Analysis, Screener, Watchlist, Calendar, Trending, Ideas, Top Investors, Mango AI, Alerts, Charting, Settings, Tiingo Dashboard, Crypto Terminal, Forex Terminal, Indices/ETFs, Dividends, News Terminal, Market Pulse, Sector Treemap, Neural Terminal, GEMA Terminal, Advanced Analysis Hub), THE Terminal_UI SHALL renderizar una vista funcional con datos reales del Backend.
2. THE Terminal_UI SHALL aplicar el mismo sistema de diseño (colores, tipografía, espaciado, bordes, animaciones) de forma consistente en las 23 vistas.
3. WHEN una vista no puede cargar sus datos, THE Terminal_UI SHALL mostrar un estado de error consistente con el mismo diseño visual: icono de error, mensaje descriptivo, y botón de reintento.
4. THE Terminal_UI SHALL incluir un título de sección visible y un breadcrumb o indicador de ubicación en cada una de las 23 vistas.
5. WHEN el usuario redimensiona la ventana del navegador, THE Terminal_UI SHALL adaptar el layout de cada vista de forma responsive sin romper la estructura visual en anchos entre 1024px y 2560px.

---

### Requerimiento 18: Theme Switching Funcional (Oscuro / Claro / Sistema)

**User Story:** Como usuario de la terminal, quiero que al seleccionar un tema visual en Settings (oscuro, claro o sistema) el cambio se aplique de forma inmediata y completa a toda la aplicación, para tener una experiencia visual coherente con mi preferencia.

#### Criterios de Aceptación

1. THE Theme_System SHALL definir un conjunto completo de variables CSS para el modo claro (`:root` sin clase `.dark`) con valores diferenciados del modo oscuro: fondo claro (`#F5F6FA`), cards (`#FFFFFF`), texto primario (`#1A1B2E`), texto secundario (`#6B6D8A`), bordes (`rgba(0,0,0,0.08)`), y acento `#00C77B` (variante legible sobre fondo claro).
2. WHEN el usuario selecciona "Claro" en Settings > Apariencia, THE Theme_System SHALL aplicar inmediatamente las variables CSS del modo claro a toda la aplicación, incluyendo Sidebar, header, todas las 23 vistas, modales, toasts, y dropdowns, sin requerir recarga de página.
3. WHEN el usuario selecciona "Sistema", THE Theme_System SHALL detectar la preferencia del sistema operativo (`prefers-color-scheme`) y aplicar el tema correspondiente; IF la preferencia del sistema cambia mientras la app está abierta, THEN THE Theme_System SHALL actualizar el tema automáticamente.
4. THE Theme_System SHALL persistir la selección del usuario en `localStorage` bajo la clave `mango_settings.theme` y restaurarla al recargar la página sin flash de tema incorrecto (FOUC).
5. WHEN el tema activo es "Claro", THE Terminal_UI SHALL ajustar los colores de los charts (`lightweight-charts` y `recharts`) para usar fondos claros, líneas de grid visibles, y colores de texto oscuros, manteniendo los colores de acento verde/rojo para datos financieros.
6. THE Terminal_UI SHALL aplicar el tema seleccionado de forma consistente en todos los componentes compartidos: `Skeleton_Loader`, `ToastContainer`, `SearchDiscovery`, `StockLogo`, `RegionSelector`, y cualquier modal o popover.
7. WHEN el tema activo es "Claro", THE Sidebar SHALL usar un fondo claro (`#FAFBFC`), bordes sutiles, e iconos con colores adaptados para mantener contraste y legibilidad.

---

### Requerimiento 19: Internacionalización Completa (Español / Inglés)

**User Story:** Como usuario hispanohablante o angloparlante, quiero que al seleccionar mi idioma preferido en Settings toda la aplicación se muestre en ese idioma de forma coherente, incluyendo labels, mensajes, tooltips, placeholders, estados de error, y contenido dinámico traducido, para usar la terminal sin mezcla de idiomas.

#### Criterios de Aceptación

1. THE i18n_System SHALL cubrir con Translation_Keys el 100% de los textos estáticos visibles en las 23 vistas, incluyendo: títulos de sección, labels de columnas de tabla, textos de botones, placeholders de inputs, mensajes de error, mensajes de estados vacíos, tooltips, badges, y textos de footer/header.
2. WHEN el usuario selecciona "English" en Settings, THE i18n_System SHALL cambiar inmediatamente todos los textos de la UI al inglés sin requerir recarga de página; lo mismo para "Español".
3. THE i18n_System SHALL traducir los mensajes del Toast_System (errores, warnings, éxitos) al idioma activo del usuario, incluyendo los mensajes de error provenientes del Backend que tengan traducción definida.
4. WHEN el Backend retorna noticias o contenido textual de la API de Tiingo (que llega en inglés), THE Terminal_UI SHALL mostrar un indicador sutil "(EN)" junto al contenido no traducible, para que el usuario entienda que es contenido externo en su idioma original.
5. THE i18n_System SHALL traducir los formatos numéricos según el idioma: en español usar punto como separador de miles y coma para decimales (ej: `1.234,56`), en inglés usar coma como separador de miles y punto para decimales (ej: `1,234.56`).
6. THE i18n_System SHALL persistir la selección de idioma en `localStorage` bajo la clave `mango_lang` y restaurarla al recargar la página.
7. WHEN el usuario cambia el idioma, THE Sidebar SHALL actualizar inmediatamente todos los labels de navegación, tooltips (en modo colapsado), y badges al idioma seleccionado.
8. THE i18n_System SHALL organizar las Translation_Keys en categorías lógicas dentro del archivo de traducciones (navegación, dashboard, screener, watchlist, análisis, settings, errores, comunes) para facilitar el mantenimiento y evitar duplicación de claves.

---

### Requerimiento 20: Auditoría y Consolidación de Arquitectura de Información

**User Story:** Como experto en mercados de capitales, quiero que la terminal organice sus secciones de forma lógica y profesional, eliminando redundancias y agrupando funcionalidades relacionadas, para navegar eficientemente sin confusión entre vistas que se solapan.

#### Criterios de Aceptación

1. THE Sidebar SHALL organizar las vistas en grupos lógicos claros con separadores visuales y labels de categoría, siguiendo la estructura profesional de terminales financieras: **Inteligencia** (AI, Neural), **Mercados** (Dashboard, Market Pulse, Screener, Charting, Sector Treemap), **Portafolio** (Watchlist, Alerts, Calendar), **Análisis** (Asset Analysis, Advanced Analysis Hub, GEMA, Dividends, ETFs), **Noticias & Social** (News, Trending, Ideas, Top Investors), **Activos Alternativos** (Crypto, Forex), **Sistema** (Settings).
2. THE Terminal_UI SHALL consolidar la vista "Tiingo Dashboard" dentro de la vista "Dashboard" principal como un tab o sección integrada, eliminando la entrada duplicada del Sidebar, dado que ambas muestran datos de mercado del mismo proveedor.
3. THE Terminal_UI SHALL consolidar "Advanced Analysis Hub" y "GEMA Terminal" en una sola vista "Análisis Avanzado" con tabs internos (GEMA, Multi-Factor, Comparativo), eliminando la redundancia de dos entradas separadas que ofrecen funcionalidad similar.
4. WHEN el usuario accede a la vista "Dashboard", THE Terminal_UI SHALL mostrar un layout tipo bento grid con las secciones más relevantes para un trader: resumen de mercado (índices principales), portfolio (posiciones y P/L), watchlist resumida (top 5 tickers), y noticias recientes, todo en una sola pantalla sin necesidad de navegar a otras vistas para obtener el panorama general.
5. THE Sidebar SHALL mostrar un máximo de 15 items de navegación de primer nivel (excluyendo sub-items de análisis de activo), reduciendo los 23 actuales mediante la consolidación de vistas redundantes y el agrupamiento lógico.
6. WHEN el usuario hace click en un ticker desde cualquier vista (Screener, Watchlist, Dashboard, Trending, News), THE Terminal_UI SHALL navegar a la vista "Asset Analysis" de ese ticker de forma consistente, usando el mismo flujo de navegación en toda la app.
7. THE Sidebar SHALL incluir un indicador visual de "sección activa" que resalte no solo el item individual sino también el grupo al que pertenece, para que el usuario siempre sepa en qué área de la terminal se encuentra.
