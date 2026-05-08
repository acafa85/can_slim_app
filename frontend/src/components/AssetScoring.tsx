"use client";

import React, { useState, useEffect, useMemo } from "react";
import axios from "axios";
import { 
  ShieldCheck, 
  Zap, 
  BrainCircuit,
  TrendingUp,
  Scale
} from "lucide-react";
import { 
  Radar, 
  RadarChart, 
  PolarGrid, 
  PolarAngleAxis, 
  PolarRadiusAxis, 
  ResponsiveContainer
} from "recharts";
import { Tooltip } from "./Tooltip";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface ScoringData {
  ticker: string;
  grade: string;
  overall_conviction: number;
  models: {
    piotroski: {
      score: number;
      tests: Array<{name: string, passed: boolean, value: string}>;
    };
    altman_z: {
      score: number;
      zone: string;
      components: Array<{name: string, value: number, weighted: number}>;
    };
    beneish_m: {
      score: number;
      flag: string;
      variables: Array<{name: string, value: number}>;
    };
    magic_formula: {
      score: number;
      earnings_yield: number;
      roic: number;
      status: string;
    };
    sloan_ratio: {
      ratio: number;
      status: string;
    };
    canslim: {
      total: number;
      max: number;
      scores: Record<string, number>;
      grade: string;
    };
  };
}

export function AssetScoring({ ticker }: { ticker: string }) {
  const [data, setData] = useState<ScoringData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API_URL}/scoring/${ticker}`);
        if (response.data.status === "success") {
          setData(response.data);
        }
      } catch (err) {
        console.error("Error fetching scoring data:", err);
      } finally {
        setLoading(false);
      }
    };
    if (ticker) fetchData();
  }, [ticker]);

  const factorData = useMemo(() => {
    if (!data) return [];
    return [
      { subject: 'CAN SLIM', A: (data.models.canslim.total / 70) * 100, fullMark: 100 },
      { subject: 'Financial Health', A: (data.models.piotroski.score / 9) * 100, fullMark: 100 },
      { subject: 'Value (Magic)', A: Math.min(100, data.models.magic_formula.earnings_yield * 5), fullMark: 100 },
      { subject: 'Quality (Magic)', A: Math.min(100, data.models.magic_formula.roic * 2), fullMark: 100 },
      { subject: 'Safety (Z)', A: Math.min(100, (data.models.altman_z.score / 4) * 100), fullMark: 100 },
    ];
  }, [data]);

  if (loading || !data) {
    return (
      <div className="flex flex-col items-center justify-center py-32 gap-6 bg-[#FFFAF5] rounded-[3rem] border border-[#FF8C00]/10 animate-in fade-in duration-500 max-w-[1400px] mx-auto mt-8">
        <div className="relative">
           <div className="w-20 h-20 border-4 border-[#FF8C00]/10 border-t-indigo-500 rounded-full animate-spin" />
           <div className="absolute inset-0 flex items-center justify-center">
              <BrainCircuit size={24} className="text-indigo-400 animate-pulse" />
           </div>
        </div>
        <div className="text-center">
           <h3 className="text-[#2D1B06] font-black uppercase tracking-[0.3em] text-sm mb-2">Compiling Intelligence Matrix</h3>
           <p className="text-[#8B6914] text-[10px] uppercase tracking-widest font-bold">CAN SLIM • Altman Z • Beneish • Magic Formula</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-12 p-4 md:p-8 max-w-[1700px] mx-auto animate-in fade-in slide-in-from-bottom-8 duration-700">
      
      {/* ─── Hero Overview Card ─── */}
      <div className="bg-[#FFFAF5] rounded-[3.5rem] border border-[#FF8C00]/15 p-8 md:p-16 shadow-2xl relative overflow-hidden flex flex-col xl:flex-row justify-between items-center gap-12">
         {/* Background Effects */}
         <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-indigo-500/10 rounded-full blur-[140px] pointer-events-none" />
         <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-mango-accent/5 rounded-full blur-[120px] pointer-events-none" />
         
         <div className="relative z-10 flex-1">
            <div className="flex items-center gap-4 mb-8">
                <div className="bg-indigo-500/20 p-5 rounded-3xl border border-indigo-500/30 shadow-[0_0_20px_rgba(99,102,241,0.2)]">
                    <ShieldCheck className="text-indigo-400" size={36} />
                </div>
                <div>
                    <h2 className="text-5xl font-black text-[#2D1B06] tracking-tighter">Institutional Intelligence matrix</h2>
                    <div className="flex items-center gap-3 mt-2">
                        <span className="w-2 h-2 rounded-full bg-mango-success animate-pulse" />
                        <p className="text-[11px] font-black text-[#8B6914] uppercase tracking-[0.4em]">Audit Node: {ticker} • Advanced Scrutiny</p>
                    </div>
                </div>
            </div>
            <p className="text-[#8B6914] font-medium leading-relaxed max-w-3xl text-base">
                Evaluación multidimensional de {ticker} procesando modelos algorítmicos ganadores de Wall Street. Deconstruimos la salud financiera, la calidad del crecimiento y la probabilidad de manipulación contable en tiempo real.
            </p>
         </div>

         <div className="relative z-10 flex items-center gap-12 bg-[#FFF3E0] p-10 rounded-[3rem] border border-[#FF8C00]/15 shadow-3xl backdrop-blur-xl">
             <div className="text-center group">
                 <div className="flex items-center justify-center gap-2 mb-3">
                    <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest">Grade</p>
                    <Tooltip content="Nota compuesta basada en la convicción de todos los modelos (Piotroski, Altman, Beneish, CANSLIM, Magic Formula)." />
                 </div>
                 <div className="text-8xl font-black bg-clip-text text-transparent bg-gradient-to-br from-mango-accent to-indigo-400 drop-shadow-2xl group-hover:scale-110 transition-transform duration-500">
                     {data.grade}
                 </div>
             </div>
             <div className="w-px h-32 bg-[#FF8C00]/8" />
             <div className="text-center">
                 <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mb-4">Market Conviction</p>
                 <div className="relative w-28 h-28 mx-auto flex items-center justify-center">
                    <svg className="w-full h-full -rotate-90 absolute inset-0" viewBox="0 0 36 36">
                      <circle cx="18" cy="18" r="16" fill="none" className="stroke-white/5" strokeWidth="3"></circle>
                      <circle cx="18" cy="18" r="16" fill="none" className="stroke-mango-accent" strokeWidth="3" 
                        strokeDasharray={`${data.overall_conviction}, 100`} strokeLinecap="round" style={{ transition: 'stroke-dasharray 2s ease' }}></circle>
                    </svg>
                    <span className="text-4xl font-black text-[#2D1B06]">{data.overall_conviction}<span className="text-xs text-[#2D1B06]/40">%</span></span>
                 </div>
             </div>
         </div>
      </div>

      {/* ─── Main Models Matrix ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* CAN SLIM Audit */}
          <div className="bg-[#FFF8F0] rounded-[3rem] border border-[#FF8C00]/10 p-10 shadow-2xl relative group hover:border-mango-accent/30 transition-all overflow-hidden flex flex-col">
              <div className="absolute top-0 right-0 p-8 opacity-5 group-hover:scale-125 transition-transform duration-700">
                 <TrendingUp size={120} />
              </div>
              <div className="flex items-center justify-between mb-8 relative z-10">
                 <div className="flex items-center gap-3">
                    <div className="w-2 h-8 bg-mango-accent rounded-full" />
                    <div>
                        <h3 className="text-2xl font-black text-[#2D1B06] tracking-tight">CAN SLIM Audit</h3>
                        <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mt-1">Growth Momentum System</p>
                    </div>
                 </div>
                 <Tooltip content="Metodología de William O'Neil que busca acciones de crecimiento explosivo. Evalúa 7 factores clave desde EPS trimestral hasta patrocinio institucional." />
              </div>

              <div className="grid grid-cols-2 gap-4 mb-8 relative z-10">
                  <div className="bg-white/[0.03] p-5 rounded-2xl border border-[#FF8C00]/10 flex flex-col items-center">
                      <p className="text-[9px] font-black text-mango-secondary uppercase mb-1">Audit Score</p>
                      <p className="text-3xl font-black text-[#2D1B06]">{data.models.canslim.total}<span className="text-sm text-[#8B6914]">/70</span></p>
                  </div>
                  <div className="bg-white/[0.03] p-5 rounded-2xl border border-[#FF8C00]/10 flex flex-col items-center justify-center">
                      <p className="text-[9px] font-black text-mango-secondary uppercase mb-1">Audit Grade</p>
                      <p className="text-2xl font-black text-mango-accent">{data.models.canslim.grade}</p>
                  </div>
              </div>

              <div className="space-y-3 relative z-10 flex-1 overflow-y-auto pr-2 custom-scrollbar">
                  {Object.entries(data.models.canslim.scores).map(([key, val]) => (
                      <div key={key} className="flex items-center justify-between bg-[#FF8C00]/3 p-4 rounded-xl border border-[#FF8C00]/10 hover:bg-[#FF8C00]/5 transition-colors">
                          <div className="flex items-center gap-3">
                              <span className="w-8 h-8 rounded-lg bg-[#3D2506] flex items-center justify-center text-xs font-black text-mango-accent">{key}</span>
                              <span className="text-xs font-bold text-[#8B6914]">
                                {key === 'C' ? 'Current Earnings' : key === 'A' ? 'Annual Growth' : key === 'N' ? 'New Catalyst' : key === 'S' ? 'Supply/Demand' : key === 'L' ? 'Leader/Laggard' : key === 'I' ? 'Institutional' : 'Market Dir'}
                              </span>
                          </div>
                          <div className="flex gap-1">
                             {[...Array(10)].map((_, i) => (
                               <div key={i} className={`w-1 h-3 rounded-full ${i < val ? 'bg-mango-accent' : 'bg-[#FF8C00]/5'}`} />
                             ))}
                          </div>
                      </div>
                  ))}
              </div>
          </div>

          {/* Altman Z-Score & Piotroski */}
          <div className="bg-[#FFF8F0] rounded-[3rem] border border-[#FF8C00]/10 p-10 shadow-2xl relative group hover:border-indigo-500/30 transition-all overflow-hidden flex flex-col gap-10">
              {/* Altman */}
              <div>
                  <div className="flex items-center justify-between mb-8 relative z-10">
                    <div className="flex items-center gap-3">
                        <div className="w-2 h-8 bg-rose-500 rounded-full" />
                        <div>
                            <h3 className="text-2xl font-black text-[#2D1B06] tracking-tight">Bankruptcy Risk</h3>
                            <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mt-1">Altman Z-Score Model</p>
                        </div>
                    </div>
                    <Tooltip content="Predice la probabilidad de quiebra en un horizonte de 2 años. Valores > 3.0 indican seguridad, < 1.8 indican peligro inminente." />
                  </div>
                  
                  <div className="flex items-end justify-between mb-6">
                      <div className="text-6xl font-black text-[#2D1B06] tracking-tighter">{(data.models.altman_z?.score ?? 0).toFixed(2)}</div>
                      <div className={`px-4 py-1.5 rounded-xl text-[10px] font-black uppercase tracking-widest border ${
                          data.models.altman_z.zone === "SEGURO" ? "bg-mango-success/10 text-mango-success border-mango-success/20" :
                          data.models.altman_z.zone === "PELIGRO" ? "bg-red-500/10 text-red-400 border-red-500/20" :
                          "bg-yellow-500/10 text-yellow-400 border-yellow-500/20"
                      }`}>
                          {data.models.altman_z.zone}
                      </div>
                  </div>
                  <div className="h-1.5 w-full bg-[#FF8C00]/5 rounded-full overflow-hidden flex">
                      <div className="h-full bg-red-500" style={{ width: '30%' }} />
                      <div className="h-full bg-yellow-500" style={{ width: '20%' }} />
                      <div className="h-full bg-mango-success" style={{ width: '50%' }} />
                      <div className="absolute bg-white w-1 h-3 -mt-0.5 shadow-[0_0_10px_white]" style={{ left: `${Math.min(100, (data.models.altman_z.score / 5) * 100)}%` }} />
                  </div>
              </div>

              {/* Piotroski */}
              <div className="flex-1 flex flex-col">
                  <div className="flex items-center justify-between mb-8 relative z-10">
                    <div className="flex items-center gap-3">
                        <div className="w-2 h-8 bg-blue-500 rounded-full" />
                        <div>
                            <h3 className="text-2xl font-black text-[#2D1B06] tracking-tight">Financial Strength</h3>
                            <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mt-1">Piotroski F-Score (9 Pts)</p>
                        </div>
                    </div>
                    <Tooltip content="Evalúa la fuerza de la posición financiera de la empresa a través de 9 criterios binarios de rentabilidad, apalancamiento y eficiencia. Score >= 7 es excelente." />
                  </div>
                  
                  <div className="grid grid-cols-3 gap-2 mb-4">
                      {[...Array(9)].map((_, i) => (
                          <div key={i} className={`h-2 rounded-full ${i < data.models.piotroski.score ? 'bg-blue-500 shadow-[0_0_10px_rgba(59,130,246,0.5)]' : 'bg-[#FF8C00]/5'}`} />
                      ))}
                  </div>
                  <div className="text-center bg-white/[0.03] p-6 rounded-2xl border border-[#FF8C00]/10">
                      <p className="text-4xl font-black text-[#2D1B06]">{data.models.piotroski.score}<span className="text-lg text-[#8B6914]">/9</span></p>
                      <p className="text-[10px] font-black text-blue-400 uppercase tracking-widest mt-2">Points Passed</p>
                  </div>
              </div>
          </div>

          {/* Beneish M-Score & Factor Matrix */}
          <div className="bg-[#FFF8F0] rounded-[3rem] border border-[#FF8C00]/10 p-10 shadow-2xl relative overflow-hidden flex flex-col gap-10">
              {/* Beneish */}
              <div>
                  <div className="flex items-center justify-between mb-8 relative z-10">
                    <div className="flex items-center gap-3">
                        <div className="w-2 h-8 bg-amber-500 rounded-full" />
                        <div>
                            <h3 className="text-2xl font-black text-[#2D1B06] tracking-tight">Earnings Integrity</h3>
                            <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mt-1">Beneish M-Score Model</p>
                        </div>
                    </div>
                    <Tooltip content="Modelo probabilístico que detecta si una empresa está manipulando sus ganancias contables. Un score superior a -1.78 sugiere manipulación." />
                  </div>
                  <div className="flex items-center justify-between bg-white/[0.03] p-6 rounded-[2rem] border border-[#FF8C00]/10">
                      <div>
                          <p className="text-3xl font-black text-[#2D1B06]">{(data.models.beneish_m?.score ?? 0).toFixed(2)}</p>
                          <p className="text-[9px] font-black text-amber-500 uppercase tracking-widest mt-1">Manipulation Index</p>
                      </div>
                      <div className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest ${
                          data.models.beneish_m.flag === "SIN INDICIOS" ? "bg-mango-success/10 text-mango-success" : "bg-red-500/10 text-red-400 animate-pulse"
                      }`}>
                          {data.models.beneish_m.flag}
                      </div>
                  </div>
              </div>

              {/* Radar Matrix */}
              <div className="flex-1 flex flex-col min-h-0">
                  <h4 className="text-[10px] font-black text-[#8B6914] uppercase tracking-[0.3em] mb-4 text-center">Intelligence Matrix Profile</h4>
                  <div className="flex-1 relative">
                     <ResponsiveContainer width="100%" height="100%">
                        <RadarChart cx="50%" cy="50%" outerRadius="65%" data={factorData}>
                          <PolarGrid stroke="#2b2b40" strokeOpacity={0.7} />
                          <PolarAngleAxis dataKey="subject" tick={{ fill: '#8B6914', fontSize: 9, fontWeight: 900 }} />
                          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                          <Radar name="Scoring" dataKey="A" stroke="#FF8C00" strokeWidth={3} fill="#FF8C00" fillOpacity={0.2} />
                        </RadarChart>
                     </ResponsiveContainer>
                  </div>
              </div>
          </div>
      </div>

      {/* ─── Bottom Intelligence Row ─── */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
          {/* Magic Formula */}
          <div className="bg-gradient-to-br from-[#3D2506] to-[#FFF3E0] rounded-[3.5rem] border border-[#FF8C00]/15 p-12 shadow-3xl relative overflow-hidden group">
              <div className="absolute top-0 right-0 p-12 opacity-5 group-hover:rotate-12 transition-transform duration-1000"><Zap size={150} /></div>
              
              <div className="flex items-center justify-between mb-10 relative z-10">
                <div className="flex items-center gap-4">
                    <div className="w-14 h-14 rounded-2xl bg-indigo-500/10 border border-indigo-500/30 flex items-center justify-center">
                        <Zap className="text-indigo-400" size={28} />
                    </div>
                    <div>
                        <h3 className="text-3xl font-black text-[#2D1B06] tracking-tight">Magic Formula Score</h3>
                        <p className="text-[10px] font-black text-indigo-400 uppercase tracking-widest mt-1">Greenblatt Quality & Value</p>
                    </div>
                </div>
                <Tooltip content="Estrategia de Joel Greenblatt que busca empresas con alta rentabilidad sobre capital (ROIC) que cotizan a precios baratos (Earnings Yield)." />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative z-10">
                  <div className="text-center md:text-left">
                      <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mb-2 flex items-center gap-2">
                        ROIC <Tooltip content="Return on Invested Capital. Mide qué tan eficiente es la empresa generando ganancias con el capital invertido." />
                      </p>
                      <p className="text-4xl font-black text-[#2D1B06]">{(data.models.magic_formula?.roic ?? 0).toFixed(1)}%</p>
                  </div>
                  <div className="text-center md:text-left">
                      <p className="text-[10px] font-black text-[#8B6914] uppercase tracking-widest mb-2 flex items-center gap-2">
                        Yield <Tooltip content="Earnings Yield (EBIT/EV). El retorno teórico si compraras toda la empresa hoy." />
                      </p>
                      <p className="text-4xl font-black text-[#2D1B06]">{(data.models.magic_formula?.earnings_yield ?? 0).toFixed(1)}%</p>
                  </div>
                  <div className="bg-[#FF8C00]/5 border border-[#FF8C00]/15 rounded-[2rem] p-6 text-center">
                      <p className="text-[10px] font-black text-mango-secondary uppercase tracking-widest mb-2">Verdict</p>
                      <p className={`text-xl font-black uppercase ${
                          data.models.magic_formula.status === "Attractive" ? "text-mango-success" : "text-[#2D1B06]"
                      }`}>{data.models.magic_formula.status}</p>
                  </div>
              </div>
          </div>

          {/* Sloan Ratio & Accruals */}
          <div className="bg-[#FFF8F0] rounded-[3.5rem] border border-[#FF8C00]/10 p-12 shadow-2xl relative overflow-hidden flex flex-col justify-center">
              <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-4">
                    <Scale size={24} className="text-amber-400" />
                    <h3 className="text-2xl font-black text-[#2D1B06] tracking-tight">Sloan Ratio Audit</h3>
                </div>
                <Tooltip content="Mide la calidad de las ganancias comparando el beneficio neto con el flujo de caja real. Ratios fuera del rango +/- 10% indican un alto componente de apuntes contables no monetarios (accruals)." />
              </div>
              
              <div className="flex flex-col md:flex-row items-center gap-10">
                  <div className="text-center">
                      <div className="text-6xl font-black text-[#2D1B06] mb-2">{(data.models.sloan_ratio?.ratio ?? 0).toFixed(1)}%</div>
                      <p className="text-[9px] font-black text-[#8B6914] uppercase tracking-widest">Calculated Ratio</p>
                  </div>
                  <div className="flex-1 bg-white/[0.03] border border-[#FF8C00]/10 rounded-3xl p-8">
                      <p className="text-xs text-[#8B6914] leading-relaxed mb-4">
                        Status: <span className={`font-black uppercase tracking-widest ${
                            data.models.sloan_ratio.status === "High Quality" ? "text-mango-success" : "text-red-400"
                        }`}>{data.models.sloan_ratio.status}</span>
                      </p>
                      <p className="text-[11px] text-[#8B6914] font-medium italic">
                        {data.models.sloan_ratio.status === "High Quality" 
                            ? "Las ganancias están respaldadas por flujo de caja real, sugiriendo integridad contable."
                            : "Existe una discrepancia significativa entre ganancias y flujo de caja. Riesgo de manipulación o debilidad operativa."}
                      </p>
                  </div>
              </div>
          </div>
      </div>

    </div>
  );
}
