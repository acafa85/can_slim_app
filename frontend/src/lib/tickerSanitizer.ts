/**
 * Sanitizes user-provided ticker input for safe use in API calls.
 * - Removes all characters except alphanumeric, `.` and `-`
 * - Limits length to 10 characters
 * - Converts to uppercase
 */
export function sanitizeTicker(input: string): string {
  return input
    .replace(/[^A-Za-z0-9.\-]/g, "")
    .substring(0, 10)
    .toUpperCase();
}
