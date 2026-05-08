import { describe, it } from "vitest";
import * as fc from "fast-check";
import { parseAllowedOrigins } from "@/lib/parseAllowedOrigins";

describe("parseAllowedOrigins", () => {
  // Feature: mango-plus-enterprise-upgrade, Property 20: CORS filtra URLs con formato inválido
  it("Property 20: only valid http/https URLs are kept", () => {
    fc.assert(
      fc.property(
        fc.array(
          fc.oneof(
            fc.webUrl({ validSchemes: ["http", "https"] }),
            fc.string({ minLength: 1 })
          ),
          { minLength: 1, maxLength: 20 }
        ),
        (origins) => {
          const result = parseAllowedOrigins(origins);

          // All elements in result must be valid URLs with http/https scheme
          for (const origin of result) {
            try {
              const url = new URL(origin);
              if (url.protocol !== "http:" && url.protocol !== "https:") {
                return false;
              }
            } catch {
              return false;
            }
          }

          // No invalid URL should appear in result
          const invalidOrigins = origins.filter((o) => {
            try {
              const url = new URL(o);
              return url.protocol !== "http:" && url.protocol !== "https:";
            } catch {
              return true; // parse failure = invalid
            }
          });

          for (const invalid of invalidOrigins) {
            if (result.includes(invalid)) return false;
          }

          return true;
        }
      ),
      { numRuns: 100 }
    );
  });
});
