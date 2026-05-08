"use client";

import React, { createContext, useContext, useState, useCallback, useRef, useEffect } from "react";

// ── Interfaces ────────────────────────────────────────────────────────────────

export interface Toast {
  id: string;
  type: "error" | "warning" | "info" | "success";
  message: string;
}

interface ToastContextType {
  toasts: Toast[];
  showToast: (type: Toast["type"], message: string) => void;
  dismissToast: (id: string) => void;
}

// ── Context ───────────────────────────────────────────────────────────────────

const ToastContext = createContext<ToastContextType | null>(null);

// ── ToastContainer ────────────────────────────────────────────────────────────

const TYPE_STYLES: Record<Toast["type"], string> = {
  error:   "bg-red-600 text-[#2D1B06]",
  warning: "bg-amber-500 text-[#2D1B06]",
  info:    "bg-blue-600 text-[#2D1B06]",
  success: "bg-green-600 text-[#2D1B06]",
};

function ToastContainer({ toasts, onDismiss }: { toasts: Toast[]; onDismiss: (id: string) => void }) {
  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full" role="region" aria-live="assertive" aria-label="Notifications">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className={`flex items-start justify-between gap-3 rounded-lg px-4 py-3 shadow-lg text-sm font-medium ${TYPE_STYLES[toast.type]}`}
          role="alert"
        >
          <span className="flex-1 break-words">{toast.message}</span>
          <button
            onClick={() => onDismiss(toast.id)}
            className="shrink-0 text-[#2D1B06]/80 hover:text-[#2D1B06] transition-colors leading-none"
            aria-label="Cerrar notificación"
          >
            ×
          </button>
        </div>
      ))}
    </div>
  );
}

// ── ToastProvider ─────────────────────────────────────────────────────────────

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const timeoutsRef = useRef<Record<string, ReturnType<typeof setTimeout>>>({});

  useEffect(() => {
    return () => {
      Object.values(timeoutsRef.current).forEach(clearTimeout);
    };
  }, []);

  const showToast = useCallback(
    (type: Toast["type"], message: string) => {
      const id = typeof crypto !== "undefined" ? crypto.randomUUID() : Date.now().toString();
      setToasts((prev) => [...prev, { id, type, message }]);
      timeoutsRef.current[id] = setTimeout(() => dismissToast(id), 5000);
    },
    [dismissToast]
  );

  return (
    <ToastContext.Provider value={{ toasts, showToast, dismissToast }}>
      {children}
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </ToastContext.Provider>
  );
}

// ── useToast hook ─────────────────────────────────────────────────────────────

export function useToast(): ToastContextType {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used within a ToastProvider");
  }
  return ctx;
}
