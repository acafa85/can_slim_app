"use client";

import React, { useState, useRef, useEffect, useMemo } from "react";
import { Check, ChevronDown, Search, Globe, MapPin, TrendingUp, X, Star, Building2 } from "lucide-react";
import { useView, MarketRegion } from "@/context/ViewContext";
import { REGIONS_DATA, REGION_CATEGORIES, RegionInfo, getRegionsByCategory } from "@/data/regions";

export function RegionSelector() {
  const { region, setRegion } = useView();
  const [isOpen, setIsOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState<string>("composite");
  const dropdownRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const currentRegion = REGIONS_DATA.find(r => r.id === region);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Focus search when dropdown opens
  useEffect(() => {
    if (isOpen && searchRef.current) {
      setTimeout(() => searchRef.current?.focus(), 100);
    }
  }, [isOpen]);

  // Filter regions based on search and category
  const filteredRegions = useMemo(() => {
    let regions = getRegionsByCategory(activeCategory);
    if (search.trim()) {
      const term = search.toLowerCase();
      regions = REGIONS_DATA.filter(r =>
        r.name.toLowerCase().includes(term) ||
        r.nameEs.toLowerCase().includes(term) ||
        r.id.toLowerCase().includes(term) ||
        r.exchange.toLowerCase().includes(term) ||
        r.currency.toLowerCase().includes(term)
      );
    }
    return regions;
  }, [activeCategory, search]);

  // Favorite regions for quick access
  const favorites: MarketRegion[] = ["US", "CN", "JP", "GB", "DE", "GLOBAL"];

  const handleSelect = (id: MarketRegion) => {
    setRegion(id);
    setIsOpen(false);
    setSearch("");
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") {
      setIsOpen(false);
      setSearch("");
    }
    if (e.key === "Enter" && filteredRegions.length > 0) {
      handleSelect(filteredRegions[0].id);
    }
  };

  return (
    <div className="relative" ref={dropdownRef}>
      {/* ═══════════════════════════════════════════════════════════════ */}
      {/* TRIGGER BUTTON                                                  */}
      {/* ═══════════════════════════════════════════════════════════════ */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`
          group flex items-center gap-3 px-4 py-2.5 
          bg-gradient-to-r from-[rgba(255,140,0,0.06)] to-[#16162a] 
          border border-[#FF8C00]/15 hover:border-mango-accent/50
          rounded-xl shadow-lg hover:shadow-xl
          transition-all duration-300 ease-out
          ${isOpen ? 'ring-2 ring-mango-accent/50 border-mango-accent' : ''}
        `}
      >
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-mango-accent/10 flex items-center justify-center">
            <span className="text-lg">{currentRegion?.flag || "🌍"}</span>
          </div>
          <div className="text-left">
            <div className="flex items-center gap-1.5">
              <span className="text-[9px] font-black text-mango-secondary uppercase tracking-widest">Market</span>
              <div className="w-1.5 h-1.5 rounded-full bg-mango-success animate-pulse" />
            </div>
            <span className="text-xs font-bold text-mango-primary group-hover:text-mango-accent transition-colors">
              {currentRegion?.name || "Select Region"}
            </span>
          </div>
        </div>
        <ChevronDown 
          size={14} 
          className={`text-mango-secondary transition-transform duration-300 ${isOpen ? 'rotate-180' : ''}`} 
        />
      </button>

      {/* ═══════════════════════════════════════════════════════════════ */}
      {/* DROPDOWN PANEL                                                  */}
      {/* ═══════════════════════════════════════════════════════════════ */}
      {isOpen && (
        <div className="
          absolute top-full left-0 mt-2 w-[420px]
          bg-gradient-to-b from-[rgba(255,140,0,0.06)] to-[#12121f]
          border border-[#FF8C00]/15 rounded-2xl
          shadow-2xl shadow-black/50
          overflow-hidden z-[200]
          animate-in fade-in slide-in-from-top-2 duration-200
        ">
          {/* Header with search */}
          <div className="p-4 border-b border-[#FF8C00]/10">
            <div className="flex items-center gap-2 mb-3">
              <Globe size={16} className="text-mango-accent" />
              <span className="text-xs font-black text-mango-primary uppercase tracking-wider">Global Markets</span>
              <span className="ml-auto text-[9px] font-bold text-mango-accent/60">{REGIONS_DATA.length} Markets</span>
            </div>
            
            <div className="relative">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-mango-secondary" />
              <input
                ref={searchRef}
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Search markets, exchanges, currencies..."
                className="
                  w-full pl-9 pr-4 py-2.5
                  bg-[#FF8C00]/5 border border-[#FF8C00]/15
                  rounded-lg text-sm text-[#2D1B06] placeholder-mango-secondary/50
                  focus:outline-none focus:border-mango-accent/50 focus:ring-1 focus:ring-mango-accent/30
                  transition-all duration-200
                "
              />
              {search && (
                <button
                  onClick={() => setSearch("")}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-mango-secondary hover:text-[#2D1B06] transition-colors"
                >
                  <X size={14} />
                </button>
              )}
            </div>
          </div>

          {/* Quick favorites */}
          {!search && (
            <div className="px-4 py-3 border-b border-[#FF8C00]/10">
              <div className="flex items-center gap-2 mb-2">
                <Star size={12} className="text-yellow-500" />
                <span className="text-[9px] font-black text-mango-secondary uppercase tracking-wider">Quick Access</span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {favorites.map(favId => {
                  const favRegion = REGIONS_DATA.find(r => r.id === favId);
                  if (!favRegion) return null;
                  return (
                    <button
                      key={favId}
                      onClick={() => handleSelect(favId)}
                      className={`
                        flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[10px] font-bold
                        transition-all duration-200
                        ${region === favId 
                          ? 'bg-mango-accent text-[#12121f]' 
                          : 'bg-[#FF8C00]/5 text-mango-secondary hover:bg-[#FF8C00]/8 hover:text-[#2D1B06]'
                        }
                      `}
                    >
                      <span className="text-sm">{favRegion.flag}</span>
                      <span>{favRegion.id}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Category tabs */}
          {!search && (
            <div className="px-4 py-2 border-b border-[#FF8C00]/10 overflow-x-auto">
              <div className="flex gap-1 min-w-max">
                {REGION_CATEGORIES.map(cat => (
                  <button
                    key={cat.id}
                    onClick={() => setActiveCategory(cat.id)}
                    className={`
                      flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[9px] font-bold
                      uppercase tracking-wider whitespace-nowrap
                      transition-all duration-200
                      ${activeCategory === cat.id
                        ? 'bg-mango-accent/10 text-mango-accent border border-mango-accent/30'
                        : 'text-mango-secondary hover:text-[#2D1B06] hover:bg-[#FF8C00]/5 border border-transparent'
                      }
                    `}
                  >
                    <span>{cat.icon}</span>
                    <span>{cat.nameEs}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Regions list */}
          <div className="max-h-[320px] overflow-y-auto custom-scrollbar">
            {filteredRegions.length === 0 ? (
              <div className="p-8 text-center">
                <div className="text-4xl mb-3">🔍</div>
                <p className="text-sm text-mango-secondary">No markets found</p>
                <p className="text-[10px] text-mango-secondary/60 mt-1">Try a different search term</p>
              </div>
            ) : (
              <div className="p-2">
                {filteredRegions.map((r) => (
                  <RegionItem
                    key={r.id}
                    region={r}
                    isSelected={region === r.id}
                    onSelect={handleSelect}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Footer with current selection info */}
          {currentRegion && (
            <div className="p-3 border-t border-[#FF8C00]/10 bg-[#FF8C00]/3">
              <div className="flex items-center gap-3">
                <Building2 size={14} className="text-mango-accent" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-bold text-mango-primary">{currentRegion.exchange}</span>
                    <span className="text-[9px] text-mango-secondary">•</span>
                    <span className="text-[10px] font-bold text-mango-accent">{currentRegion.currency}</span>
                  </div>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-[9px] text-mango-secondary">Market Cap: {currentRegion.marketCap}</span>
                    <span className="text-[9px] text-mango-secondary">•</span>
                    <span className="text-[9px] text-mango-secondary">{currentRegion.timezone}</span>
                  </div>
                </div>
                <TrendingUp size={14} className="text-mango-success" />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// REGION ITEM COMPONENT                                                     
// ═══════════════════════════════════════════════════════════════════════════
interface RegionItemProps {
  region: RegionInfo;
  isSelected: boolean;
  onSelect: (id: MarketRegion) => void;
}

function RegionItem({ region, isSelected, onSelect }: RegionItemProps) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <button
      onClick={() => onSelect(region.id)}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className={`
        w-full flex items-center gap-3 px-3 py-2.5 rounded-xl
        transition-all duration-200 text-left group
        ${isSelected 
          ? 'bg-mango-accent/15 border border-mango-accent/40' 
          : isHovered 
            ? 'bg-[#FF8C00]/5 border border-transparent' 
            : 'bg-transparent border border-transparent'
        }
      `}
    >
      {/* Flag & selection indicator */}
      <div className="relative">
        <div 
          className={`
            w-10 h-10 rounded-xl flex items-center justify-center
            transition-all duration-200
            ${isSelected ? 'bg-mango-accent/20' : 'bg-[#FF8C00]/5 group-hover:bg-[#FF8C00]/8'}
          `}
        >
          <span className="text-xl">{region.flag}</span>
        </div>
        {isSelected && (
          <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-mango-accent rounded-full flex items-center justify-center">
            <Check size={8} className="text-[#12121f]" />
          </div>
        )}
      </div>

      {/* Region info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className={`text-sm font-bold truncate transition-colors ${isSelected ? 'text-mango-accent' : 'text-[#2D1B06] group-hover:text-mango-primary'}`}>
            {region.name}
          </span>
          <span className="text-[9px] px-1.5 py-0.5 rounded bg-[#FF8C00]/5 text-mango-secondary font-medium">
            {region.id}
          </span>
        </div>
        <div className="flex items-center gap-2 mt-0.5">
          <MapPin size={10} className="text-mango-secondary/60" />
          <span className="text-[10px] text-mango-secondary truncate">{region.exchange}</span>
        </div>
      </div>

      {/* Stats */}
      <div className="text-right shrink-0">
        <div className={`text-[10px] font-bold ${isSelected ? 'text-mango-accent' : 'text-mango-secondary'}`}>
          {region.currency}
        </div>
        <div className="text-[9px] text-mango-secondary/60">
          {region.marketCap}
        </div>
      </div>
    </button>
  );
}
