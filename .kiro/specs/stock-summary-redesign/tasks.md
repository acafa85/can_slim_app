# Tareas de Implementación — Rediseño Profesional de la Sección de Resumen del Stock

## Tarea 1: Corregir legibilidad del selector de pestañas principales
- [x] 1.1 En `AssetAnalysis.tsx`, cambiar las clases de la pestaña activa de `bg-mango-primary text-[#2D1B06]` a `bg-mango-accent text-mango-text-inverse shadow-sm`
- [x] 1.2 Actualizar las clases de pestañas inactivas a `text-mango-secondary hover:text-mango-primary hover:bg-mango-bg/50`
- [x] 1.3 Verificar visualmente la legibilidad en los 4 temas (Default, Mango, Dark, System Dark)

## Tarea 2: Aplicar compatibilidad multi-tema a la cabecera del activo
- [x] 2.1 En `AssetAnalysis.tsx`, reemplazar `bg-white` del contenedor de la cabecera por `bg-mango-card`
- [x] 2.2 Reemplazar `bg-white` de los botones de acción (Watchlist, Alerts, Notes) por `bg-mango-card`
- [x] 2.3 Agregar clases responsivas: `sm:hidden` para After-hours Price y Next Earnings en pantallas < 640px, y `lg:hidden` para la barra de rango 52 semanas en pantallas < 1024px
- [x] 2.4 Asegurar que la transición hover de los botones de acción use `transition-all duration-200`

## Tarea 3: Aplicar compatibilidad multi-tema al panel Financial Snapshot
- [x] 3.1 En `AssetOverview.tsx`, reemplazar `bg-white` del contenedor del Financial Snapshot por `bg-mango-card`
- [x] 3.2 Agregar lógica de colores semánticos al componente `MetricRow` para valores porcentuales: `text-mango-success` para positivos y `text-mango-error` para negativos
- [x] 3.3 Mejorar la prop `highlight` del `MetricRow` para detectar valores "Buy"/"Strong Buy" (verde) vs "Sell" (rojo) en Analyst Rating

## Tarea 4: Aplicar compatibilidad multi-tema al panel Price Dynamic
- [x] 4.1 En `AssetOverview.tsx`, reemplazar `bg-white` de los contenedores del gráfico por `bg-mango-card`
- [x] 4.2 Reemplazar el color hardcodeado del trazo del gráfico `stroke="#6366f1"` por `var(--mango-accent)`
- [x] 4.3 Reemplazar colores hardcodeados del grid (`stroke="#f0f0f0"`) por `var(--mango-border)`, ejes (`fill: "#82839b"`) por `var(--mango-secondary)`, y tooltip background por `var(--mango-card)`
- [x] 4.4 Reemplazar `bg-white` del botón activo del selector de período por `bg-mango-card`

## Tarea 5: Aplicar compatibilidad multi-tema a secciones restantes
- [x] 5.1 En `AssetOverview.tsx`, reemplazar `bg-white` en las tarjetas de Peers por `bg-mango-card`
- [x] 5.2 Reemplazar `bg-white` en la sección About por `bg-mango-card`

## Tarea 6: Escribir tests unitarios
- [x] 6.1 Escribir test que verifique que la pestaña activa renderiza con `bg-mango-accent` y `text-mango-text-inverse` en lugar de `bg-mango-primary` y `text-[#2D1B06]`
- [x] 6.2 Escribir test que verifique que los contenedores principales usan `bg-mango-card` en lugar de `bg-white` hardcodeado
