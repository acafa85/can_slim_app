"use client";

import React from "react";

interface SkeletonProps {
  width?: string | number;
  height?: string | number;
  variant?: "text" | "rect" | "circle" | "chart" | "table-row" | "card";
  rows?: number; // for variant="table-row"
  className?: string;
}

const variantStyles: Record<string, string> = {
  text: "rounded-md",
  rect: "rounded-2xl",
  card: "rounded-2xl", // backward compat alias for rect
  circle: "rounded-full",
  chart: "rounded-2xl",
  "table-row": "rounded-md",
};

const defaultSizes: Record<string, { width: string; height: string }> = {
  text: { width: "100%", height: "16px" },
  rect: { width: "100%", height: "120px" },
  card: { width: "100%", height: "120px" }, // backward compat alias for rect
  circle: { width: "40px", height: "40px" },
  chart: { width: "100%", height: "200px" },
  "table-row": { width: "100%", height: "40px" },
};

const shimmerStyle = {
  background:
    "linear-gradient(90deg, var(--mango-card-elevated, #e2e4e9) 25%, var(--mango-card, #f4f5f8) 50%, var(--mango-card-elevated, #e2e4e9) 75%)",
  backgroundSize: "200% 100%",
  animation: "shimmer 1.5s infinite linear",
};

export const Skeleton: React.FC<SkeletonProps> = ({
  variant = "text",
  className = "",
  width,
  height,
  rows = 5,
}) => {
  const resolvedVariant = variant === "card" ? "rect" : variant;

  if (resolvedVariant === "table-row") {
    return (
      <div className={`space-y-2 ${className}`} style={{ width: width ?? "100%" }}>
        {Array.from({ length: rows }).map((_, i) => (
          <div
            key={i}
            className="rounded-md"
            style={{
              width: "100%",
              height: height ?? defaultSizes["table-row"].height,
              ...shimmerStyle,
            }}
          />
        ))}
      </div>
    );
  }

  if (resolvedVariant === "circle") {
    const diameter = width ?? defaultSizes.circle.width;
    return (
      <div
        className={`rounded-full ${className}`}
        style={{
          width: diameter,
          height: diameter,
          ...shimmerStyle,
        }}
      />
    );
  }

  const w = width ?? defaultSizes[resolvedVariant]?.width ?? "100%";
  const h = height ?? defaultSizes[resolvedVariant]?.height ?? "16px";

  return (
    <div
      className={`${variantStyles[resolvedVariant] ?? "rounded-md"} ${className}`}
      style={{
        width: w,
        height: h,
        ...shimmerStyle,
      }}
    />
  );
};
