"use client";

import React, { useState, useEffect } from "react";
import Image from "next/image";

interface StockLogoProps {
  symbol: string;
  size?: 'small' | 'medium' | 'large' | 'xl' | 'xlarge';
  className?: string;
  src?: string;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function StockLogo({ symbol, size = 'medium', className = "", src }: StockLogoProps) {
  const [imgSrc, setImgSrc] = useState<string>("");
  const [error, setError] = useState(false);
  const [retryStage, setRetryStage] = useState(0); // 0: Local, 1: API Fallback, 2: Error

  useEffect(() => {
    if (src) {
      setImgSrc(src);
      return;
    }
    
    // Stage 0: Intentar localmente (descargados por el script)
    setImgSrc(`/logos/${symbol?.toUpperCase()}.png`);
    setRetryStage(0);
    setError(false);
  }, [symbol, src]);

  const handleError = () => {
    if (retryStage === 0) {
      // Stage 1: Fallback a la API
      setImgSrc(`${API_URL}/tiingo/logo/${symbol?.toUpperCase()}`);
      setRetryStage(1);
    } else {
      // Stage 2: Fallback final (Letra del Ticker)
      setError(true);
      setRetryStage(2);
    }
  };
  
  if (!symbol && !src) return null;

  let dimClass = "w-10 h-10 rounded-xl";
  let iconSize = 28;

  if (size === 'small') {
    dimClass = "w-8 h-8 rounded-lg";
    iconSize = 24;
  } else if (size === 'large') {
    dimClass = "w-16 h-16 rounded-2xl";
    iconSize = 48;
  } else if (size === 'xl') {
    dimClass = "w-24 h-24 rounded-3xl";
    iconSize = 72;
  }

  if (error) {
    return (
      <div className={`${dimClass} bg-mango-bg border border-mango-border flex items-center justify-center font-black text-mango-secondary ${className}`}>
        <span className={size === 'xl' ? 'text-3xl' : 'text-xs'}>{symbol ? symbol[0].toUpperCase() : "?"}</span>
      </div>
    );
  }

  if (!imgSrc) {
    return <div className={`${dimClass} bg-mango-bg border border-mango-border flex items-center justify-center font-black text-mango-secondary ${className}`}>
      <span className={size === 'xl' ? 'text-3xl' : 'text-xs'}>{symbol ? symbol[0].toUpperCase() : "?"}</span>
    </div>;
  }

  return (
    <div className={`${dimClass} bg-white border border-mango-border flex items-center justify-center overflow-hidden shadow-sm p-1.5 ${className}`}>
      <Image 
        src={imgSrc} 
        alt={symbol} 
        width={iconSize} 
        height={iconSize} 
        className="w-full h-full object-contain" 
        onError={handleError} 
        unoptimized 
      />
    </div>
  );
}
