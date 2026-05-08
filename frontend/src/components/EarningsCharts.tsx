"use client";

import React, { useMemo } from "react";
import { 
  BarChart3,
  Calendar,
  Target
} from "lucide-react";

interface HistoricalSurprise {
  date: string;
  eps_actual: number;
  eps_est: number;
  revenue_actual: number;
  revenue_est: number;
}

interface EarningsChartProps {
  historical_surprises: HistoricalSurprise[];
  symbol?: string;
  compact?: boolean;
}

export function EarningsSurpriseChart({ historical_surprises, compact = false }: EarningsChartProps) {
  const chartData = useMemo(() => {
    if (!historical_surprises || historical_surprises.length === 0) return [];
    
    return historical_surprises.map(h => {
      const eps_surprise = ((h.eps_actual - h.eps_est) / h.eps_est) * 100;
      const revenue_surprise = ((h.revenue_actual - h.revenue_est) / h.revenue_est) * 100;
      
      return {
        ...h,
        eps_surprise,
        revenue_surprise,
        isBeat: eps_surprise > 0,
        isMiss: eps_surprise < 0
      };
    }).slice(-8); // Last 8 quarters
  }, [historical_surprises]);

  const stats = useMemo(() => {
    if (chartData.length === 0) return { beats: 0, misses: 0, avgSurprise: 0, consistency: 0 };
    
    const beats = chartData.filter(d => d.isBeat).length;
    const misses = chartData.filter(d => d.isMiss).length;
    const avgSurprise = chartData.reduce((sum, d) => sum + d.eps_surprise, 0) / chartData.length;
    const consistency = (beats / chartData.length) * 100;
    
    return { beats, misses, avgSurprise, consistency };
  }, [chartData]);

  if (!historical_surprises || historical_surprises.length === 0) {
    return (
      <div className="flex items-center justify-center h-32 bg-gray-50 rounded-2xl border border-gray-100">
        <div className="text-center">
          <BarChart3 className="mx-auto text-gray-300 mb-2" size={24} />
          <p className="text-[10px] font-bold text-[#A07820] uppercase tracking-widest">No Historical Data</p>
        </div>
      </div>
    );
  }

  if (compact) {
    return (
      <div className="flex items-center gap-1 h-16">
        {chartData.map((data, i) => {
          const height = Math.min(Math.abs(data.eps_surprise) * 2, 100);
          const isPositive = data.eps_surprise > 0;
          
          return (
            <div key={i} className="flex-1 flex flex-col items-center justify-end gap-1">
              <div 
                className={`w-full rounded-t-sm transition-all duration-500 ${
                  isPositive 
                    ? 'bg-gradient-to-t from-emerald-500/30 to-emerald-500' 
                    : 'bg-gradient-to-t from-red-500/30 to-red-500'
                }`} 
                style={{ height: `${height}%` }}
              />
              <div className={`w-1 h-1 rounded-full ${isPositive ? 'bg-emerald-500' : 'bg-red-500'}`} />
            </div>
          );
        })}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Summary Stats */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-gray-50 p-3 rounded-xl border border-gray-100 text-center">
          <p className="text-[9px] font-bold text-[#A07820] uppercase mb-1">Beats</p>
          <p className="text-lg font-black text-emerald-500">{stats.beats}</p>
        </div>
        <div className="bg-gray-50 p-3 rounded-xl border border-gray-100 text-center">
          <p className="text-[9px] font-bold text-[#A07820] uppercase mb-1">Misses</p>
          <p className="text-lg font-black text-red-500">{stats.misses}</p>
        </div>
        <div className="bg-gray-50 p-3 rounded-xl border border-gray-100 text-center">
          <p className="text-[9px] font-bold text-[#A07820] uppercase mb-1">Avg Surprise</p>
          <p className={`text-lg font-black ${stats.avgSurprise > 0 ? 'text-emerald-500' : 'text-red-500'}`}>
            {stats.avgSurprise > 0 ? '+' : ''}{stats.avgSurprise.toFixed(1)}%
          </p>
        </div>
      </div>

      {/* Chart */}
      <div className="h-48 w-full bg-gray-50 rounded-2xl border border-gray-100 flex flex-col items-center justify-center relative overflow-hidden group">
        {/* Chart Title */}
        <div className="absolute top-3 left-3 flex items-center gap-2">
          <Target size={12} className="text-[#A07820]" />
          <span className="text-[8px] font-bold text-[#A07820] uppercase tracking-[0.3em]">EPS Surprise History</span>
        </div>
        
        {/* Chart Bars */}
        <div className="absolute inset-x-8 bottom-8 h-24 flex items-end gap-1.5">
          {chartData.map((data, i) => {
            const height = Math.min(Math.abs(data.eps_surprise) * 2, 100);
            const isPositive = data.eps_surprise > 0;
            
            return (
              <div key={i} className="flex-1 flex flex-col items-center gap-1">
                {/* Surprise value tooltip */}
                <div className="opacity-0 group-hover:opacity-100 transition-opacity text-[7px] font-bold text-[#8B6914] bg-white px-1 py-0.5 rounded shadow-sm mb-1">
                  {(data.eps_surprise ?? 0) > 0 ? '+' : ''}{(data.eps_surprise ?? 0).toFixed(1)}%
                </div>
                
                {/* Bar */}
                <div 
                  className={`w-full rounded-t-sm transition-all duration-500 ${
                    isPositive 
                      ? 'bg-gradient-to-t from-emerald-500/30 to-emerald-500' 
                      : 'bg-gradient-to-t from-red-500/30 to-red-500'
                  }`} 
                  style={{ height: `${height}%` }}
                />
                
                {/* Quarter label */}
                <div className="text-[6px] font-bold text-[#A07820] uppercase">
                  {data.date.split(' ')[0]}
                </div>
              </div>
            );
          })}
        </div>
        
        {/* Zero line */}
        <div className="absolute inset-x-8 bottom-1/2 h-px bg-gray-300" />
        
        {/* Legend */}
        <div className="absolute bottom-2 right-3 flex items-center gap-2">
          <div className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-sm bg-emerald-500" />
            <span className="text-[7px] font-bold text-[#8B6914]">Beat</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-sm bg-red-500" />
            <span className="text-[7px] font-bold text-[#8B6914]">Miss</span>
          </div>
        </div>
      </div>

      {/* Historical Table */}
      <div className="space-y-2">
        <h4 className="text-[9px] font-bold text-[#8B6914] uppercase tracking-widest">Quarterly Performance</h4>
        <div className="space-y-1">
          {chartData.slice().reverse().slice(0, 4).map((data, i) => (
            <div key={i} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg border border-gray-100">
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-bold text-[#6B5210]">{data.date}</span>
                <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${
                  data.isBeat ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'
                }`}>
                  {data.isBeat ? 'BEAT' : 'MISS'}
                </span>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-right">
                  <p className="text-[9px] font-bold text-[#8B6914]">EPS</p>
                  <p className="text-[10px] font-black text-gray-900">${(data.eps_actual ?? 0).toFixed(2)}</p>
                </div>
                <div className="text-right">
                  <p className="text-[9px] font-bold text-[#8B6914]">Surprise</p>
                  <p className={`text-[10px] font-black ${data.isBeat ? 'text-emerald-600' : 'text-red-600'}`}>
                    {(data.eps_surprise ?? 0) > 0 ? '+' : ''}{(data.eps_surprise ?? 0).toFixed(1)}%
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

interface OptionsActivityProps {
  call_volume: number;
  put_volume: number;
  pc_ratio: number;
  implied_volatility?: number;
  historical_volatility?: number;
}

export function OptionsActivityChart({ 
  call_volume, 
  put_volume, 
  pc_ratio, 
  implied_volatility, 
  historical_volatility 
}: OptionsActivityProps) {
  const total_volume = call_volume + put_volume;
  const call_pct = (call_volume / total_volume) * 100;
  const put_pct = (put_volume / total_volume) * 100;
  
  const getSentiment = () => {
    if (pc_ratio < 0.7) return { text: 'Bullish', color: 'text-emerald-500', bg: 'bg-emerald-50' };
    if (pc_ratio > 1.0) return { text: 'Bearish', color: 'text-red-500', bg: 'bg-red-50' };
    return { text: 'Neutral', color: 'text-[#8B6914]', bg: 'bg-gray-50' };
  };
  
  const sentiment = getSentiment();
  
  return (
    <div className="space-y-4">
      {/* Volume Distribution */}
      <div className="space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-[9px] font-bold text-[#8B6914] uppercase">Volume Distribution</span>
          <span className={`text-[9px] font-bold px-2 py-0.5 rounded ${sentiment.bg} ${sentiment.color}`}>
            {sentiment.text}
          </span>
        </div>
        
        <div className="h-4 bg-gray-200 rounded-full overflow-hidden flex">
          <div 
            className="h-full bg-emerald-500 transition-all duration-500"
            style={{ width: `${call_pct}%` }}
          />
          <div 
            className="h-full bg-red-500 transition-all duration-500"
            style={{ width: `${put_pct}%` }}
          />
        </div>
        
        <div className="flex justify-between text-[8px] font-bold">
          <span className="text-emerald-600">Calls: {(call_volume / 1000).toFixed(1)}K</span>
          <span className="text-red-600">Puts: {(put_volume / 1000).toFixed(1)}K</span>
        </div>
      </div>

      {/* P/C Ratio */}
      <div className="bg-gray-50 p-4 rounded-xl border border-gray-100">
        <div className="flex justify-between items-center mb-2">
          <span className="text-[9px] font-bold text-[#8B6914] uppercase">Put/Call Ratio</span>
          <span className="text-lg font-black text-gray-900">{pc_ratio.toFixed(2)}</span>
        </div>
        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
          <div 
            className={`h-full transition-all duration-500 ${
              pc_ratio < 0.7 ? 'bg-emerald-500' : pc_ratio > 1.0 ? 'bg-red-500' : 'bg-gray-500'
            }`}
            style={{ width: `${Math.min(pc_ratio * 50, 100)}%` }}
          />
        </div>
        <div className="flex justify-between text-[7px] font-bold text-[#A07820] mt-1">
          <span>Bullish (0.0)</span>
          <span>Neutral (1.0)</span>
          <span>Bearish (2.0)</span>
        </div>
      </div>

      {/* Volatility Comparison */}
      {implied_volatility && historical_volatility && (
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-purple-50 p-3 rounded-xl border border-purple-100 text-center">
            <p className="text-[8px] font-bold text-purple-600 uppercase mb-1">Implied Vol</p>
            <p className="text-lg font-black text-purple-900">{implied_volatility.toFixed(1)}%</p>
          </div>
          <div className="bg-blue-50 p-3 rounded-xl border border-blue-100 text-center">
            <p className="text-[8px] font-bold text-blue-600 uppercase mb-1">Historical Vol</p>
            <p className="text-lg font-black text-blue-900">{historical_volatility.toFixed(1)}%</p>
          </div>
        </div>
      )}
    </div>
  );
}

interface OwnershipChartProps {
  institutional_ownership: number;
  short_interest: number;
  insider_ownership?: number;
  top_holders?: Array<{ name: string; ownership: number }>;
}

export function OwnershipChart({ 
  institutional_ownership, 
  short_interest, 
  insider_ownership = 2.5,
  top_holders = []
}: OwnershipChartProps) {
  const public_ownership = 100 - institutional_ownership - insider_ownership;
  
  return (
    <div className="space-y-4">
      {/* Ownership Breakdown */}
      <div className="space-y-3">
        <div className="flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-emerald-500" />
            <span className="text-[10px] font-bold text-[#6B5210]">Institutional</span>
          </div>
          <span className="text-sm font-black text-gray-900">{institutional_ownership.toFixed(1)}%</span>
        </div>
        
        <div className="h-3 bg-gray-200 rounded-full overflow-hidden flex">
          <div 
            className="h-full bg-emerald-500 transition-all duration-500"
            style={{ width: `${institutional_ownership}%` }}
          />
          <div 
            className="h-full bg-blue-500 transition-all duration-500"
            style={{ width: `${insider_ownership}%` }}
          />
          <div 
            className="h-full bg-gray-400 transition-all duration-500"
            style={{ width: `${public_ownership}%` }}
          />
        </div>
        
        <div className="flex justify-between text-[8px] font-bold">
          <span className="text-emerald-600">Institutional</span>
          <span className="text-blue-600">Insider</span>
          <span className="text-[#8B6914]">Public</span>
        </div>
      </div>

      {/* Short Interest */}
      <div className="bg-gray-50 p-4 rounded-xl border border-gray-100">
        <div className="flex justify-between items-center mb-2">
          <span className="text-[9px] font-bold text-[#8B6914] uppercase">Short Interest</span>
          <span className={`text-lg font-black ${short_interest > 5 ? 'text-red-500' : 'text-gray-900'}`}>
            {short_interest.toFixed(1)}%
          </span>
        </div>
        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
          <div 
            className={`h-full transition-all duration-500 ${
              short_interest > 10 ? 'bg-red-500' : short_interest > 5 ? 'bg-yellow-500' : 'bg-emerald-500'
            }`}
            style={{ width: `${Math.min(short_interest * 10, 100)}%` }}
          />
        </div>
        <div className="flex justify-between text-[7px] font-bold text-[#A07820] mt-1">
          <span>Low</span>
          <span>High</span>
          <span>Extreme</span>
        </div>
      </div>

      {/* Top Holders */}
      {top_holders.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-[9px] font-bold text-[#8B6914] uppercase tracking-widest">Top Institutional Holders</h4>
          <div className="space-y-1.5">
            {top_holders.slice(0, 4).map((holder, i) => (
              <div key={i} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg border border-gray-100">
                <span className="text-[10px] font-bold text-[#6B5210]">{holder.name}</span>
                <span className="text-[10px] font-black text-emerald-600">{(holder.ownership ?? 0).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

interface GuidanceChartProps {
  current_quarter: {
    eps?: number;
    revenue?: number;
  };
  next_quarter?: {
    eps?: number;
    revenue?: number;
  };
  full_year?: {
    eps?: number;
    revenue?: number;
  };
  comment?: string;
}

export function GuidanceChart({ current_quarter, comment }: GuidanceChartProps) {
  return (
    <div className="space-y-4">
      {/* Guidance Summary */}
      <div className="bg-cyan-50 p-4 rounded-xl border border-cyan-100">
        <div className="flex items-center gap-2 mb-3">
          <Calendar size={14} className="text-cyan-600" />
          <span className="text-[10px] font-bold text-cyan-700 uppercase tracking-widest">Forward Guidance</span>
        </div>
        
        <div className="grid grid-cols-2 gap-3 mb-4">
          <div>
            <p className="text-[8px] font-bold text-cyan-600 uppercase mb-1">EPS Guidance</p>
            <p className="text-lg font-black text-cyan-900">${current_quarter.eps?.toFixed(2) || 'N/A'}</p>
          </div>
          <div>
            <p className="text-[8px] font-bold text-cyan-600 uppercase mb-1">Revenue Guidance</p>
            <p className="text-lg font-black text-cyan-900">
              {current_quarter.revenue ? `$${(current_quarter.revenue / 1e9).toFixed(2)}B` : 'N/A'}
            </p>
          </div>
        </div>
        
        {comment && (
          <div className="pt-3 border-t border-cyan-200">
            <p className="text-[9px] font-bold text-cyan-600 uppercase mb-1">Management Commentary</p>
            <p className="text-xs text-cyan-800 italic">&quot;{comment}&quot;</p>
          </div>
        )}
      </div>

      {/* Guidance Trend */}
      <div className="space-y-2">
        <h4 className="text-[9px] font-bold text-[#8B6914] uppercase tracking-widest">Guidance Trend</h4>
        <div className="flex items-center gap-2">
          <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
            <div className="h-full bg-gradient-to-r from-cyan-400 to-cyan-600 rounded-full" style={{ width: '75%' }} />
          </div>
          <span className="text-[8px] font-bold text-[#8B6914]">Increasing</span>
        </div>
      </div>

      {/* Comparison with Consensus */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-gray-50 p-3 rounded-xl border border-gray-100 text-center">
          <p className="text-[8px] font-bold text-[#8B6914] uppercase mb-1">vs Consensus</p>
          <p className="text-sm font-black text-emerald-600">+2.3%</p>
        </div>
        <div className="bg-gray-50 p-3 rounded-xl border border-gray-100 text-center">
          <p className="text-[8px] font-bold text-[#8B6914] uppercase mb-1">YoY Growth</p>
          <p className="text-sm font-black text-emerald-600">+15.8%</p>
        </div>
      </div>
    </div>
  );
}
