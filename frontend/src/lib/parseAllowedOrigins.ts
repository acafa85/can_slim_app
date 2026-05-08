/**
 * Filters a list of origin strings, keeping only those with a valid
 * http:// or https:// scheme. Mirrors the backend CORS filtering logic
 * for frontend-side validation.
 */
export function parseAllowedOrigins(origins: string[]): string[] {
  return origins.filter((origin) => {
    try {
      const url = new URL(origin);
      return url.protocol === "http:" || url.protocol === "https:";
    } catch {
      return false;
    }
  });
}
