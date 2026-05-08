import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        mango: {
          bg:            "var(--mango-bg)",
          sidebar:       "var(--mango-sidebar)",
          card:          "var(--mango-card)",
          darkCard:      "var(--mango-darkCard)",
          primary:       "var(--mango-primary)",
          secondary:     "var(--mango-secondary, #6B6D8A)",
          accent:        "var(--mango-accent)",
          success:       "var(--mango-success)",
          warning:       "var(--mango-warning, #F59E0B)",
          error:         "var(--mango-error)",
          border:        "var(--mango-border)",
          text:          "var(--mango-text)",
          "text-muted":  "var(--mango-text-muted)",
          "text-inverse":"var(--mango-text-inverse)",
          "card-elevated":"var(--mango-card-elevated)",
          "accent-soft": "var(--mango-accent-soft)",
          "success-soft":"var(--mango-success-soft)",
          "error-soft":  "var(--mango-error-soft)",
        },
      },
      fontFamily: {
        sans: ["Plus Jakarta Sans", "Inter", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      boxShadow: {
        // Semantic tokens — map to CSS custom properties
        card:    "var(--shadow-card, 0 2px 12px rgba(0,0,0,0.06))",
        accent:  "var(--shadow-accent, 0 4px 24px rgba(99,102,241,0.18))",
        premium: "0px 1px 2px rgba(255, 140, 0, 0.05)",
        mango:   "0px 8px 24px rgba(255, 140, 0, 0.12)",
        // Elevation scale
        xs:      "0 1px 2px rgba(0,0,0,0.05)",
        sm:      "0 2px 8px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
        md:      "0 4px 20px rgba(0,0,0,0.08), 0 2px 6px rgba(0,0,0,0.05)",
        lg:      "0 8px 40px rgba(0,0,0,0.10), 0 4px 12px rgba(0,0,0,0.06)",
        xl:      "0 20px 60px rgba(0,0,0,0.12), 0 8px 24px rgba(0,0,0,0.08)",
        "3xl":   "0 35px 60px -15px rgba(255, 140, 0, 0.10)",
      },
      borderRadius: {
        xs:   "6px",
        sm:   "10px",
        md:   "14px",
        lg:   "20px",
        xl:   "28px",
        "2xl":"40px",
      },
      // Responsive height utilities for charts
      height: {
        "chart-sm": "clamp(160px, 25vh, 220px)",
        "chart-md": "clamp(200px, 30vh, 300px)",
        "chart-lg": "clamp(240px, 35vh, 380px)",
        "chart-xl": "clamp(280px, 40vh, 480px)",
      },
      animation: {
        "float":   "float 6s ease-in-out infinite",
        "shimmer": "shimmer 1.8s ease-in-out infinite",
        "marquee": "marquee 40s linear infinite",
        "fade-in": "fade-in 220ms both",
        "scale-in":"scale-in 220ms both",
      },
    },
  },
  plugins: [],
};

export default config;
