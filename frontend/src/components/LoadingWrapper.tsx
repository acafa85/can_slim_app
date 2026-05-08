"use client";

import React, { useEffect, useState, useRef } from "react";
import { Skeleton } from "./Skeleton";
import { useLanguage } from "@/context/LanguageContext";
import { useTheme } from "@/context/ThemeContext";
import { AlertCircle, RefreshCw, Clock } from "lucide-react";

interface LoadingWrapperProps {
  isLoading: boolean;
  error?: string | null;
  onRetry?: () => void;
  variant?: "table" | "chart" | "card" | "default";
  className?: string;
  children: React.ReactNode;
}

const SLOW_THRESHOLD_MS = 10_000;
const TIMEOUT_THRESHOLD_MS = 30_000;

export const LoadingWrapper: React.FC<LoadingWrapperProps> = ({
  isLoading,
  error,
  onRetry,
  variant = "default",
  className = "",
  children,
}) => {
  const { t } = useLanguage();
  const { isDark } = useTheme();
  const [phase, setPhase] = useState<"loading" | "slow" | "timeout">("loading");
  const timerRef = useRef<ReturnType<typeof setTimeout>[]>([]);

  useEffect(() => {
    // Clear previous timers
    timerRef.current.forEach(clearTimeout);
    timerRef.current = [];

    if (isLoading) {
      setPhase("loading");

      const slowTimer = setTimeout(() => setPhase("slow"), SLOW_THRESHOLD_MS);
      const timeoutTimer = setTimeout(() => setPhase("timeout"), TIMEOUT_THRESHOLD_MS);

      timerRef.current = [slowTimer, timeoutTimer];
    }

    return () => {
      timerRef.current.forEach(clearTimeout);
      timerRef.current = [];
    };
  }, [isLoading]);

  // Error state
  if (error && !isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-16 gap-4">
        <AlertCircle size={40} className="text-mango-error" />
        <p className={`text-sm font-semibold ${isDark ? "text-gray-300" : "text-[#6B5210]"}`}>
          {error || t("error_loading_failed")}
        </p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold bg-mango-accent/10 text-mango-accent border border-mango-accent/20 hover:bg-mango-accent/20 transition-all"
          >
            <RefreshCw size={14} />
            {t("retry")}
          </button>
        )}
      </div>
    );
  }

  // Timeout state (30s)
  if (isLoading && phase === "timeout") {
    return (
      <div className="flex flex-col items-center justify-center py-16 gap-4">
        <AlertCircle size={40} className="text-mango-error" />
        <p className={`text-sm font-semibold ${isDark ? "text-gray-300" : "text-[#6B5210]"}`}>
          {t("loading_timeout")}
        </p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold bg-mango-accent/10 text-mango-accent border border-mango-accent/20 hover:bg-mango-accent/20 transition-all"
          >
            <RefreshCw size={14} />
            {t("retry")}
          </button>
        )}
      </div>
    );
  }

  // Loading state with skeleton
  if (isLoading) {
    return (
      <div className="w-full">
        <SkeletonVariant variant={variant} />
        {phase === "slow" && (
          <div className="flex items-center justify-center gap-3 mt-4 animate-in fade-in">
            <Clock size={14} className="text-mango-text-muted animate-pulse" />
            <span className="text-xs text-mango-text-muted font-medium">
              {t("loading_longer")}
            </span>
            {onRetry && (
              <button
                onClick={onRetry}
                className="text-xs font-bold text-mango-accent hover:underline"
              >
                {t("retry")}
              </button>
            )}
          </div>
        )}
      </div>
    );
  }

  // Content loaded — fade in
  return <div className={`animate-in fade-in ${className}`}>{children}</div>;
};

/* ── Skeleton variants matching content structure ─────────────────────── */

function SkeletonVariant({ variant }: { variant: string }) {
  switch (variant) {
    case "table":
      return (
        <div className="space-y-3">
          {/* Header row */}
          <div className="flex gap-4 px-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} variant="text" width={i === 0 ? "20%" : "15%"} height="14px" />
            ))}
          </div>
          {/* Data rows */}
          <Skeleton variant="table-row" rows={8} height="48px" />
        </div>
      );

    case "chart":
      return (
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <Skeleton variant="text" width="30%" height="20px" />
            <div className="flex gap-2">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} variant="text" width="40px" height="24px" />
              ))}
            </div>
          </div>
          <Skeleton variant="chart" height="280px" />
        </div>
      );

    case "card":
      return (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} variant="rect" height="140px" />
          ))}
        </div>
      );

    default:
      return (
        <div className="space-y-4">
          <Skeleton variant="text" width="40%" height="24px" />
          <Skeleton variant="text" width="100%" height="16px" />
          <Skeleton variant="text" width="80%" height="16px" />
          <Skeleton variant="rect" height="200px" />
        </div>
      );
  }
}

export default LoadingWrapper;
