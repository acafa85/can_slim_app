"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import axios from "axios";
import { Loader2 } from "lucide-react";
import { useView } from "@/context/ViewContext";
import { StockLogo } from "./StockLogo";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface StockItem {
  symbol: string;
  name?: string;
  price?: string;
  change_amount?: string;
  change_percentage?: string;
  volume?: string;
}

const TOP_INVESTORS = [
  { 
    name: "Warren Buffett", 
    company: "Berkshire Hathaway", 
    avatar: "https://upload.wikimedia.org/wikipedia/commons/thumb/5/51/Warren_Buffett_at_the_2015_SelectUSA_Investment_Summit.jpg/100px-Warren_Buffett_at_the_2015_SelectUSA_Investment_Summit.jpg" 
  },
  { 
    name: "Bill Gates", 
    company: "Bill & Melinda Gates Foundation Trust", 
    avatar: "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a8/Bill_Gates_2017_%28cropped%29.jpg/100px-Bill_Gates_2017_%28cropped%29.jpg" 
  },
  { 
    name: "Charlie Munger", 
    company: "Daily Journal", 
    avatar: "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d4/Charlie_Munger_%28cropped%29.jpg/100px-Charlie_Munger_%28cropped%29.jpg" 
  },
  { 
    name: "George Soros", 
    company: "Soros Fund Management", 
    avatar: "https://upload.wikimedia.org/wikipedia/commons/thumb/8/82/George_Soros_-_World_Economic_Forum_Annual_Meeting_Davos_2010.jpg/100px-George_Soros_-_World_Economic_Forum_Annual_Meeting_Davos_2010.jpg" 
  },
];

export function SearchDiscovery({ onClose }: { onClose: () => void }) {
  const { handleSearch, setView } = useView();
  const [popular, setPopular] = useState<StockItem[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Cargar activos populares del backend (Real-time)
    const fetchPopular = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API_URL}/trending/market`);
        if (response.data.most_active) {
          setPopular(response.data.most_active.slice(0, 6));
        }
      } catch (err) {
        console.error("Error fetching trending stocks:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchPopular();
  }, []);

  const handleItemClick = (symbol: string) => {
    handleSearch(symbol);
    onClose();
  };

  return (
    <div className="absolute top-[calc(100%+12px)] left-0 w-[550px] max-h-[80vh] overflow-y-auto bg-white rounded-2xl shadow-[0_10px_40px_rgba(0,0,0,0.12)] border border-mango-border z-50 animate-in fade-in slide-in-from-top-2 duration-200 hide-scrollbar">
      
      {/* Más populares - Datos reales del mercado */}
      <section>
        <div className="bg-[#D9F4FF] px-6 py-2.5 flex items-center justify-between">
          <h3 className="text-[12px] font-bold text-[#11112b] uppercase tracking-wider">Tendencias de Mercado</h3>
          {loading && <Loader2 size={12} className="animate-spin text-[#11112b]" />}
        </div>
        <div className="divide-y divide-mango-border/50 min-h-[50px]">
          {loading ? (
            <div className="py-12 flex flex-col items-center justify-center text-mango-secondary italic text-xs gap-3">
              <Loader2 className="animate-spin text-mango-accent" size={24} />
              Sincronizando con NASDAQ/NYSE...
            </div>
          ) : popular.length > 0 ? (
            popular.map((stock) => (
              <div
                key={stock.symbol}
                onClick={() => handleItemClick(stock.symbol)}
                className="flex items-center justify-between px-6 py-3.5 hover:bg-mango-bg/50 cursor-pointer transition-colors group"
              >
                <div className="flex items-center gap-4">
                  <StockLogo symbol={stock.symbol} />
                  <div>
                    <div className="font-black text-sm text-mango-primary group-hover:text-mango-accent transition-colors leading-tight">{stock.symbol}</div>
                    <div className="flex items-center gap-1.5 mt-0.5">
                      <span className="text-[10px] text-mango-secondary font-bold uppercase tracking-tight">Volumen: {Number(stock.volume).toLocaleString()}</span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-5">
                  <div className={`text-xs font-black ${(parseFloat((stock.change_percentage || "0").replace('%',''))) >= 0 ? 'text-mango-success' : 'text-mango-error'}`}>
                    {stock.change_percentage || "0.00%"}
                  </div>
                  <span className="bg-[#f0f1f5] text-[#4a4b6b] text-[10px] font-black px-2.5 py-1.5 rounded-lg border border-mango-border/50 uppercase tracking-tighter">Activo</span>
                </div>
              </div>
            ))
          ) : (
            <div className="py-8 text-center text-mango-secondary text-xs italic">
              No se han podido cargar las tendencias actuales.
            </div>
          )}
        </div>
      </section>

      {/* Top Inversores */}
      <section>
        <div className="bg-[#F0E6FF] px-6 py-2.5 flex items-center gap-2">
          <h3 className="text-[12px] font-bold text-[#11112b] uppercase tracking-wider">Top Inversores Institucionales</h3>
        </div>
        <div className="divide-y divide-mango-border/50">
          {TOP_INVESTORS.map((investor) => (
            <div
              key={investor.name}
              onClick={() => {
                setView("topinvestors");
                onClose();
              }}
              className="flex items-center justify-between px-6 py-3.5 hover:bg-mango-bg/50 cursor-pointer transition-colors group"
            >
              <div className="flex items-center gap-4">
                <InvestorAvatar name={investor.name} src={investor.avatar} />
                <div>
                  <div className="font-black text-sm text-mango-primary group-hover:text-mango-accent transition-colors leading-tight">{investor.name}</div>
                  <div className="text-[10px] text-mango-secondary font-bold mt-0.5 uppercase tracking-tighter">{investor.company}</div>
                </div>
              </div>
              <span className="bg-[#f0f1f5] text-[#4a4b6b] text-[10px] font-black px-2.5 py-1.5 rounded-lg border border-mango-border/50 uppercase tracking-tighter">Whale</span>
            </div>
          ))}
        </div>
      </section>

    </div>
  );
}

function InvestorAvatar({ name, src }: { name: string, src: string }) {
  const [error, setError] = React.useState(false);

  if (error || !src) {
    return (
      <div className="w-9 h-9 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center overflow-hidden border border-white shadow-sm border-2 border-white">
        <span className="text-[10px] font-black text-[#2D1B06]">{name.split(' ').map(n => n[0]).join('')}</span>
      </div>
    );
  }

  return (
    <div className="w-9 h-9 rounded-full bg-mango-bg border border-mango-border flex items-center justify-center overflow-hidden shadow-sm border-2 border-white">
      <Image 
        src={src} 
        alt={name}
        width={36}
        height={36}
        className="w-full h-full object-cover"
        onError={() => setError(true)}
        unoptimized
      />
    </div>
  );
}

// StockLogo local implementation removed. Using shared component.
