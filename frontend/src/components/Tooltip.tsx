"use client";

import React, { useState, useRef, useEffect, type ReactNode } from "react";
import { Info } from "lucide-react";

interface TooltipProps {
  content: string;
  children?: ReactNode;
  size?: number;
  className?: string;
}

export const Tooltip: React.FC<TooltipProps> = ({
  content,
  children,
  size = 14,
  className = "",
}) => {
  const [visible, setVisible] = useState(false);
  const triggerRef = useRef<HTMLDivElement>(null);
  const [position, setPosition] = useState({ top: 0, left: 0 });

  useEffect(() => {
    if (visible && triggerRef.current) {
      const rect = triggerRef.current.getBoundingClientRect();
      const tooltipWidth = 320;
      const tooltipHeight = 100; // approximation
      
      let top = rect.top - 8;
      let left = rect.left + rect.width / 2;
      
      // Safety checks for viewport edges
      if (left - tooltipWidth / 2 < 10) left = tooltipWidth / 2 + 10;
      if (left + tooltipWidth / 2 > window.innerWidth - 10) left = window.innerWidth - tooltipWidth / 2 - 10;
      if (top - tooltipHeight < 10) {
          // Flip to bottom if not enough space at top
          top = rect.bottom + 8 + tooltipHeight;
      }

      setPosition({ top, left });
    }
  }, [visible]);

  return (
    <>
      <div
        ref={triggerRef}
        className={`inline-flex items-center cursor-help ${className}`}
        onMouseEnter={() => setVisible(true)}
        onMouseLeave={() => setVisible(false)}
        onFocus={() => setVisible(true)}
        onBlur={() => setVisible(false)}
      >
        {children || (
          <Info
            size={size}
            className="text-mango-secondary/60 transition-colors duration-150"
            style={{ color: visible ? "var(--mango-accent, #FF8C00)" : undefined }}
          />
        )}
      </div>

      {visible && (
        <div
          className="fixed z-[9999] pointer-events-none"
          style={{
            top: `${position.top}px`,
            left: `${position.left}px`,
            transform: "translate(-50%, -100%)",
            animation: "tooltipFadeIn 150ms ease-out forwards",
          }}
        >
          <div
            className="relative px-3 py-2 text-xs leading-relaxed text-[#2D1B06] rounded-lg shadow-lg"
            style={{
              backgroundColor: "#FFF8F0",
              maxWidth: "320px",
              border: "1px solid rgba(255,255,255,0.08)",
            }}
          >
            {content}
            <div
              className="absolute left-1/2 -translate-x-1/2"
              style={{
                bottom: "-6px",
                width: 0,
                height: 0,
                borderLeft: "6px solid transparent",
                borderRight: "6px solid transparent",
                borderTop: "6px solid #FFF8F0",
              }}
            />
          </div>
        </div>
      )}

      <style jsx global>{`
        @keyframes tooltipFadeIn {
          from {
            opacity: 0;
            transform: translate(-50%, calc(-100% + 4px));
          }
          to {
            opacity: 1;
            transform: translate(-50%, -100%);
          }
        }
      `}</style>
    </>
  );
};
