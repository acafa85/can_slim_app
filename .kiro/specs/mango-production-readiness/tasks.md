# Implementation Plan: Mango Production Readiness (Phase 2)

## Overview

This plan transforms Mango Terminal from a functional prototype to production-quality software across three axes: UI/UX professional overhaul, data robustness with Tiingo API optimization, and complete user experience (theme switching, i18n, view consolidation). Tasks are ordered for logical dependency: backend utilities first, then frontend infrastructure, then view-by-view integration, then testing.

## Tasks

- [x] 1. Backend utilities and middleware
  - [x] 1.1 Create `backend/api/sanitizers.py` with `sanitize_float` and `sanitize_ticker` functions
    - `sanitize_float`: convert NaN/Infinity to None for safe JSON serialization
    - `sanitize_ticker`: strip + uppercase + limit to 10 chars + remove invalid characters
    - _Requirements: 16.4, 16.5_

  - [x] 1.2 Create `backend/api/rate_limiter.py` with `TiingoRateLimiter` class
    - Async lock-based rate limiter with configurable delay via `TIINGO_RL_DELAY` env var (default 50ms)
    - Singleton `tiingo_limiter` instance for global use
    - _Requirements: 6.5_

  - [x] 1.3 Create `backend/api/middleware.py` with `RequestLoggingMiddleware`
    - Generate short request ID (uuid[:8]) per request
    - Log method, path, status code, and elapsed time in ms at INFO level
    - Attach `X-Request-ID` response header
    - Register middleware in `backend/main.py`
    - _Requirements: 12.2, 12.4, 12.5_

  - [x] 1.4 Enhance `backend/api/cache_warmer.py` with stale fallback support
    - Add `get_cached_with_age(category)` returning `(data, age_seconds)`
    - Implement stale threshold logic: serve data < 30 min old with `stale: true` flag
    - Add `X-Data-Age` header support for stale responses
    - _Requirements: 7.3, 13.2, 13.3, 13.5_

  - [x] 1.5 Update `backend/api/routers/market.py` to use fallback cascade
    - Integrate rate limiter for Tiingo calls
    - Implement: cache fresh → Tiingo call → cache stale → 503 pattern
    - Use `sanitize_float` on all numeric outputs
    - Return `stale: true` and `X-Data-Age` header when serving stale data
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.7_

  - [x] 1.6 Update `backend/api/routers/tiingo.py` to use rate limiter and sanitizers
    - Wrap all Tiingo calls with `tiingo_limiter.acquire()`
    - Apply `sanitize_ticker` to all ticker inputs
    - Apply `sanitize_float` to all numeric response fields
    - Add timeout handling (20s) mapped to HTTP 504
    - _Requirements: 6.1, 6.5, 7.2, 16.4, 16.5_

  - [x] 1.7 Replace all `print()` statements with proper `logging` calls across backend
    - Audit all backend files for print statements
    - Replace with appropriate log levels (INFO for operations, ERROR for exceptions)
    - Configure log format: `[%(asctime)s] %(levelname)s %(name)s [%(request_id)s] %(message)s`
    - _Requirements: 12.1, 12.3, 12.5_

  - [x] 1.8 Write property tests for backend sanitizers and rate limiter
    - **Property 3: Sanitización de floats (NaN/Infinity → null)** — test `sanitize_float` with hypothesis `st.floats(allow_nan=True, allow_infinity=True)` and `st.none()`
    - **Validates: Requirements 16.5**
    - **Property 6: Rate limiter enforza delay mínimo** — test sequential `acquire()` calls and verify gaps >= configured delay
    - **Validates: Requirements 6.5**
    - **Property 2 (backend): Sanitización de tickers** — test `sanitize_ticker` with `st.text(min_size=0, max_size=50)`
    - **Validates: Requirements 16.1, 16.4**

- [x] 2. Checkpoint — Backend utilities
  - Ensure all tests pass, ask the user if questions arise.

- [x] 3. Frontend infrastructure and utilities
  - [x] 3.1 Create `frontend/src/lib/formatters.ts` with locale-aware formatting functions
    - `formatPrice(value, language, decimals)`: 2 decimals, locale-correct separators (ES: `1.234,56` / EN: `1,234.56`)
    - `formatPercent(value, language)`: 2 decimals + `%` symbol
    - `formatMarketCap(value, language)`: abbreviated suffixes (K, M, B, T)
    - `formatVolume(value, language)`: thousands separators
    - `sanitizeNaN(value)`: convert NaN/null to safe display value
    - _Requirements: 2.5, 2.6, 19.5_

  - [x] 3.2 Create `frontend/src/lib/tickerSanitizer.ts`
    - `sanitizeTicker(input)`: remove non-alphanumeric except `.` and `-`, limit to 10 chars, uppercase, trim
    - _Requirements: 16.1, 16.4_

  - [x] 3.3 Create `frontend/src/types/chart.ts` and `frontend/src/types/theme.ts` TypeScript interfaces
    - `ChartPoint`, `ChartResponse` interfaces matching backend Pydantic schemas
    - `ThemeMode`, `ResolvedTheme`, `ThemeConfig` types
    - Expand `frontend/src/types/market.ts` with `QuoteData`, `QuoteErrorEntry`, `QuotesResponse`, `StaleWrapper`
    - _Requirements: 8.1, 8.2, 8.3, 8.4_

  - [x] 3.4 Enhance `frontend/src/components/Skeleton.tsx` with variants
    - Add `variant` prop: `text`, `rect`, `circle`, `chart`, `table-row`
    - Add `rows` prop for `table-row` variant
    - Implement consistent shimmer animation (gradient left-to-right)
    - _Requirements: 11.1, 11.2, 11.3_

  - [x] 3.5 Write property tests for formatters and tickerSanitizer
    - **Property 1: Formateo numérico financiero consistente** — test `formatPrice` with `fc.double` and `fc.constantFrom("en", "es")`
    - **Validates: Requirements 2.5, 2.6, 19.5**
    - **Property 2: Sanitización de tickers** — test `sanitizeTicker` with `fc.string({ minLength: 0, maxLength: 50 })`
    - **Validates: Requirements 16.1, 16.4**

- [x] 4. Theme system overhaul
  - [x] 4.1 Update `frontend/src/app/globals.css` with differentiated light theme variables
    - Redefine `:root` (light mode) with: `--mango-bg: #F5F6FA`, `--mango-card: #FFFFFF`, `--mango-primary: #1A1B2E`, `--mango-sidebar: #FAFBFC`, `--mango-border: rgba(0,0,0,0.08)`, `--mango-accent: #00C77B`, `--mango-text: #1A1B2E`, `--mango-text-muted: #6B6D8A`, `--mango-text-inverse: #FFFFFF`, `--mango-card-elevated: #F0F1F5`, `--mango-error: #E5334E`
    - Keep `.dark` block with current dark values unchanged
    - Add `body` transition for smooth theme switching
    - _Requirements: 18.1, 18.5, 18.6, 18.7_

  - [x] 4.2 Update `frontend/src/components/LayoutContent.tsx` to use CSS variables instead of hardcoded dark colors
    - Replace all hardcoded `bg-[#050509]`, `bg-[#0a0a0f]`, `text-white`, `border-white/5` etc. with `bg-mango-bg`, `bg-mango-card`, `text-mango-primary`, `border-mango-border` Tailwind classes
    - Ensure sidebar, header, and main content area all respond to theme changes via CSS variables
    - _Requirements: 18.2, 18.7_

  - [x] 4.3 Verify `frontend/src/context/ThemeContext.tsx` handles light/dark/system correctly
    - Ensure `applyTheme` adds/removes `.dark` class on `<html>` element
    - Verify `matchMedia` listener updates theme when system preference changes
    - Ensure no FOUC (flash of unstyled content) on page load
    - _Requirements: 18.2, 18.3, 18.4_

  - [x] 4.4 Write property tests for theme system
    - **Property 8: Variables CSS diferenciadas entre temas** — verify `:root` and `.dark` have different values for key variables
    - **Validates: Requirements 18.1**
    - **Property 9: Persistencia round-trip de configuración** — test save/load of theme, language, sidebar preferences
    - **Validates: Requirements 4.5, 18.4, 19.6**

- [x] 5. Internationalization expansion
  - [x] 5.1 Expand `frontend/src/translations/index.ts` from ~80 to ~400+ keys
    - Add categories: Navigation, Dashboard, Screener, Watchlist, Calendar, Trending, Ideas, Top Investors, Mango AI, Alerts, Charting, Crypto, Forex, ETFs, Dividends, News, Market Pulse, Sector Treemap, Neural Terminal, Advanced Analysis, Error States, Common UI, Accessibility
    - Ensure every hardcoded string in all 23 views has a corresponding translation key in both `en` and `es`
    - _Requirements: 19.1, 19.8_

  - [x] 5.2 Update all 23 view components to use `t()` for every visible text string
    - Replace hardcoded Spanish/English strings with `t('key')` calls
    - Include: section titles, column headers, button labels, placeholders, empty states, error messages, tooltips, badges
    - _Requirements: 19.1, 19.2, 19.7_

  - [x] 5.3 Translate Toast messages and error states to use i18n
    - Update `ToastContext` messages to use translation keys
    - Translate backend error messages that have defined translations
    - Add `(EN)` indicator for untranslatable external content (Tiingo news)
    - _Requirements: 19.3, 19.4_

- [x] 6. Checkpoint — Theme and i18n infrastructure
  - Ensure all tests pass, ask the user if questions arise.

- [x] 7. View consolidation and sidebar restructure
  - [x] 7.1 Restructure `frontend/src/components/LayoutContent.tsx` sidebar to use `SIDEBAR_GROUPS` pattern
    - Implement grouped navigation: Intelligence, Markets, Portfolio, Analysis, News & Social, Alternative Assets, System
    - Reduce from 23 to ≤15 first-level navigation items
    - Remove "Tiingo Dashboard" and "GEMA Terminal" as separate sidebar entries
    - Add group labels with `t()` translation keys
    - Add active group indicator highlighting
    - _Requirements: 20.1, 20.5, 20.7_

  - [x] 7.2 Merge TiingoDashboard into Dashboard as integrated section
    - Absorb TiingoDashboard data/widgets into `BentoGrid` component
    - Implement bento grid layout: market summary, portfolio overview, top watchlist, recent news
    - Remove `view === "tiingo"` route from `page.tsx`
    - _Requirements: 20.2, 20.4_

  - [x] 7.3 Merge GEMA Terminal into Advanced Analysis Hub as tab
    - Add GEMA as internal tab within `AdvancedAnalysisHub` component
    - Remove `view === "gema"` route from `page.tsx`
    - _Requirements: 20.3_

  - [x] 7.4 Ensure consistent ticker navigation from any view to Asset Analysis
    - Verify all views (Screener, Watchlist, Dashboard, Trending, News) navigate to Asset Analysis on ticker click using the same `handleSearch` flow
    - _Requirements: 20.6_

  - [x] 7.5 Write property test for sidebar item count
    - **Property 10: Sidebar no excede 15 items de navegación** — verify `SIDEBAR_GROUPS` total items ≤ 15
    - **Validates: Requirements 20.5**

- [x] 8. UI/UX scale and density overhaul
  - [x] 8.1 Update `globals.css` and component styles for compact Bloomberg-like density
    - Set base font sizes: 11-13px for table data, 13-16px for section titles
    - Set card paddings: 12-16px internal, 8-12px gaps
    - Ensure Plus Jakarta Sans weights: 400 (data), 600 (labels), 700 (titles)
    - Sidebar: max 240px expanded, 64px collapsed, item height max 40px
    - _Requirements: 1.1, 1.2, 1.4, 1.5_

  - [x] 8.2 Apply consistent financial number coloring across all views
    - Positive changes: green (`var(--mango-success)`)
    - Negative changes: red (`var(--mango-error)`)
    - Use `formatters.ts` functions for all numeric displays
    - _Requirements: 2.5, 2.6_

  - [x] 8.3 Add hover transitions (150-300ms) to all interactive elements
    - Buttons, table rows, sidebar items, cards
    - Use `transition-all duration-200` or equivalent
    - Apply glassmorphism (backdrop-blur 12-30px) only to header and modals
    - _Requirements: 2.3, 2.4_

  - [x] 8.4 Ensure responsive layout without horizontal overflow (1024px-2560px)
    - Test all views at 1280x720 minimum resolution
    - Ensure ≥15 visible table rows at 1440px+ width without scroll
    - _Requirements: 1.3, 1.6, 17.5_

- [x] 9. Button interactivity and loading states
  - [x] 9.1 Audit and wire all non-functional buttons across 23 views
    - Every visible button must execute an action or show "feature in development" Toast
    - Add loading spinner/opacity change during API calls
    - Add success feedback (checkmark/color change) within 300ms of response
    - Add error feedback: restore button state + error Toast
    - Disable buttons with unmet preconditions (opacity + `cursor-not-allowed`)
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

  - [x] 9.2 Implement consistent loading states with Skeleton component across all views
    - Replace ad-hoc loading indicators with `<Skeleton>` variants matching content structure
    - Add fade-in transition (200ms) from skeleton to content
    - Add "loading taking longer than expected" message after 10s with retry button
    - Add 30s maximum timeout with error state and retry option
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5_

- [x] 10. Chart implementations
  - [x] 10.1 Wire chart components with real Tiingo data in all chart-containing views
    - Views: Charting, Asset Analysis, Neural Terminal, Crypto Terminal, Forex Terminal, Market Pulse, Advanced Analysis Hub
    - Use `lightweight-charts` for price charts (candlestick, line, area) and `recharts` for statistical charts
    - Show Skeleton loader during chart data loading
    - _Requirements: 5.1, 5.2, 5.3_

  - [x] 10.2 Add chart interactivity: crosshair, period switching, error states
    - Crosshair with price/date/volume on hover
    - Period selector (1D, 1W, 1M, 3M, 1Y, 2Y, 5Y) that updates data without remounting
    - Error state with descriptive message and retry button inside chart area
    - Adapt chart colors for light/dark theme
    - _Requirements: 5.4, 5.5, 5.6, 18.5_

- [x] 11. Checkpoint — UI/UX and charts
  - Ensure all tests pass, ask the user if questions arise.

- [x] 12. Error handling and data fallback (frontend)
  - [x] 12.1 Implement frontend fallback cascade in `apiClient.ts`
    - On API error: if component has previous data, keep it + show warning Toast
    - On API error: if no previous data, show error state with retry button
    - Auto-retry every 30s for active views with failed loads
    - Display "stale data" badge when response has `stale: true`
    - _Requirements: 7.5, 7.6, 13.1_

  - [x] 12.2 Implement localStorage snapshot for Dashboard and Watchlist
    - Store data snapshots with timestamps in localStorage
    - TTL of 24 hours: serve on initial load while fresh data loads
    - Expire and remove entries older than 24h
    - _Requirements: 13.4_

  - [x] 12.3 Write property test for localStorage TTL
    - **Property 5: TTL de snapshots en localStorage** — test store/read with various ages, verify 24h threshold
    - **Validates: Requirements 13.4**

- [x] 13. Hydration fixes and performance optimization
  - [x] 13.1 Fix Next.js hydration errors across all views
    - Wrap browser-API-dependent code (`localStorage`, `window`, `document`) in `useEffect` or `dynamic import { ssr: false }`
    - Use `isMounted` pattern for client-only content (dates, user preferences)
    - Ensure `suppressHydrationWarning` only on `<html>` tag
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [x] 13.2 Optimize frontend performance
    - Verify all 23 views use `dynamic import` with `{ ssr: false }` (already in place, audit for completeness)
    - Add `React.memo` to list components (table rows, sidebar items)
    - Add `useCallback`/`useMemo` for handlers and derived calculations
    - Implement debounce (300ms) on search inputs
    - _Requirements: 15.1, 15.2, 15.3, 15.5_

  - [x] 13.3 Write property test for search debounce
    - **Property 12: Debounce de búsqueda a 300ms** — simulate keystroke sequences with varying delays, verify single API call per debounce window
    - **Validates: Requirements 15.5**

- [x] 14. Backend process blocking prevention
  - [x] 14.1 Audit and fix FastAPI blocking operations
    - Ensure all sync Tiingo client calls use `run_in_threadpool()` or `asyncio.to_thread()`
    - Set 30s timeout on individual Tiingo client operations
    - Ensure Cache Warmer uses `asyncio.create_task()` for background tasks
    - Add error handling in Cache Warmer: log ERROR and continue on task failure
    - Limit concurrent Tiingo calls to 20 workers via `ThreadPoolExecutor`
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_

  - [x] 14.2 Write property test for WebSocket backoff calculation
    - **Property 7: Backoff exponencial de reconexión WebSocket** — verify `min(2^(N+1), 60)` for attempts 0-20
    - **Validates: Requirements 6.4**

  - [x] 14.3 Write property test for cache fallback threshold
    - **Property 4: Fallback de cache con umbral de antigüedad** — test with hypothesis `st.integers(min_value=0, max_value=7200)` for cache age and `st.booleans()` for Tiingo failure
    - **Validates: Requirements 7.3, 13.3**

- [x] 15. Accessibility basics
  - [x] 15.1 Add keyboard navigation and ARIA attributes
    - Sidebar items navigable with Tab + Enter/Space
    - Toast notifications use `role="alert"`
    - Icon-only buttons get `aria-label` attributes
    - Modal/dropdown focus trapping and restoration
    - _Requirements: 14.1, 14.2, 14.4, 14.5_

  - [x] 15.2 Write property test for contrast ratio
    - **Property 11: Ratio de contraste mínimo 4.5:1** — calculate WCAG contrast for text/background pairs in both themes
    - **Validates: Requirements 14.3**

- [x] 16. View consistency pass
  - [x] 16.1 Ensure all remaining views have consistent design system
    - Apply same colors, typography, spacing, borders, animations across all views
    - Add section title and breadcrumb/location indicator to each view
    - Implement consistent error state design: error icon + descriptive message + retry button
    - _Requirements: 17.1, 17.2, 17.3, 17.4_

- [x] 17. Final checkpoint — Full integration
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document (12 properties total)
- Unit tests validate specific examples and edge cases
- Backend uses Python (pytest + hypothesis), Frontend uses TypeScript (vitest + fast-check)
