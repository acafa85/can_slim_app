import type { translations } from "../translations";

/**
 * Translation function type matching the useLanguage context `t` signature.
 */
type TranslationFn = (key: keyof typeof translations.en) => string;

/** Translation keys for day abbreviations (Mon–Fri), indexed 0=Mon … 4=Fri */
const DAY_KEYS: (keyof typeof translations.en)[] = [
  "cal_mon",
  "cal_tue",
  "cal_wed",
  "cal_thu",
  "cal_fri",
];

/** Translation keys for month abbreviations, indexed 0=Jan … 11=Dec */
const MONTH_KEYS: (keyof typeof translations.en)[] = [
  "cal_jan",
  "cal_feb",
  "cal_mar",
  "cal_apr",
  "cal_may",
  "cal_jun",
  "cal_jul",
  "cal_aug",
  "cal_sep",
  "cal_oct",
  "cal_nov",
  "cal_dec",
];

/**
 * Get the Monday of the week containing `date`.
 * JS getDay(): 0=Sun, 1=Mon … 6=Sat → we shift so Monday=0.
 */
function getMonday(date: Date): Date {
  const d = new Date(date);
  const day = d.getDay(); // 0=Sun … 6=Sat
  const diff = day === 0 ? -6 : 1 - day; // shift to Monday
  d.setDate(d.getDate() + diff);
  d.setHours(0, 0, 0, 0);
  return d;
}

/**
 * Return an array of 5 Date objects (Mon–Fri) for the week containing `baseDate`.
 */
export function getWeekDays(baseDate: Date): Date[] {
  const monday = getMonday(baseDate);
  return Array.from({ length: 5 }, (_, i) => {
    const d = new Date(monday);
    d.setDate(monday.getDate() + i);
    return d;
  });
}

/**
 * Format a date as a day column label, e.g. "LUN 21 ABR".
 * Uses the i18n translation function for day and month abbreviations.
 */
export function formatDayLabel(date: Date, t: TranslationFn): string {
  const jsDay = date.getDay(); // 0=Sun … 6=Sat
  // Map JS day to our Mon-Fri index (0–4). Weekend days fall outside the grid
  // but we handle them gracefully.
  const dayIndex = jsDay === 0 ? 6 : jsDay - 1; // Mon=0 … Sun=6
  const dayAbbr = dayIndex >= 0 && dayIndex < DAY_KEYS.length
    ? t(DAY_KEYS[dayIndex])
    : "";
  const dayNum = date.getDate();
  const monthAbbr = t(MONTH_KEYS[date.getMonth()]);
  return `${dayAbbr} ${dayNum} ${monthAbbr}`;
}

/**
 * Build the date range text shown between navigation arrows.
 *
 * - "Semanal" (week): "21 ABR - 25 ABR" or "28 ABR - 2 MAY" (cross-month)
 * - "Diario" (day):   "21 ABR"
 * - "Mensual" (month): "ABR 2025"
 * - "Trimestral" (quarter): "ABR 2025 - JUN 2025"
 */
export function getDateRangeText(
  days: Date[],
  viewMode: "Diario" | "Semanal" | "Mensual" | "Trimestral",
  t: TranslationFn,
): string {
  if (days.length === 0) return "";

  const first = days[0];

  if (viewMode === "Diario") {
    return `${first.getDate()} ${t(MONTH_KEYS[first.getMonth()])}`;
  }

  if (viewMode === "Semanal") {
    const last = days[days.length - 1];
    const startStr = `${first.getDate()} ${t(MONTH_KEYS[first.getMonth()])}`;
    const endStr = `${last.getDate()} ${t(MONTH_KEYS[last.getMonth()])}`;
    return `${startStr} - ${endStr}`;
  }

  if (viewMode === "Mensual") {
    return `${t(MONTH_KEYS[first.getMonth()])} ${first.getFullYear()}`;
  }

  // Trimestral: show 3-month span
  const endMonth = (first.getMonth() + 2) % 12;
  const endYear = first.getMonth() + 2 >= 12
    ? first.getFullYear() + 1
    : first.getFullYear();
  return `${t(MONTH_KEYS[first.getMonth()])} ${first.getFullYear()} - ${t(MONTH_KEYS[endMonth])} ${endYear}`;
}
