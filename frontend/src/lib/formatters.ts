import type { Language } from "../translations";

/**
 * Locale configuration for number formatting.
 */
const LOCALE_CONFIG: Record<Language, { thousands: string; decimal: string }> = {
  es: { thousands: ".", decimal: "," },
  en: { thousands: ",", decimal: "." },
};

/**
 * Format a number with locale-correct separators.
 * Handles thousands grouping and decimal separators manually
 * to guarantee consistent output across all JS runtimes.
 */
function formatNumber(
  value: number,
  language: Language,
  decimals: number
): string {
  const config = LOCALE_CONFIG[language];
  const sign = value < 0 ? "-" : "";
  const abs = Math.abs(value);
  const fixed = abs.toFixed(decimals);

  const [intPart, decPart] = fixed.split(".");

  // Add thousands separators
  const withThousands = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, config.thousands);

  if (decimals === 0) return sign + withThousands;
  return sign + withThousands + config.decimal + decPart;
}

/**
 * Format a price with locale-correct separators.
 * ES: 1.234,56 — EN: 1,234.56
 */
export function formatPrice(
  value: number,
  language: Language,
  decimals = 2
): string {
  if (!Number.isFinite(value)) return "—";
  return formatNumber(value, language, decimals);
}

/**
 * Format a percentage with 2 decimals and % symbol.
 * ES: 12,34% — EN: 12.34%
 */
export function formatPercent(value: number, language: Language): string {
  if (!Number.isFinite(value)) return "—";
  return formatNumber(value, language, 2) + "%";
}

const SUFFIXES: [number, string][] = [
  [1e12, "T"],
  [1e9, "B"],
  [1e6, "M"],
  [1e3, "K"],
];

/**
 * Format market cap with abbreviated suffixes (K, M, B, T).
 * Uses locale-correct decimal separators.
 */
export function formatMarketCap(value: number, language: Language): string {
  if (!Number.isFinite(value)) return "—";

  const sign = value < 0 ? "-" : "";
  const absValue = Math.abs(value);

  for (const [threshold, suffix] of SUFFIXES) {
    if (absValue >= threshold) {
      const scaled = absValue / threshold;
      return sign + formatNumber(scaled, language, 2) + suffix;
    }
  }

  // Below 1K — format as regular number with 2 decimals
  return formatNumber(value, language, 2);
}

/**
 * Format volume with thousands separators, no decimals.
 * ES: 1.234.567 — EN: 1,234,567
 */
export function formatVolume(value: number, language: Language): string {
  if (!Number.isFinite(value)) return "—";
  return formatNumber(value, language, 0);
}

/**
 * Sanitize NaN/null/undefined to a safe display value.
 * Returns null for NaN, null, or undefined; otherwise returns the value.
 */
export function sanitizeNaN(value: number | null | undefined): number | null {
  if (value === null || value === undefined) return null;
  if (Number.isNaN(value)) return null;
  return value;
}
