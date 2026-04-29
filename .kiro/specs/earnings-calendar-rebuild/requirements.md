# Documento de Requisitos — Reconstrucción del Calendario de Earnings

## Introducción

El calendario de earnings actual del terminal Mango está roto porque depende del campo `nextEarningsDate` de Tiingo Fundamentals Daily, el cual frecuentemente retorna `None`. Este feature reconstruye el calendario de earnings desde cero, inspirado en el diseño de Gainify, con una estrategia robusta de obtención de fechas de earnings basada en las fechas históricas de reportes trimestrales de Tiingo Fundamentals Statements y un mecanismo de estimación de próximas fechas. El frontend se rediseña con vista semanal de 5 días (Lun-Vie), secciones BMO/AMC, barra de estadísticas, navegación por fechas, modos de vista, búsqueda y filtros avanzados.

## Glosario

- **Calendario_Earnings**: Componente principal del frontend que muestra los reportes de ganancias organizados por fecha en formato de calendario semanal.
- **Motor_Estimacion**: Servicio backend que calcula las fechas estimadas de próximos reportes de earnings a partir de datos históricos de Tiingo Fundamentals Statements.
- **Endpoint_Earnings**: Ruta FastAPI `/api/v1/calendar/earnings` que sirve los datos del calendario al frontend.
- **Endpoint_Detalle**: Ruta FastAPI `/api/v1/calendar/earnings/{symbol}` que sirve datos detallados de un símbolo específico.
- **BMO**: Before Market Open — reporte publicado antes de la apertura del mercado.
- **AMC**: After Market Close — reporte publicado después del cierre del mercado.
- **Tarjeta_Accion**: Componente visual que representa una acción dentro de una celda del calendario, mostrando logo, símbolo, nombre y métricas clave.
- **Barra_Estadisticas**: Componente que muestra conteos agregados (total eventos, BMO, AMC, beats, misses) en la parte superior del calendario.
- **Panel_Filtros**: Componente de filtros avanzados que permite filtrar por capitalización de mercado, sector y tipo de reporte.
- **Cache_Earnings**: Caché en memoria del backend que almacena resultados del calendario para evitar llamadas redundantes a Tiingo.
- **Tiingo_Statements**: Endpoint de Tiingo `/tiingo/fundamentals/{ticker}/statements` que retorna datos históricos de estados financieros trimestrales y anuales.
- **Tiingo_Daily**: Endpoint de Tiingo `/tiingo/fundamentals/{ticker}/daily` que retorna métricas diarias como marketCap, peRatio, eps.
- **Tiingo_Meta**: Endpoint de Tiingo `/tiingo/fundamentals/meta` que retorna metadatos de tickers incluyendo sector, industria y `statementLastUpdated`.

## Requisitos

### Requisito 1: Estimación robusta de fechas de earnings

**Historia de Usuario:** Como trader, quiero que el calendario muestre fechas de earnings confiables, para no depender de un campo que frecuentemente está vacío.

#### Criterios de Aceptación

1. WHEN el Motor_Estimacion recibe un ticker, THE Motor_Estimacion SHALL extraer las fechas de los últimos 8 reportes trimestrales del Tiingo_Statements endpoint para ese ticker.
2. WHEN el Motor_Estimacion tiene al menos 2 fechas históricas de reportes trimestrales, THE Motor_Estimacion SHALL calcular el intervalo promedio entre reportes consecutivos y proyectar la próxima fecha estimada sumando ese intervalo a la fecha del reporte más reciente.
3. IF el Tiingo_Statements endpoint retorna menos de 2 reportes trimestrales para un ticker, THEN THE Motor_Estimacion SHALL marcar ese ticker con estado "sin_datos" y excluirlo del calendario.
4. WHEN el Motor_Estimacion calcula una fecha estimada que cae en sábado o domingo, THE Motor_Estimacion SHALL ajustar la fecha al viernes anterior.
5. THE Motor_Estimacion SHALL clasificar cada reporte estimado como BMO o AMC basándose en el patrón histórico del ticker (si los reportes anteriores se publicaron consistentemente en horario BMO o AMC según datos disponibles), o como "TBD" si no hay patrón claro.
6. FOR ALL tickers con al menos 4 reportes trimestrales históricos, parsear las fechas y luego recalcular la estimación SHALL producir la misma fecha estimada (propiedad de idempotencia).

### Requisito 2: Endpoint de calendario de earnings mejorado

**Historia de Usuario:** Como desarrollador frontend, quiero un endpoint que retorne datos de earnings organizados por fecha con información enriquecida, para poder renderizar el calendario correctamente.

#### Criterios de Aceptación

1. WHEN el frontend solicita `GET /api/v1/calendar/earnings` con parámetros `start` y `end` (formato YYYY-MM-DD), THE Endpoint_Earnings SHALL retornar un JSON con los earnings estimados dentro de ese rango de fechas.
2. THE Endpoint_Earnings SHALL incluir para cada entrada: `symbol`, `name`, `estimated_date`, `hour` (BMO, AMC o TBD), `marketCap`, `sector`, `industry`, `eps` (último conocido), `price` (último precio), `change_pct` (cambio porcentual del día).
3. WHEN el Endpoint_Earnings recibe un parámetro `filter` con valor "largecap", THE Endpoint_Earnings SHALL retornar únicamente tickers con marketCap superior a 10 mil millones USD.
4. WHEN el Endpoint_Earnings recibe un parámetro `sector`, THE Endpoint_Earnings SHALL retornar únicamente tickers del sector especificado.
5. WHEN el Endpoint_Earnings recibe un parámetro `search`, THE Endpoint_Earnings SHALL filtrar resultados por coincidencia parcial en símbolo, nombre de empresa o sector (búsqueda case-insensitive).
6. THE Cache_Earnings SHALL almacenar los resultados del Endpoint_Earnings durante 15 minutos para evitar llamadas redundantes a Tiingo.
7. IF la llamada a Tiingo falla para un ticker individual, THEN THE Endpoint_Earnings SHALL omitir ese ticker del resultado sin afectar los demás tickers.
8. THE Endpoint_Earnings SHALL retornar los resultados ordenados por `marketCap` descendente como orden predeterminado.

### Requisito 3: Endpoint de detalle de earnings por símbolo

**Historia de Usuario:** Como trader, quiero ver información detallada de earnings de una acción específica, para analizar su historial de sorpresas y métricas fundamentales.

#### Criterios de Aceptación

1. WHEN el frontend solicita `GET /api/v1/calendar/earnings/{symbol}`, THE Endpoint_Detalle SHALL retornar datos detallados del símbolo incluyendo: nombre, sector, industria, fecha estimada del próximo reporte, historial de los últimos 8 trimestres con EPS reportado y revenue reportado.
2. WHEN el Endpoint_Detalle obtiene datos de income statements trimestrales, THE Endpoint_Detalle SHALL extraer los campos `eps` y `revenue` de cada trimestre y organizarlos cronológicamente.
3. THE Endpoint_Detalle SHALL incluir métricas de la empresa: marketCap, peRatio, roe, revenueGrowth obtenidas del Tiingo_Daily endpoint.
4. IF el símbolo solicitado no existe en Tiingo, THEN THE Endpoint_Detalle SHALL retornar un error HTTP 404 con mensaje descriptivo en español.

### Requisito 4: Vista semanal del calendario (5 días)

**Historia de Usuario:** Como trader, quiero ver los earnings organizados en una vista semanal de lunes a viernes, para planificar mis operaciones de la semana.

#### Criterios de Aceptación

1. THE Calendario_Earnings SHALL mostrar una grilla de 5 columnas representando los días de lunes a viernes de la semana seleccionada.
2. THE Calendario_Earnings SHALL mostrar en el encabezado de cada columna el nombre del día, número de fecha y mes abreviado (ejemplo: "LUN 21 ABR").
3. WHEN el usuario hace clic en la flecha de navegación derecha, THE Calendario_Earnings SHALL avanzar a la siguiente semana y cargar los datos correspondientes.
4. WHEN el usuario hace clic en la flecha de navegación izquierda, THE Calendario_Earnings SHALL retroceder a la semana anterior y cargar los datos correspondientes.
5. THE Calendario_Earnings SHALL mostrar el rango de fechas de la semana actual en formato "DD MMM - DD MMM" (ejemplo: "21 ABR - 25 ABR") entre las flechas de navegación.
6. WHILE el Calendario_Earnings está cargando datos, THE Calendario_Earnings SHALL mostrar un esqueleto de carga animado (skeleton) en lugar de contenido vacío.

### Requisito 5: Secciones BMO y AMC por día

**Historia de Usuario:** Como trader, quiero distinguir visualmente los reportes antes y después del mercado, para saber cuándo se publica cada reporte.

#### Criterios de Aceptación

1. THE Calendario_Earnings SHALL dividir cada columna de día en dos secciones: BMO (parte superior) y AMC (parte inferior).
2. THE Calendario_Earnings SHALL aplicar un fondo de color ámbar/dorado a la sección BMO y un fondo de color azul/índigo a la sección AMC.
3. WHEN una sección BMO o AMC no tiene reportes para un día, THE Calendario_Earnings SHALL mostrar el texto "SIN REPORTES" centrado en esa sección.
4. THE Tarjeta_Accion SHALL mostrar el logo de la empresa, el símbolo del ticker y el nombre abreviado de la empresa.
5. WHEN el usuario hace clic en una Tarjeta_Accion, THE Calendario_Earnings SHALL abrir un panel de detalle con la información del Endpoint_Detalle para ese símbolo.

### Requisito 6: Barra de estadísticas resumidas

**Historia de Usuario:** Como trader, quiero ver un resumen rápido de los eventos de la semana, para tener una visión general sin revisar cada día.

#### Criterios de Aceptación

1. THE Barra_Estadisticas SHALL mostrar los siguientes conteos para la semana visible: total de EVENTOS, cantidad BMO, cantidad AMC, cantidad BEATS (eps_actual > eps estimado), cantidad MISSES (eps_actual < eps estimado).
2. WHEN los datos de la semana cambian (por navegación o filtro), THE Barra_Estadisticas SHALL recalcular y actualizar los conteos inmediatamente.
3. THE Barra_Estadisticas SHALL posicionarse en la parte superior del calendario, debajo de la barra de navegación.

### Requisito 7: Modos de vista alternativos

**Historia de Usuario:** Como trader, quiero cambiar entre vistas de día, semana, mes y trimestre, para analizar earnings en diferentes horizontes temporales.

#### Criterios de Aceptación

1. THE Calendario_Earnings SHALL ofrecer 4 botones de modo de vista: DÍA, SEMANA, MES, TRIMESTRE.
2. WHEN el usuario selecciona el modo DÍA, THE Calendario_Earnings SHALL mostrar una lista detallada de earnings para un solo día con secciones BMO y AMC expandidas.
3. WHEN el usuario selecciona el modo SEMANA, THE Calendario_Earnings SHALL mostrar la grilla de 5 columnas (lunes a viernes) descrita en el Requisito 4.
4. WHEN el usuario selecciona el modo MES, THE Calendario_Earnings SHALL mostrar un calendario mensual con indicadores de cantidad de earnings por día.
5. WHEN el usuario selecciona el modo TRIMESTRE, THE Calendario_Earnings SHALL mostrar un resumen de 3 meses con los earnings agrupados por semana.
6. THE Calendario_Earnings SHALL resaltar visualmente el botón del modo de vista activo.

### Requisito 8: Búsqueda y filtros avanzados

**Historia de Usuario:** Como trader, quiero buscar acciones específicas y filtrar por criterios como capitalización o sector, para encontrar rápidamente los earnings que me interesan.

#### Criterios de Aceptación

1. THE Calendario_Earnings SHALL incluir un campo de búsqueda que filtre los resultados por símbolo, nombre de empresa o sector.
2. WHEN el usuario escribe en el campo de búsqueda, THE Calendario_Earnings SHALL filtrar los resultados en tiempo real con un debounce de 300 milisegundos.
3. THE Panel_Filtros SHALL incluir filtros por rango de capitalización de mercado: Mega Cap (>200B), Large Cap (>10B), Mid Cap (>2B), Small Cap (<2B).
4. THE Panel_Filtros SHALL incluir filtros por sector: Tecnología, Finanzas, Salud, Consumo, Energía, Industrial, Comunicaciones, Materiales, Utilidades, Inmobiliario.
5. THE Panel_Filtros SHALL incluir un toggle "Solo Large Cap" que filtre tickers con marketCap superior a 10 mil millones USD.
6. WHEN el usuario aplica filtros, THE Calendario_Earnings SHALL enviar los parámetros de filtro al Endpoint_Earnings y actualizar la vista con los resultados filtrados.

### Requisito 9: Botones de acción del calendario

**Historia de Usuario:** Como trader, quiero acciones rápidas como refrescar datos, descargar el calendario y gestionar notificaciones, para interactuar eficientemente con el calendario.

#### Criterios de Aceptación

1. THE Calendario_Earnings SHALL incluir un botón de refresco que recargue los datos del Endpoint_Earnings ignorando la caché del frontend.
2. WHEN el usuario hace clic en el botón de refresco, THE Calendario_Earnings SHALL mostrar un indicador de carga rotatorio durante la recarga.
3. THE Calendario_Earnings SHALL incluir un botón de descarga que exporte los earnings visibles en formato CSV con columnas: símbolo, nombre, fecha, hora (BMO/AMC), sector, marketCap, EPS.
4. THE Calendario_Earnings SHALL incluir un botón de filtros que abra el Panel_Filtros como un modal o panel lateral.

### Requisito 10: Internacionalización en español

**Historia de Usuario:** Como usuario hispanohablante, quiero que toda la interfaz del calendario esté en español, para una experiencia nativa en mi idioma.

#### Criterios de Aceptación

1. THE Calendario_Earnings SHALL mostrar todos los textos de la interfaz en español: nombres de días (LUN, MAR, MIÉ, JUE, VIE), meses abreviados (ENE, FEB, MAR, ABR, MAY, JUN, JUL, AGO, SEP, OCT, NOV, DIC), etiquetas de botones y mensajes.
2. THE Calendario_Earnings SHALL utilizar el sistema de internacionalización existente (`useLanguage` context) para las traducciones.
3. THE Barra_Estadisticas SHALL mostrar las etiquetas en español: EVENTOS, BMO, AMC, BEATS, MISSES.
4. WHEN una sección no tiene reportes, THE Calendario_Earnings SHALL mostrar "SIN REPORTES" en español.
