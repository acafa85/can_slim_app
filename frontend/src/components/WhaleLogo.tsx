"use client";

import React from "react";

export function WhaleLogo({ size = "md", className = "" }: { size?: "sm" | "md" | "lg" | "xl", className?: string }) {
  const sizes = {
    sm: "w-8 h-8 p-1.5",
    md: "w-12 h-12 p-2.5",
    lg: "w-16 h-16 p-3.5",
    xl: "w-24 h-24 p-5"
  };

  return (
    <div className={`relative ${sizes[size]} rounded-2xl bg-gradient-to-br from-[#FF8C00] to-[#FFD700] shadow-lg shadow-[#FF8C00]/20 flex items-center justify-center ${className}`}>
      <svg 
        viewBox="0 0 24 24" 
        fill="none" 
        className="w-full h-full text-mango-primary" 
        stroke="currentColor" 
        strokeWidth="2" 
        strokeLinecap="round" 
        strokeLinejoin="round"
      >
        <path d="M2 16c.5 0 1 0 1.5-.5 1-1 1-2.5 0-3.5-.5-.5-1-.5-1.5-.5s-1 0-1.5.5c-1 1-1 2.5 0 3.5.5.5 1 .5 1.5.5Z" />
        <path d="M12 18c4.4 0 8-3.6 8-8V7c0-1.1-.9-2-2-2h-3c-1.1 0-2 .9-2 2v1c0 1.1-.9 2-2 2h-1c-1.1 0-2 .9-2 2v2c0 2.2 1.8 4 4 4Z" />
        <path d="M18 10h4" />
        <path d="M10 10V5c0-1.7 1.3-3 3-3s3 1.3 3 3v2" />
      </svg>
      <div className="absolute -top-1 -right-1 w-3 h-3 bg-white rounded-full animate-pulse shadow-sm" />
    </div>
  );
}
