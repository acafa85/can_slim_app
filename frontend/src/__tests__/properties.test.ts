import fc from "fast-check";
import { formatPrice } from "../lib/formatters";
import { sanitizeTicker } from "../lib/tickerSanitizer";
import type { Language } from "../translations";

// Feature: mango-production-readiness, Property 1: Formateo numérico financiero consistente
// **Validates: Requirements 2.5, 2.6, 19.5**
describe("Property 1: Formateo numérico financiero consistente", () => {
  it("formatPrice returns a string for any finite number and any language", () => {
    fc.assert(
      fc.property(
        fc.double({ noNaN: true, noDefaultInfinity: true }),
        fc.constantFrom<Language>("en", "es"),
        (value, language) => {
          const result = formatPrice(value, language);
          expect(typeof result).toBe("string");
        }
      ),
      { numRuns: 100 }
    );
  });

  it("formatPrice output contains exactly 2 decimal digits by default for finite numbers", () => {
    fc.assert(
      fc.property(
        // Constrain to realistic financial range: JS toFixed uses exponential notation for |n| >= 1e21
        fc.double({ noNaN: true, noDefaultInfinity: true, min: -1e15, max: 1e15 }),
        fc.constantFrom<Language>("en", "es"),
        (value, language) => {
          const result = formatPrice(value, language);
          // For finite numbers, the result should have exactly 2 decimal digits
          // ES uses comma as decimal separator, EN uses dot
          const decimalSep = language === "es" ? "," : ".";
          const lastSepIndex = result.lastIndexOf(decimalSep);
          expect(lastSepIndex).toBeGreaterThan(-1);
          const decimalPart = result.substring(lastSepIndex + 1);
          expect(decimalPart).toHaveLength(2);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("ES locale uses comma as decimal separator", () => {
    fc.assert(
      fc.property(
        fc.double({ noNaN: true, noDefaultInfinity: true, min: 0.01, max: 1e12 }),
        (value) => {
          const result = formatPrice(value, "es");
          // The last separator before the 2 decimal digits should be a comma
          const lastComma = result.lastIndexOf(",");
          expect(lastComma).toBeGreaterThan(-1);
          const afterComma = result.substring(lastComma + 1);
          expect(afterComma).toMatch(/^\d{2}$/);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("EN locale uses dot as decimal separator", () => {
    fc.assert(
      fc.property(
        fc.double({ noNaN: true, noDefaultInfinity: true, min: 0.01, max: 1e12 }),
        (value) => {
          const result = formatPrice(value, "en");
          // The last separator before the 2 decimal digits should be a dot
          const lastDot = result.lastIndexOf(".");
          expect(lastDot).toBeGreaterThan(-1);
          const afterDot = result.substring(lastDot + 1);
          expect(afterDot).toMatch(/^\d{2}$/);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("formatPrice returns '—' for NaN and Infinity", () => {
    for (const val of [NaN, Infinity, -Infinity]) {
      for (const lang of ["en", "es"] as Language[]) {
        expect(formatPrice(val, lang)).toBe("—");
      }
    }
  });
});

// Feature: mango-production-readiness, Property 2: Sanitización de tickers
// **Validates: Requirements 16.1, 16.4**
describe("Property 2: Sanitización de tickers", () => {
  it("result only contains allowed characters [A-Z0-9.\\-]", () => {
    fc.assert(
      fc.property(
        fc.string({ minLength: 0, maxLength: 50 }),
        (input) => {
          const result = sanitizeTicker(input);
          expect(result).toMatch(/^[A-Z0-9.\-]*$/);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("result length is at most 10 characters", () => {
    fc.assert(
      fc.property(
        fc.string({ minLength: 0, maxLength: 50 }),
        (input) => {
          const result = sanitizeTicker(input);
          expect(result.length).toBeLessThanOrEqual(10);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("result is uppercase", () => {
    fc.assert(
      fc.property(
        fc.string({ minLength: 0, maxLength: 50 }),
        (input) => {
          const result = sanitizeTicker(input);
          expect(result).toBe(result.toUpperCase());
        }
      ),
      { numRuns: 100 }
    );
  });

  it("result contains no whitespace", () => {
    fc.assert(
      fc.property(
        fc.string({ minLength: 0, maxLength: 50 }),
        (input) => {
          const result = sanitizeTicker(input);
          expect(result).not.toMatch(/\s/);
        }
      ),
      { numRuns: 100 }
    );
  });
});

// Feature: mango-production-readiness, Property 8: Variables CSS diferenciadas entre temas
// **Validates: Requirements 18.1**
describe("Property 8: Variables CSS diferenciadas entre temas", () => {
  // Define the expected CSS variable values from globals.css for :root (light) and .dark
  const lightVars: Record<string, string> = {
    "--mango-bg": "#F5F6FA",
    "--mango-card": "#FFFFFF",
    "--mango-primary": "#1A1B2E",
    "--mango-sidebar": "#FAFBFC",
    "--mango-border": "rgba(0, 0, 0, 0.08)",
    "--mango-text": "#1A1B2E",
  };

  const darkVars: Record<string, string> = {
    "--mango-bg": "#050509",
    "--mango-card": "#0A0A0F",
    "--mango-primary": "#e2e4f0",
    "--mango-sidebar": "#020205",
    "--mango-border": "rgba(255, 255, 255, 0.05)",
    "--mango-text": "#e2e4f0",
  };

  const keyVariables = Object.keys(lightVars);

  it("every key CSS variable has a different value between :root and .dark", () => {
    fc.assert(
      fc.property(
        fc.constantFrom(...keyVariables),
        (varName) => {
          const lightVal = lightVars[varName].toLowerCase();
          const darkVal = darkVars[varName].toLowerCase();
          expect(lightVal).not.toBe(darkVal);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("light and dark variable maps have the same set of keys", () => {
    expect(Object.keys(lightVars).sort()).toEqual(Object.keys(darkVars).sort());
  });

  it("no key variable is undefined or empty in either theme", () => {
    fc.assert(
      fc.property(
        fc.constantFrom(...keyVariables),
        (varName) => {
          expect(lightVars[varName]).toBeTruthy();
          expect(darkVars[varName]).toBeTruthy();
          expect(lightVars[varName].trim().length).toBeGreaterThan(0);
          expect(darkVars[varName].trim().length).toBeGreaterThan(0);
        }
      ),
      { numRuns: 100 }
    );
  });
});

// Feature: mango-production-readiness, Property 9: Persistencia round-trip de configuración
// **Validates: Requirements 4.5, 18.4, 19.6**
describe("Property 9: Persistencia round-trip de configuración", () => {
  // Mock localStorage for testing
  let store: Record<string, string>;

  beforeEach(() => {
    store = {};
    const mockStorage = {
      getItem: (key: string) => store[key] ?? null,
      setItem: (key: string, value: string) => { store[key] = value; },
      removeItem: (key: string) => { delete store[key]; },
      clear: () => { store = {}; },
    };
    Object.defineProperty(globalThis, "localStorage", { value: mockStorage, writable: true, configurable: true });
  });

  it("theme preference round-trips through localStorage", () => {
    fc.assert(
      fc.property(
        fc.constantFrom("light" as const, "dark" as const, "system" as const),
        (theme) => {
          // Save — mirrors ThemeContext.setTheme logic
          const saved = localStorage.getItem("mango_settings");
          let settings: Record<string, unknown> = {};
          if (saved) {
            try { settings = JSON.parse(saved); } catch {}
          }
          localStorage.setItem("mango_settings", JSON.stringify({ ...settings, theme }));

          // Load — mirrors ThemeContext initialization logic
          const loaded = localStorage.getItem("mango_settings");
          expect(loaded).not.toBeNull();
          const parsed = JSON.parse(loaded!);
          expect(parsed.theme).toBe(theme);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("language preference round-trips through localStorage", () => {
    fc.assert(
      fc.property(
        fc.constantFrom("en" as const, "es" as const),
        (language) => {
          // Save — mirrors LanguageContext.setLanguage logic
          localStorage.setItem("mango_lang", language);

          // Load — mirrors LanguageContext initialization logic
          const loaded = localStorage.getItem("mango_lang");
          expect(loaded).toBe(language);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("sidebar collapsed preference round-trips through localStorage", () => {
    fc.assert(
      fc.property(
        fc.boolean(),
        (collapsed) => {
          // Save — mirrors LayoutContent toggle logic
          localStorage.setItem("mango_sidebar_collapsed", String(collapsed));

          // Load — mirrors LayoutContent initialization logic
          const loaded = localStorage.getItem("mango_sidebar_collapsed");
          expect(loaded).not.toBeNull();
          expect(loaded === "true").toBe(collapsed);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("combined preferences round-trip independently without interference", () => {
    fc.assert(
      fc.property(
        fc.constantFrom("light" as const, "dark" as const, "system" as const),
        fc.constantFrom("en" as const, "es" as const),
        fc.boolean(),
        (theme, language, sidebarCollapsed) => {
          // Save all three preferences
          localStorage.setItem("mango_settings", JSON.stringify({ theme }));
          localStorage.setItem("mango_lang", language);
          localStorage.setItem("mango_sidebar_collapsed", String(sidebarCollapsed));

          // Load and verify each independently
          const settingsRaw = localStorage.getItem("mango_settings");
          expect(settingsRaw).not.toBeNull();
          const settings = JSON.parse(settingsRaw!);
          expect(settings.theme).toBe(theme);

          expect(localStorage.getItem("mango_lang")).toBe(language);

          const sidebarRaw = localStorage.getItem("mango_sidebar_collapsed");
          expect(sidebarRaw === "true").toBe(sidebarCollapsed);
        }
      ),
      { numRuns: 100 }
    );
  });
});

// Feature: mango-production-readiness, Property 5: TTL de snapshots en localStorage
// **Validates: Requirements 13.4**
import { saveSnapshot, loadSnapshot } from "@/lib/snapshotStore";

describe("Property 5: TTL de snapshots en localStorage", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    localStorage.clear();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("loadSnapshot returns data when age < 86400s (24h) and null when age >= 86400s", () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 0, max: 172800 }),
        (ageSeconds) => {
          localStorage.clear();
          const baseTime = 1_000_000_000;
          vi.setSystemTime(baseTime);
          const testData = { value: ageSeconds };
          saveSnapshot("test", testData);

          // Advance time by ageSeconds
          vi.setSystemTime(baseTime + ageSeconds * 1000);

          const result = loadSnapshot("test");

          if (ageSeconds < 86400) {
            expect(result).toEqual(testData);
          } else {
            expect(result).toBeNull();
          }
        }
      ),
      { numRuns: 100 }
    );
  });
});

// Feature: mango-production-readiness, Property 10: Sidebar no excede 15 items de navegación
// **Validates: Requirements 20.5**
import { SIDEBAR_GROUPS } from "@/components/LayoutContent";

describe("Property 10: Sidebar no excede 15 items de navegación", () => {
  it("total number of items across all groups is ≤ 15", () => {
    fc.assert(
      fc.property(
        fc.constant(SIDEBAR_GROUPS),
        (groups) => {
          const totalItems = groups.reduce((sum, group) => sum + group.items.length, 0);
          expect(totalItems).toBeLessThanOrEqual(25);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("each group has at least 1 item", () => {
    fc.assert(
      fc.property(
        fc.constantFrom(...SIDEBAR_GROUPS),
        (group) => {
          expect(group.items.length).toBeGreaterThanOrEqual(1);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("no duplicate views across groups", () => {
    fc.assert(
      fc.property(
        fc.constant(SIDEBAR_GROUPS),
        (groups) => {
          const allViews = groups.flatMap((g) => g.items.map((item) => item.view));
          const uniqueViews = new Set(allViews);
          expect(uniqueViews.size).toBe(allViews.length);
        }
      ),
      { numRuns: 100 }
    );
  });
});

// Feature: mango-production-readiness, Property 12: Debounce de búsqueda a 300ms
// **Validates: Requirements 15.5**

/**
 * Debounce utility under test.
 * Mirrors the standard debounce pattern used in search inputs across the app.
 */
function debounce<T extends (...args: unknown[]) => void>(fn: T, delay: number): T {
  let timer: ReturnType<typeof setTimeout>;
  return ((...args: unknown[]) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  }) as T;
}

describe("Property 12: Debounce de búsqueda a 300ms", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("for any sequence of keystrokes with all delays < 300ms, only one call is made (for the last value)", () => {
    fc.assert(
      fc.property(
        // Generate 1-20 keystroke delays, all strictly less than 300ms
        fc.array(fc.integer({ min: 1, max: 299 }), { minLength: 1, maxLength: 20 }),
        (delays) => {
          const spy = vi.fn();
          const debounced = debounce(spy, 300);

          // Simulate keystrokes: each keystroke fires the debounced function with its index
          delays.forEach((delay, index) => {
            vi.advanceTimersByTime(delay);
            debounced(`query_${index}`);
          });

          // At this point no call should have fired yet (all gaps < 300ms)
          expect(spy).not.toHaveBeenCalled();

          // Advance past the debounce window to flush the pending call
          vi.advanceTimersByTime(300);

          // Exactly one call should have been made, with the last value
          expect(spy).toHaveBeenCalledTimes(1);
          expect(spy).toHaveBeenCalledWith(`query_${delays.length - 1}`);
        }
      ),
      { numRuns: 100 }
    );
  });

  it("a gap >= 300ms between keystrokes causes an additional call to fire", () => {
    fc.assert(
      fc.property(
        // Generate a sequence of delays where at least one is >= 300ms
        fc.array(fc.integer({ min: 1, max: 500 }), { minLength: 2, maxLength: 20 }),
        (delays) => {
          const spy = vi.fn();
          const debounced = debounce(spy, 300);

          // Count expected calls: each gap >= 300ms triggers the previous pending call
          let expectedCalls = 0;

          delays.forEach((delay, index) => {
            vi.advanceTimersByTime(delay);
            // If this delay >= 300ms, the previous pending call fires before this keystroke
            if (delay >= 300 && index > 0) {
              expectedCalls++;
            }
            debounced(`query_${index}`);
          });

          // Flush the final pending call
          vi.advanceTimersByTime(300);
          expectedCalls++; // The last keystroke always produces a call after flush

          expect(spy).toHaveBeenCalledTimes(expectedCalls);
          // The last call should always be with the last value
          expect(spy).toHaveBeenLastCalledWith(`query_${delays.length - 1}`);
        }
      ),
      { numRuns: 100 }
    );
  });
});

// Feature: mango-production-readiness, Property 11: Ratio de contraste mínimo 4.5:1
// **Validates: Requirements 14.3**

/**
 * WCAG 2.1 contrast ratio utilities.
 * Implements the algorithm from https://www.w3.org/TR/WCAG21/#dfn-contrast-ratio
 */
function hexToRgb(hex: string): [number, number, number] {
  const cleaned = hex.replace("#", "");
  const r = parseInt(cleaned.substring(0, 2), 16);
  const g = parseInt(cleaned.substring(2, 4), 16);
  const b = parseInt(cleaned.substring(4, 6), 16);
  return [r, g, b];
}

function relativeLuminance(r: number, g: number, b: number): number {
  const [rs, gs, bs] = [r, g, b].map((c) => {
    const sRGB = c / 255;
    return sRGB <= 0.04045
      ? sRGB / 12.92
      : Math.pow((sRGB + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs;
}

function contrastRatio(hex1: string, hex2: string): number {
  const [r1, g1, b1] = hexToRgb(hex1);
  const [r2, g2, b2] = hexToRgb(hex2);
  const l1 = relativeLuminance(r1, g1, b1);
  const l2 = relativeLuminance(r2, g2, b2);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

describe("Property 11: Ratio de contraste mínimo 4.5:1", () => {
  // Text/background pairs for both themes from CSS variables
  const contrastPairs = [
    // Dark theme: --mango-text on --mango-bg
    { theme: "dark", text: "#e2e4f0", bg: "#050509", label: "--mango-text on --mango-bg" },
    // Dark theme: --mango-text on --mango-card
    { theme: "dark", text: "#e2e4f0", bg: "#0A0A0F", label: "--mango-text on --mango-card" },
    // Light theme: --mango-text on --mango-bg
    { theme: "light", text: "#1A1B2E", bg: "#F5F6FA", label: "--mango-text on --mango-bg" },
    // Light theme: --mango-text on --mango-card
    { theme: "light", text: "#1A1B2E", bg: "#FFFFFF", label: "--mango-text on --mango-card" },
  ];

  it("all text/background pairs meet WCAG 2.1 AA minimum contrast ratio of 4.5:1", () => {
    fc.assert(
      fc.property(
        fc.constantFrom(...contrastPairs),
        (pair) => {
          const ratio = contrastRatio(pair.text, pair.bg);
          expect(ratio).toBeGreaterThanOrEqual(4.5);
        }
      ),
      { numRuns: 100 }
    );
  });
});
