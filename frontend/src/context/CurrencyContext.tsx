"use client";

import React, { createContext, useContext, useState, useEffect, ReactNode } from "react";

export type Currency = "USD" | "ARS" | "EUR";

interface CurrencyContextType {
  currency: Currency;
  setCurrency: (currency: Currency) => void;
  formatPrice: (price: number, decimals?: number) => string;
}

const CurrencyContext = createContext<CurrencyContextType | undefined>(undefined);

export function CurrencyProvider({ children }: { children: ReactNode }) {
  const [currency, setCurrencyState] = useState<Currency>("USD");

  useEffect(() => {
    const saved = localStorage.getItem("mango_settings");
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        if (parsed.currency) {
          setCurrencyState(parsed.currency);
        }
      } catch {}
    }
  }, []);

  const setCurrency = (curr: Currency) => {
    setCurrencyState(curr);
    const saved = localStorage.getItem("mango_settings");
    let settings = {};
    if (saved) {
      try {
        settings = JSON.parse(saved);
      } catch {}
    }
    localStorage.setItem("mango_settings", JSON.stringify({ ...settings, currency: curr }));
  };

  const formatPrice = (price: number, decimals: number = 2) => {
    const symbolMap: Record<Currency, string> = {
      USD: "$",
      ARS: "$",
      EUR: "€",
    };

    const formatted = price.toLocaleString(undefined, {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });

    if (currency === "EUR") {
      return `${formatted}${symbolMap[currency]}`;
    }
    return `${symbolMap[currency]}${formatted}`;
  };

  return (
    <CurrencyContext.Provider value={{ currency, setCurrency, formatPrice }}>
      {children}
    </CurrencyContext.Provider>
  );
}

export function useCurrency() {
  const context = useContext(CurrencyContext);
  if (context === undefined) {
    throw new Error("useCurrency must be used within a CurrencyProvider");
  }
  return context;
}
