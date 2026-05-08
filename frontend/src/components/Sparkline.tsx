"use client";

import React from "react";

interface SparklineProps {
  data: number[];
  width?: number;
  height?: number;
  color?: string;
}

export const Sparkline: React.FC<SparklineProps> = ({
  data,
  width = 80,
  height = 32,
  color,
}) => {
  if (!data || data.length === 0) return null;

  const points = data.slice(-20);
  if (points.length < 2) return null;

  const min = Math.min(...points);
  const max = Math.max(...points);
  const range = max - min || 1;

  const padding = 2;
  const chartWidth = width - padding * 2;
  const chartHeight = height - padding * 2;

  const coords = points.map((val, i) => {
    const x = padding + (i / (points.length - 1)) * chartWidth;
    let y = padding + chartHeight - ((val - min) / range) * chartHeight;
    
    // Safety guard for NaN or Infinity
    if (isNaN(y) || !isFinite(y)) y = height / 2;
    
    return { x, y };
  });

  const linePath = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");

  const areaPath = `${linePath} L ${coords[coords.length - 1].x} ${height} L ${coords[0].x} ${height} Z`;

  const lastPoint = points[points.length - 1] || 0;
  const firstPoint = points[0] || 0;
  const isPositive = lastPoint >= firstPoint;
  const lineColor = color ?? (isPositive ? "var(--mango-success)" : "var(--mango-error)");
  const gradientId = `sparkline-gradient-${Math.random().toString(36).substring(2, 11)}`;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={lineColor} stopOpacity="0.3" />
          <stop offset="100%" stopColor={lineColor} stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <path d={areaPath} fill={`url(#${gradientId})`} />
      <path
        d={linePath}
        fill="none"
        stroke={lineColor}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
};
