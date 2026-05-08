"use client";

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from "react";

type ThemeMode = "light" | "dark" | "system" | "mango";

interface ThemeContextType {
  theme: ThemeMode;
  resolvedTheme: "light" | "dark" | "mango" | "system";
  setTheme: (theme: ThemeMode) => void;
  isDark: boolean;
}

const ThemeContext = createContext<ThemeContextType>({
  theme: "system",
  resolvedTheme: "system",
  setTheme: () => {},
  isDark: true,
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeMode>("system");
  const [resolvedTheme, setResolvedTheme] = useState<"light" | "dark" | "mango" | "system">("system");
  const [mounted, setMounted] = useState(false);
  const themeRef = useRef<ThemeMode>("system");

  const applyTheme = useCallback((mode: ThemeMode) => {
    const root = document.documentElement;
    root.classList.remove("dark", "mango", "system-dark");

    if (mode === "mango") {
      root.classList.add("mango");
      setResolvedTheme("mango");
    } else if (mode === "system") {
      root.classList.add("system-dark");
      setResolvedTheme("system");
    } else if (mode === "dark") {
      root.classList.add("dark");
      setResolvedTheme("dark");
    } else {
      setResolvedTheme("light");
    }
  }, []);

  // Initialization effect — runs once on mount
  useEffect(() => {
    const savedSettings = localStorage.getItem("mango_settings");
    let initialTheme: ThemeMode = "system";
    if (savedSettings) {
      try {
        const parsed = JSON.parse(savedSettings);
        if (parsed.theme && ["light", "dark", "system", "mango"].includes(parsed.theme)) {
          initialTheme = parsed.theme;
        }
      } catch {}
    }
    setThemeState(initialTheme);
    themeRef.current = initialTheme;
    applyTheme(initialTheme);
    setMounted(true);
  }, [applyTheme]);

  // Media query listener — no longer needed since system is a standalone theme
  // Kept as no-op for future use

  const setTheme = useCallback(
    (newTheme: ThemeMode) => {
      setThemeState(newTheme);
      themeRef.current = newTheme;
      applyTheme(newTheme);
      // Update localStorage without overwriting other settings
      const saved = localStorage.getItem("mango_settings");
      let settings = {};
      if (saved) {
        try {
          settings = JSON.parse(saved);
        } catch {}
      }
      localStorage.setItem("mango_settings", JSON.stringify({ ...settings, theme: newTheme }));
    },
    [applyTheme]
  );

  if (!mounted) {
    return <>{children}</>;
  }

  return (
    <ThemeContext.Provider
      value={{
        theme,
        resolvedTheme,
        setTheme,
        isDark: resolvedTheme === "dark" || resolvedTheme === "system",
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
