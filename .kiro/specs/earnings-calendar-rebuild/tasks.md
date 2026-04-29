# Implementation Plan: Reconstrucción del Calendario de Earnings

## Overview

Rebuild the broken earnings calendar by implementing a pure estimation engine based on Tiingo Fundamentals Statements historical data, refactoring the calendar API endpoints with proper caching, and rebuilding the frontend with a weekly 5-day grid, BMO/AMC sections, stats bar, multiple view modes, search, filters, and CSV export — all in Spanish via the existing i18n system.

## Tasks

- [x] 1. Create the earnings estimation engine module
  - [x] 1.1 Create `backend/api/services/earnings_estimator.py` with data models and core estimation logic
    - Define `QuarterlyReport`, `EarningsEstimate`, `EarningsEntry`, and `EarningsDetail` dataclasses
    - Implement `estimate_next_earnings(report_dates, reference_date)` pure function: calculate average interval between consecutive report dates, project next date by adding interval to last report, skip past dates by adding another interval, return `None` if fewer than 2 dates
    - Implement `classify_hour(report_dates)` to determine BMO/AMC/TBD from historical patterns
    - Implement `adjust_to_weekday(date)` to shift weekend dates to the preceding Friday
    - Set confidence to "high" if ≥4 quarters available, "low" if 2-3
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

  - [x] 1.2 Implement `extract_report_dates(raw_statements)` helper function
    - Parse raw Tiingo statements to extract filing dates per quarter
    - Reconstruct dates from year/quarter when `date` field is missing (Q1→Mar 31, Q2→Jun 30, Q3→Sep 30, Q4→Dec 31)
    - Extract `eps` and `revenue` from `statementData.incomeStatement`
    - Return last 8 quarters sorted chronologically
    - _Requirements: 1.1, 3.2_

  - [ ]* 1.3 Write property-based tests for the estimation engine
    - **Property: Idempotency** — For any list of ≥4 valid quarterly dates, parsing and re-estimating produces the same estimated date (Requirement 1.6)
    - **Property: Weekend avoidance** — Estimated dates never fall on Saturday or Sunday (Requirement 1.4)
    - **Property: Future projection** — Estimated date is always after the last report date in the input
    - **Property: Minimum data** — Lists with fewer than 2 dates always return None (Requirement 1.3)
    - _Requirements: 1.2, 1.3, 1.4, 1.6_

  - [ ]* 1.4 Write unit tests for the estimation engine
    - Test with known quarterly dates (e.g., AAPL-like pattern) and verify estimated date
    - Test BMO/AMC classification with consistent and mixed patterns
    - Test weekend adjustment (Saturday → Friday, Sunday → Friday)
    - Test edge cases: exactly 2 dates, dates spanning year boundaries, irregular intervals
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [x] 2. Refactor the calendar API router
  - [x] 2.1 Rewrite `backend/api/routers/calendar.py` — `GET /api/v1/calendar/earnings` endpoint
    - Replace `INSTITUTIONAL_TICKERS` dependency with Tiingo Meta universe (`/tiingo/fundamentals/meta`) filtered by `statementLastUpdated`
    - Implement ticker universe cache with 24h TTL
    - For each ticker in parallel: fetch statements via `_fetch_all_statements`, run `extract_report_dates` + `estimate_next_earnings`, enrich with daily metrics (`get_fundamentals_daily_latest`) and bulk quotes (`get_bulk_quotes`)
    - Filter results by `start`/`end` date range, `filter` (largecap = marketCap > 10B), `sector`, `search` (case-insensitive partial match on symbol/name/sector)
    - Sort by `marketCap` descending by default
    - Return `{ status, count, earnings: [EarningsEntry], timestamp }`
    - Implement calendar cache with key `f"{start}_{end}_{filter}_{sector}_{search}"` and 15-minute TTL
    - Gracefully skip tickers that fail individually without affecting others
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8_

  - [x] 2.2 Rewrite `GET /api/v1/calendar/earnings/{symbol}` detail endpoint
    - Fetch statements, extract last 8 quarters with EPS and revenue organized chronologically
    - Include company metrics from Tiingo Daily: marketCap, peRatio, roe, revenueGrowth
    - Run estimation engine for the symbol's next earnings date and hour
    - Return 404 with descriptive Spanish message if symbol not found in Tiingo
    - _Requirements: 3.1, 3.2, 3.3, 3.4_

  - [ ]* 2.3 Write unit tests for the calendar router endpoints
    - Mock TiingoClient methods and test both endpoints
    - Test filter, sector, search query parameters
    - Test 404 response for unknown symbols
    - Test cache hit/miss behavior
    - _Requirements: 2.1, 2.3, 2.4, 2.5, 2.7, 3.4_

- [x] 3. Checkpoint — Backend verification
  - Ensure all backend tests pass, ask the user if questions arise.

- [x] 4. Add i18n translation keys for the earnings calendar
  - Add all new calendar translation keys to `frontend/src/translations/index.ts` for both `en` and `es` locales
    - Day abbreviations: LUN/MON, MAR/TUE, MIÉ/WED, JUE/THU, VIE/FRI
    - Month abbreviations: ENE/JAN, FEB, MAR, ABR/APR, MAY, JUN, JUL, AGO/AUG, SEP, OCT, NOV, DIC/DEC
    - Stats labels: EVENTOS/EVENTS, BMO, AMC, BEATS, MISSES
    - UI labels: SIN REPORTES/NO REPORTS, DÍA/DAY, SEMANA/WEEK, MES/MONTH, TRIMESTRE/QUARTER
    - Action labels: Refrescar/Refresh, Descargar CSV/Download CSV, Filtros/Filters, Solo Large Cap/Large Cap Only
    - Search placeholder: Buscar símbolo, empresa o sector.../Search symbol, company or sector...
    - Filter labels: Mega Cap (>200B), Large Cap (>10B), Mid Cap (>2B), Small Cap (<2B)
  - _Requirements: 10.1, 10.2, 10.3, 10.4_

- [x] 5. Define frontend TypeScript types and shared utilities
  - Create `frontend/src/types/earnings.ts` with `EarningsEntry`, `EarningsDetail`, `WeekDay`, `CalendarState`, `StatsBarData` interfaces
  - Create date utility functions: `getWeekDays(baseDate)`, `formatDayLabel(date, t)`, `getDateRangeText(days, viewMode, t)`
  - _Requirements: 4.1, 4.2, 4.5_

- [x] 6. Build the core calendar sub-components
  - [x] 6.1 Create `EarningCard` component
    - Display company logo (via existing `StockLogo`), ticker symbol, company name, and key metrics (marketCap, EPS, price, change_pct)
    - Handle click to trigger detail panel opening
    - _Requirements: 5.4, 5.5_

  - [x] 6.2 Create `StatsBar` component
    - Display total EVENTOS, BMO count, AMC count, BEATS count, MISSES count
    - Use translation keys from `useLanguage` context
    - Recalculate when data changes (navigation or filter)
    - _Requirements: 6.1, 6.2, 6.3, 10.3_

  - [x] 6.3 Create `DateNavigator` component
    - Left/right arrow buttons for week navigation
    - Display date range text in "DD MMM - DD MMM" format between arrows
    - Adjust navigation step based on active view mode (day/week/month/quarter)
    - _Requirements: 4.3, 4.4, 4.5_

  - [x] 6.4 Create `WeekGrid` component (default weekly view)
    - Render 5 columns (Mon-Fri) with day header showing "LUN 21 ABR" format
    - Each column split into BMO section (amber/gold background) and AMC section (blue/indigo background)
    - Show "SIN REPORTES" centered when a section has no earnings
    - Render `EarningCard` components within each section, sorted by marketCap
    - _Requirements: 4.1, 4.2, 5.1, 5.2, 5.3, 10.4_

  - [x] 6.5 Create `EarningDetailPanel` component
    - Slide-in panel showing full detail from `GET /api/v1/calendar/earnings/{symbol}`
    - Display quarterly history (last 8 quarters with EPS and revenue)
    - Display company metrics: marketCap, peRatio, roe, revenueGrowth
    - Close button to dismiss
    - _Requirements: 3.1, 5.5_

- [x] 7. Build alternative view mode components
  - [x] 7.1 Create `DayView` component
    - Expanded list of earnings for a single day with BMO and AMC sections
    - _Requirements: 7.2_

  - [x] 7.2 Create `MonthView` component
    - Monthly calendar grid with indicators showing count of earnings per day
    - _Requirements: 7.4_

  - [x] 7.3 Create `QuarterView` component
    - 3-month summary with earnings grouped by week
    - _Requirements: 7.5_

- [x] 8. Build search, filters, and action buttons
  - [x] 8.1 Create `FilterPanel` component (modal/side panel)
    - Market cap range filters: Mega Cap (>200B), Large Cap (>10B), Mid Cap (>2B), Small Cap (<2B)
    - Sector filter dropdown: Tecnología, Finanzas, Salud, Consumo, Energía, Industrial, Comunicaciones, Materiales, Utilidades, Inmobiliario
    - "Solo Large Cap" toggle
    - All labels in Spanish via i18n
    - _Requirements: 8.3, 8.4, 8.5, 8.6_

  - [x] 8.2 Implement search bar with 300ms debounce
    - Filter by symbol, company name, or sector (case-insensitive)
    - Send search parameter to backend endpoint
    - _Requirements: 8.1, 8.2_

  - [x] 8.3 Implement action buttons: Refresh, Download CSV, Filters toggle
    - Refresh button with spinning indicator during reload, bypasses frontend cache
    - CSV export with columns: símbolo, nombre, fecha, hora (BMO/AMC), sector, marketCap, EPS
    - Filters button opens `FilterPanel`
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

- [x] 9. Refactor `CalendarView.tsx` — wire everything together
  - Replace the entire existing `CalendarView` implementation with the new component tree
  - Manage `CalendarState` (earnings, loading, viewMode, baseDate, searchQuery, filters, selectedEarning, statsBar)
  - Fetch data from refactored `GET /api/v1/calendar/earnings` endpoint with proper query params
  - Render `StatsBar`, `DateNavigator`, view mode toggle buttons (DÍA, SEMANA, MES, TRIMESTRE) with active highlight
  - Conditionally render `WeekGrid`, `DayView`, `MonthView`, or `QuarterView` based on selected mode
  - Show skeleton loading animation while data loads
  - Wire `EarningDetailPanel` to open on `EarningCard` click
  - Use `useLanguage` context for all UI text
  - Remove mock data generation and old `get_upcoming_earnings` dependency
  - _Requirements: 4.1, 4.6, 5.5, 7.1, 7.3, 7.6, 10.1, 10.2_

- [x] 10. Checkpoint — Full integration verification
  - Ensure all backend and frontend tests pass, ask the user if questions arise.

- [ ]* 11. Write integration tests for the calendar feature
  - Test the full flow: API returns estimated earnings → frontend renders weekly grid with BMO/AMC sections
  - Test filter application round-trip (search, sector, largecap)
  - Test view mode switching (Day, Week, Month, Quarter)
  - Test CSV export generates correct columns
  - _Requirements: 2.1, 4.1, 5.1, 8.6, 9.3_

- [x] 12. Final checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- The backend uses Python (FastAPI) and the frontend uses TypeScript (Next.js/React)
- The estimation engine is a pure function module with no side effects, making it ideal for property-based testing
- All UI text uses the existing `useLanguage` i18n system — Spanish is the primary language
- The existing `TiingoClient` methods (`_fetch_all_statements`, `get_fundamentals_daily_latest`, `get_bulk_quotes`, `get_bulk_metadata`) are reused; no new API client code is needed
- Checkpoints ensure incremental validation at backend and full-stack integration points
