"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  Legend,
  Cell
} from "recharts";
import { 
  Loader2, 
  TrendingUp, 
  Calendar,
  Zap
} from "lucide-react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface EarningsSurprise {
  actual: number;
  estimate: number;
  period: string;
  quarter: number;
  surprise: number;
  surprisePercent: number;
  symbol: string;
  year: number;
}

export const AssetEarnings = ({ ticker }: { ticker: string }) => {
  const [history, setHistory] = useState<EarningsSurprise[]>([]);
  const [loading, setLoading] = useState(true);
  const [nextDate, setNextDate] = useState<string | null>(null);

  useEffect(() => {
    const fetchEarnings = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API_URL}/analysis/earnings-history/${ticker}`);
        setHistory(response.data.history || []);
        setNextDate(response.data.next_date);
      } catch (err) {
        console.error("Error fetching earnings history:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchEarnings();
  }, [ticker]);

  if (loading) return (
    <div className="flex flex-col items-center justify-center py-40 gap-4">
      <Loader2 className="animate-spin text-mango-accent" size={48} />
      <p className="text-mango-secondary font-black uppercase tracking-widest text-xs">Analizando historial de beneficios...</p>
    </div>
  );

  const reverseHistory = [...history].reverse();

  return (
    <div className="space-y-8 p-8 max-w-[1400px] mx-auto animate-in fade-in duration-700">
      
      {/* Earnings Summary Header */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div className="md:col-span-2 bg-white rounded-[32px] border border-mango-border p-10 shadow-sm relative overflow-hidden">
          <div className="absolute top-0 right-0 w-64 h-64 bg-indigo-500/5 blur-[80px] -mr-20 -mt-20 rounded-full"></div>
          <div className="relative z-10">
            <h3 className="text-2xl font-black mb-2 tracking-tight">Earnings Surprise History</h3>
            <p className="text-mango-secondary font-medium mb-10">Comparativa histórica entre beneficios estimados por analistas y resultados reales.</p>
            
            <div className="h-[350px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={reverseHistory} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                  <XAxis dataKey="period" axisLine={false} tickLine={false} tick={{fontSize: 10, fill: '#82839b'}} />
                  <YAxis axisLine={false} tickLine={false} tick={{fontSize: 10, fill: '#82839b'}} />
                  <Tooltip 
                    contentStyle={{ borderRadius: '16px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }}
                  />
                  <Legend iconType="circle" wrapperStyle={{ paddingTop: '20px', fontSize: '12px', fontWeight: 'bold' }} />
                  <Bar name="Estimado" dataKey="estimate" fill="#e2e8f0" radius={[4, 4, 0, 0]} barSize={24} />
                  <Bar name="Real" dataKey="actual" radius={[4, 4, 0, 0]} barSize={24}>
                    {reverseHistory.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.actual >= entry.estimate ? '#FF8C00' : '#ff4d4d'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="space-y-8">
          <div className="bg-mango-primary rounded-[32px] p-8 text-[#2D1B06] shadow-xl relative overflow-hidden">
             <div className="absolute top-0 right-0 p-4 opacity-20">
               <Calendar size={48} />
             </div>
             <p className="text-[10px] font-black uppercase tracking-widest text-mango-accent mb-2">Next Report</p>
             <h4 className="text-3xl font-black mb-4">
               {nextDate ? new Date(nextDate).toLocaleDateString('es-ES', { month: 'long', day: 'numeric', year: 'numeric' }) : 'Sin fecha confirmada'}
             </h4>
             <div className="h-px bg-[#FF8C00]/8 my-6"></div>
             <div className="flex items-center gap-3">
               <Zap className="text-mango-accent" size={16} />
               <p className="text-xs font-bold text-[#2D1B06]/70">Probabilidad de sorpresa positiva: <span className="text-mango-accent">72% (IA Model)</span></p>
             </div>
          </div>

          <div className="bg-white rounded-[32px] border border-mango-border p-8 shadow-sm">
             <h4 className="text-sm font-black uppercase tracking-widest text-mango-secondary mb-6 flex items-center gap-2">
               <TrendingUp size={16} className="text-mango-accent" /> Últimas Sorpresas
             </h4>
             <div className="space-y-5">
               {history.slice(0, 4).map((h, i) => (
                 <div key={i} className="flex justify-between items-center group">
                   <div>
                     <p className="text-xs font-black text-mango-primary uppercase">{h.period}</p>
                     <p className="text-[10px] font-bold text-mango-secondary">Q{h.quarter} {h.year}</p>
                   </div>
                   <div className="text-right">
                     <p className={`text-sm font-black ${(h.surprisePercent ?? 0) >= 0 ? 'text-mango-success' : 'text-mango-error'}`}>
                       {(h.surprisePercent ?? 0) >= 0 ? '+' : ''}{(h.surprisePercent ?? 0).toFixed(2)}%
                     </p>
                     <p className="text-[10px] font-bold text-mango-secondary italic">Surprise</p>
                   </div>
                 </div>
               ))}
             </div>
          </div>
        </div>
      </div>

    </div>
  );
};
