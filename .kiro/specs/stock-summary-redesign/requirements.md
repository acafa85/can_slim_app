# Documento de Requisitos — Rediseño Profesional de la Sección de Resumen del Stock

## Introducción

Este documento define los requisitos para un rediseño profesional extremo de la página de detalle/resumen de un activo bursátil en la aplicación Mango. Los problemas actuales incluyen: el selector de pestañas principales es ilegible (el texto activo usa el mismo color que el fondo `bg-mango-primary text-[#2D1B06]`), la organización visual del Financial Snapshot y Price Dynamic carece de jerarquía profesional, y la presentación de datos financieros (Market Data, Wall Street View, Historical Growth, Margins & Returns) necesita mayor coherencia y pulido visual. El rediseño abarca los componentes `AssetAnalysis.tsx` (cabecera, pestañas principales, enrutamiento de contenido) y `AssetOverview.tsx` (Financial Snapshot, gráfico de precios, sub-pestañas).

## Glosario

- **Sistema_Pestañas_Principales**: Componente de navegación horizontal con pestañas (Overview, Key Financials, Financials, KPIs, etc.) ubicado en `AssetAnalysis.tsx`, debajo de la cabecera del activo.
- **Sistema_Sub_Pestañas**: Componente de navegación secundaria con sub-pestañas (Financial Snapshot, Price Dynamic, Peers, About) ubicado en `AssetOverview.tsx`.
- **Cabecera_Activo**: Sección superior de la página de detalle que muestra logo, nombre, ticker, precio, cambio porcentual, rango 52 semanas, fecha de earnings y botones de acción.
- **Panel_Snapshot**: Tarjeta del Financial Snapshot que contiene secciones de Market Data, Wall Street View, Historical Growth, Margins & Returns y Dividends.
- **Panel_Gráfico**: Tarjeta del gráfico Price Dynamic con selector de período temporal.
- **Tema_Mango**: Tema visual con variables CSS definidas en `globals.css` bajo la clase `.mango`, con colores primarios basados en tonos marrones y naranjas.
- **Tema_Default**: Tema visual por defecto (`:root`) con colores primarios basados en tonos índigo y grises neutros.
- **Tema_Dark**: Tema oscuro con variables CSS bajo la clase `.dark`.
- **Tema_System_Dark**: Tema oscuro estilo Gainify con variables CSS bajo la clase `.system-dark`, con acento verde.

## Requisitos

### Requisito 1: Corrección de legibilidad del selector de pestañas principales

**Historia de Usuario:** Como usuario, quiero que las pestañas principales del detalle del activo sean claramente legibles en todos los temas, para poder navegar entre secciones sin esfuerzo visual.

#### Criterios de Aceptación

1. WHEN una pestaña principal está activa, THE Sistema_Pestañas_Principales SHALL renderizar el texto de la pestaña activa con un contraste mínimo de ratio 4.5:1 entre el color del texto y el color de fondo de la pestaña.
2. WHEN una pestaña principal está activa en el Tema_Mango, THE Sistema_Pestañas_Principales SHALL usar `text-white` o `text-mango-text-inverse` como color de texto sobre el fondo `bg-mango-accent`, reemplazando la combinación actual de `bg-mango-primary text-[#2D1B06]`.
3. WHEN una pestaña principal está activa en el Tema_Default, THE Sistema_Pestañas_Principales SHALL usar un fondo de acento (`bg-mango-accent`) con texto inverso (`text-white`) para la pestaña seleccionada.
4. WHEN una pestaña principal está activa en el Tema_Dark, THE Sistema_Pestañas_Principales SHALL mantener contraste legible usando el color de acento como fondo y texto inverso.
5. WHEN una pestaña principal está activa en el Tema_System_Dark, THE Sistema_Pestañas_Principales SHALL mantener contraste legible usando el color de acento como fondo y texto inverso.
6. WHEN una pestaña principal está inactiva, THE Sistema_Pestañas_Principales SHALL mostrar el texto en color secundario (`text-mango-secondary`) con efecto hover que transicione suavemente al color primario.

### Requisito 2: Rediseño de la cabecera del activo

**Historia de Usuario:** Como usuario, quiero que la cabecera del activo tenga un diseño profesional con jerarquía visual clara, para identificar rápidamente la información clave del activo.

#### Criterios de Aceptación

1. THE Cabecera_Activo SHALL organizar la información en tres zonas visuales diferenciadas: identificación del activo (logo, nombre, ticker, exchange) a la izquierda, precio y cambio en el centro, y métricas secundarias (rango 52 semanas, earnings, acciones) a la derecha.
2. THE Cabecera_Activo SHALL mostrar el cambio porcentual del precio con un badge de color semántico: fondo verde suave con texto verde para cambios positivos, y fondo rojo suave con texto rojo para cambios negativos.
3. THE Cabecera_Activo SHALL renderizar la barra de progreso del rango de 52 semanas con un indicador de posición actual claramente visible y etiquetas de mínimo y máximo.
4. WHEN el usuario hace hover sobre los botones de acción (Watchlist, Alerts, Notes), THE Cabecera_Activo SHALL mostrar una transición suave de borde y color de fondo en un máximo de 200ms.
5. THE Cabecera_Activo SHALL usar tipografía con peso `font-black` para el nombre del activo y el precio, y `font-bold` para etiquetas secundarias, manteniendo una escala tipográfica coherente.
6. WHEN la pantalla es menor a 1024px de ancho, THE Cabecera_Activo SHALL reorganizar las tres zonas en un layout vertical apilado sin perder información visible.

### Requisito 3: Rediseño del sistema de sub-pestañas

**Historia de Usuario:** Como usuario, quiero que las sub-pestañas (Financial Snapshot, Price Dynamic, Peers, About) tengan un diseño profesional y consistente con las pestañas principales, para navegar de forma intuitiva.

#### Criterios de Aceptación

1. THE Sistema_Sub_Pestañas SHALL renderizar las sub-pestañas con un indicador visual de pestaña activa usando una línea inferior de color acento (`bg-mango-accent`) de 2px de grosor.
2. WHEN una sub-pestaña está activa, THE Sistema_Sub_Pestañas SHALL mostrar el texto en color primario (`text-mango-primary`) con peso `font-bold`.
3. WHEN una sub-pestaña está inactiva, THE Sistema_Sub_Pestañas SHALL mostrar el texto en color secundario (`text-mango-secondary`) con transición hover suave hacia color primario.
4. THE Sistema_Sub_Pestañas SHALL mantener un espaciado horizontal uniforme de `gap-6` entre sub-pestañas y un padding inferior de `pb-3` para cada botón.

### Requisito 4: Rediseño del panel Financial Snapshot

**Historia de Usuario:** Como usuario, quiero que el panel de Financial Snapshot presente los datos financieros con una organización visual profesional y jerarquía clara, para analizar rápidamente las métricas clave del activo.

#### Criterios de Aceptación

1. THE Panel_Snapshot SHALL organizar las métricas en secciones claramente separadas: Market Data, Wall Street View, Historical 3Y Growth Rate, Margins & Returns, y Dividends.
2. THE Panel_Snapshot SHALL renderizar cada título de sección con tipografía uppercase, tracking amplio, tamaño `text-[10px]`, peso `font-black` y color de acento (`text-mango-accent`).
3. THE Panel_Snapshot SHALL mostrar cada fila de métrica con la etiqueta alineada a la izquierda en color secundario y el valor alineado a la derecha en color primario con peso `font-bold`.
4. WHEN el usuario hace hover sobre una fila de métrica, THE Panel_Snapshot SHALL mostrar un fondo sutil (`bg-mango-bg/30`) con transición suave y un icono de información que aparece con opacidad animada.
5. THE Panel_Snapshot SHALL aplicar colores semánticos a los valores porcentuales: verde (`text-mango-success`) para valores positivos y rojo (`text-mango-error`) para valores negativos en las secciones de crecimiento y márgenes.
6. WHEN el valor de Analyst Rating es "Buy" o equivalente positivo, THE Panel_Snapshot SHALL resaltar el valor en color verde (`text-green-600`).
7. THE Panel_Snapshot SHALL usar bordes redondeados de `rounded-2xl`, borde sutil (`border-mango-border`), sombra ligera (`shadow-sm`) y padding interno de `p-6` para la tarjeta contenedora.

### Requisito 5: Rediseño del panel Price Dynamic

**Historia de Usuario:** Como usuario, quiero que el gráfico de precios tenga un diseño profesional con controles de período claros y visualización optimizada, para analizar la evolución del precio del activo.

#### Criterios de Aceptación

1. THE Panel_Gráfico SHALL renderizar el selector de período temporal (1M, 3M, 6M, 1Y, 3Y, 5Y) con botones compactos dentro de un contenedor con fondo `bg-mango-bg` y bordes redondeados.
2. WHEN un período está seleccionado, THE Panel_Gráfico SHALL resaltar el botón activo con fondo blanco, sombra sutil y texto en color primario.
3. THE Panel_Gráfico SHALL renderizar el gráfico de línea con un trazo de 2px de grosor en color de acento, sin puntos visibles en la línea, y con un punto activo de radio 5px al hacer hover.
4. THE Panel_Gráfico SHALL mostrar el tooltip del gráfico con bordes redondeados de `12px`, sin borde visible, y con sombra suave.
5. THE Panel_Gráfico SHALL ocupar un mínimo de 400px de altura en el layout de Financial Snapshot y 500px en la vista dedicada de Price Dynamic.
6. THE Panel_Gráfico SHALL usar ejes con tipografía de 10px, color gris secundario, sin líneas de eje visibles, y con grid horizontal punteado sutil.

### Requisito 6: Compatibilidad multi-tema

**Historia de Usuario:** Como usuario, quiero que el rediseño funcione correctamente en todos los temas disponibles (Default, Mango, Dark, System Dark), para tener una experiencia visual consistente independientemente del tema seleccionado.

#### Criterios de Aceptación

1. THE Sistema_Pestañas_Principales SHALL usar exclusivamente variables CSS de tema (`var(--mango-*)`) y clases de Tailwind basadas en el sistema de tokens (`text-mango-*`, `bg-mango-*`, `border-mango-*`) en lugar de colores hardcodeados.
2. THE Cabecera_Activo SHALL usar exclusivamente variables CSS de tema para todos los colores de texto, fondo y borde, excepto los colores semánticos de cambio de precio (verde/rojo) que pueden usar clases de Tailwind estándar.
3. WHEN el tema activo es Tema_System_Dark, THE Sistema_Pestañas_Principales SHALL respetar las sobrecargas de color definidas en `globals.css` para la clase `.system-dark`.
4. THE Panel_Snapshot SHALL renderizar correctamente en los cuatro temas sin colores hardcodeados que rompan la legibilidad.
5. THE Panel_Gráfico SHALL adaptar los colores del gráfico (línea, grid, ejes, tooltip) al tema activo usando variables CSS o clases de tema.

### Requisito 7: Diseño responsivo

**Historia de Usuario:** Como usuario, quiero que la página de detalle del activo se adapte correctamente a diferentes tamaños de pantalla, para poder analizar activos desde cualquier dispositivo.

#### Criterios de Aceptación

1. WHEN el ancho de pantalla es menor a 768px, THE Panel_Snapshot y THE Panel_Gráfico SHALL apilarse verticalmente en una sola columna.
2. WHEN el ancho de pantalla es mayor o igual a 1280px, THE Panel_Snapshot y THE Panel_Gráfico SHALL mostrarse en un layout de 3 columnas (1 para snapshot, 2 para gráfico) usando `xl:grid-cols-3`.
3. THE Sistema_Pestañas_Principales SHALL ser horizontalmente scrollable con scrollbar oculto (`hide-scrollbar`) cuando las pestañas excedan el ancho disponible.
4. WHEN el ancho de pantalla es menor a 640px, THE Cabecera_Activo SHALL ocultar la sección de After-hours Price y la fecha de Next Earnings.
5. WHEN el ancho de pantalla es menor a 1024px, THE Cabecera_Activo SHALL ocultar la barra de rango de 52 semanas.
