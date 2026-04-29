# Documento de Diseño — Rediseño Profesional de la Sección de Resumen del Stock

## Visión General

Este diseño aborda el rediseño visual y funcional de la página de detalle de activos bursátiles en la aplicación Mango. El problema principal es un bug de legibilidad en las pestañas principales (`bg-mango-primary text-[#2D1B06]` produce texto invisible en el tema Mango, donde ambos valores resuelven a `#2D1B06`). Además, se mejora la jerarquía visual del Financial Snapshot, Price Dynamic, cabecera del activo y sistema de sub-pestañas, asegurando compatibilidad con los cuatro temas (Default, Mango, Dark, System Dark).

Los cambios se concentran en dos archivos de componentes (`AssetAnalysis.tsx` y `AssetOverview.tsx`) y no requieren cambios en la lógica de negocio, APIs ni modelos de datos.

## Arquitectura

La arquitectura existente se mantiene sin cambios. La aplicación usa:

- **Next.js** con App Router y componentes cliente (`"use client"`)
- **Tailwind CSS** con sistema de tokens de tema (`mango-*`) definidos como variables CSS en `globals.css`
- **Cuatro temas**: `:root` (Default), `.mango`, `.dark`, `.system-dark` — cada uno redefine las variables `--mango-*`
- **Recharts** para gráficos de precios
- **Lucide React** para iconografía

```mermaid
graph TD
    A[AssetAnalysis.tsx] -->|Cabecera + Pestañas Principales| B[Header Premium]
    A -->|Enrutamiento de contenido| C[AssetOverview.tsx]
    C -->|Sub-pestañas| D[Financial Snapshot]
    C -->|Sub-pestañas| E[Price Dynamic]
    C -->|Sub-pestañas| F[Peers]
    C -->|Sub-pestañas| G[About]
    H[globals.css] -->|Variables CSS| A
    H -->|Variables CSS| C
    I[tailwind.config.ts] -->|Tokens mango-*| A
    I -->|Tokens mango-*| C
```

### Decisión de Diseño: Solo Clases de Tema

Todos los colores hardcodeados se reemplazan por tokens del sistema de temas (`text-mango-*`, `bg-mango-*`, `border-mango-*`). Esto garantiza que los cuatro temas funcionen correctamente sin overrides CSS adicionales. La única excepción son los colores semánticos de precio (verde/rojo) que usan clases estándar de Tailwind (`text-green-600`, `text-red-600`, `bg-green-50`, `bg-red-50`).

## Componentes e Interfaces

### 1. Sistema de Pestañas Principales (AssetAnalysis.tsx)

**Problema actual**: La pestaña activa usa `bg-mango-primary text-[#2D1B06]`. En el tema Mango, `--mango-primary` es `#2D1B06`, resultando en texto invisible (mismo color fondo y texto).

**Solución**: Cambiar la pestaña activa a `bg-mango-accent text-white` (o `text-mango-text-inverse`). Esto produce:
- **Default**: fondo índigo (`#6366F1`) + texto blanco ✓
- **Mango**: fondo naranja (`#FF8C00`) + texto blanco ✓
- **Dark**: fondo naranja claro (`#FFB347`) + texto oscuro (`#1A0F00`) ✓
- **System Dark**: fondo verde (`#22C55E`) + texto oscuro (`#0B0E14`) ✓

Para el tema Dark y System Dark, `text-mango-text-inverse` resuelve al color de fondo oscuro, lo cual mantiene contraste adecuado sobre el acento claro.

**Cambio de clases**:
```
// ANTES (bug)
bg-mango-primary text-[#2D1B06]

// DESPUÉS (fix)
bg-mango-accent text-mango-text-inverse shadow-sm
```

Pestañas inactivas: `text-mango-secondary hover:text-mango-primary hover:bg-mango-bg/50`

### 2. Cabecera del Activo (AssetAnalysis.tsx)

**Mejoras**:
- Fondo: cambiar `bg-white` hardcodeado a `bg-mango-card` para compatibilidad multi-tema
- Tipografía: mantener `font-black` para nombre y precio, `font-bold` para etiquetas secundarias
- Badge de cambio de precio: mantener colores semánticos (`bg-green-50 text-green-600` / `bg-red-50 text-red-600`)
- Botones de acción: cambiar `bg-white` a `bg-mango-card` y agregar `hover:border-mango-accent hover:bg-mango-bg` con `transition-all duration-200`
- Barra de rango 52 semanas: mantener diseño actual, es correcto
- Layout responsivo: ya usa `flex-col xl:flex-row`, agregar `lg:hidden` para rango 52 semanas en pantallas < 1024px y `sm:hidden` para after-hours y earnings en < 640px

### 3. Sistema de Sub-Pestañas (AssetOverview.tsx)

**Estado actual**: Ya implementa correctamente el indicador de línea inferior con `bg-mango-accent`. Solo necesita ajustes menores:
- Agregar `gap-6` explícito (ya presente)
- Asegurar `pb-3` en cada botón (ya presente)
- Mantener `font-bold` para activa y `text-mango-secondary` para inactiva

### 4. Panel Financial Snapshot (AssetOverview.tsx)

**Mejoras**:
- Tarjeta contenedora: cambiar `bg-white` a `bg-mango-card` y mantener `rounded-2xl border border-mango-border shadow-sm p-6`
- Títulos de sección (`SectionTitle`): ya usa `text-[10px] font-black uppercase tracking-widest text-mango-accent` — correcto
- Filas de métricas (`MetricRow`): ya implementa hover con `hover:bg-mango-bg/30` e icono Info con opacidad animada — correcto
- Colores semánticos: agregar lógica condicional en `MetricRow` para valores porcentuales en secciones de crecimiento y márgenes, usando `text-mango-success` para positivos y `text-mango-error` para negativos
- Analyst Rating: ya usa `highlight` prop con `text-green-600` — extender para detectar "Buy"/"Strong Buy" vs "Sell"

### 5. Panel Price Dynamic (AssetOverview.tsx)

**Mejoras**:
- Tarjeta contenedora: cambiar `bg-white` a `bg-mango-card`
- Selector de período: ya usa `bg-mango-bg` con botón activo `bg-white shadow-sm` — cambiar `bg-white` a `bg-mango-card`
- Gráfico: reemplazar color hardcodeado `stroke="#6366f1"` por `var(--mango-accent)` para adaptarse al tema activo
- Grid: reemplazar `stroke="#f0f0f0"` por `var(--mango-border)` 
- Ejes: reemplazar `fill: "#82839b"` por `var(--mango-secondary)`
- Tooltip: agregar `background: var(--mango-card)` al contentStyle
- Alturas: mantener `h-[400px]` en snapshot y `h-[500px]` en vista dedicada (ya correcto)

## Modelos de Datos

No se requieren cambios en modelos de datos. Las interfaces `HeaderData`, `FinancialSnapshot`, `OverviewData` y `AnalysisData` permanecen sin modificaciones. Todos los cambios son puramente visuales (clases CSS y props de estilo).

## Manejo de Errores

No se introducen nuevos flujos de error. Los componentes mantienen sus estados de carga (`Loader2`) y fallbacks existentes. El componente `StockLogo` ya maneja errores de carga de imagen con fallback a letra del ticker.

## Estrategia de Testing

### Evaluación de Property-Based Testing

Property-Based Testing (PBT) **no es aplicable** para este feature por las siguientes razones:

1. **UI rendering y layout**: Todos los cambios son modificaciones de clases CSS/Tailwind en componentes React. No hay funciones puras, transformaciones de datos, ni lógica de negocio nueva.
2. **Sin variación significativa de inputs**: Los cambios son determinísticos — una clase CSS produce siempre el mismo resultado visual.
3. **Sin propiedades universales cuantificables**: No se puede formular un "para todo X, la propiedad P(X) se cumple" significativo sobre cambios de estilo.

### Estrategia Recomendada

1. **Tests unitarios con ejemplos** (Jest + React Testing Library):
   - Verificar que la pestaña activa renderiza con las clases correctas (`bg-mango-accent text-mango-text-inverse`) en lugar de las clases con bug
   - Verificar que las pestañas inactivas usan `text-mango-secondary`
   - Verificar que los contenedores usan `bg-mango-card` en lugar de `bg-white`
   - Verificar que el componente `MetricRow` aplica colores semánticos a valores porcentuales

2. **Tests de snapshot** (Jest):
   - Capturar snapshots de `AssetAnalysis` header y tabs
   - Capturar snapshots de `AssetOverview` Financial Snapshot y Price Dynamic

3. **Tests visuales manuales**:
   - Verificar legibilidad de pestañas en los 4 temas
   - Verificar jerarquía visual del Financial Snapshot
   - Verificar responsividad en breakpoints clave (640px, 768px, 1024px, 1280px)

4. **Tests de regresión visual** (opcional, si se configura Chromatic/Percy):
   - Comparar screenshots antes/después del rediseño en cada tema
