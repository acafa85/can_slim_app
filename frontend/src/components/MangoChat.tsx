"use client";

import React, { useState, useRef, useEffect, useCallback } from "react";
import {
  Send, Bot, User, Loader2, BarChart3, ShieldAlert, PieChart,
  Activity, ScanLine, Bitcoin, Layers, Users, Newspaper, X,
  BrainCircuit, Cpu, Trash2, TrendingUp, TrendingDown,
  Target, Zap, LineChart, DollarSign, ChevronRight
} from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import ReactMarkdown from "react-markdown";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, AreaChart, Area,
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Legend,
  ComposedChart, Line, Cell, ReferenceLine
} from "recharts";
import { motion, AnimatePresence } from "framer-motion";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface Message {
  role: "user" | "assistant" | "system";
  content: string;
  id?: string;
}

type InstitutionalDataPoint = Record<string, string | number | undefined>;

interface ActiveWidgetData {
  id: string;
  type: string;
  data: InstitutionalDataPoint[];
  title: string;
  color?: string;
}

interface IntelligenceModuleDef {
  id: string;
  icon: React.ElementType;
  label: string;
  color: string;
  prompt: string;
}

const INTELLIGENCE_MODULES: IntelligenceModuleDef[] = [
  {
    id: "alpha", icon: ScanLine, label: "Alpha Scan", color: "#FF8C00",
    prompt: "Alpha Scan del mercado: top movers del día por volumen y momentum. Muestra precio, cambio %, volumen relativo. Genera chart:bar con los 5 mayores gainers y losers. Incluye niveles clave de SPY/QQQ."
  },
  {
    id: "crypto", icon: Bitcoin, label: "Crypto", color: "#f59e0b",
    prompt: "Análisis crypto de BTCUSD, ETHUSD y SOLUSD: precio, cambio 24h/7d, RSI, SMA20/50, tendencia, sentiment. Genera chart:area con BTC y chart:bar comparando RSI. Veredicto direccional."
  },
  {
    id: "etf", icon: Layers, label: "ETF X-Ray", color: "#6366f1",
    prompt: "X-Ray de SPY: top 10 holdings con peso %, concentración sectorial, expense ratio, dividend yield, beta. Genera chart:bar con holdings y chart:radar con exposición sectorial."
  },
  {
    id: "peer", icon: Users, label: "Peers", color: "#ec4899",
    prompt: "Comparativa de AAPL, MSFT, GOOGL, AMZN, META: P/E, márgenes, ROE, crecimiento revenue, deuda. Genera chart:radar con score compuesto y chart:bar con márgenes. Tabla comparativa y ranking."
  },
];

const TICKER_QUICK_ACTIONS = (ticker: string) => [
  { icon: Activity, text: "Técnico", color: "#FF8C00",
    prompt: `Análisis técnico de ${ticker}: tendencia, RSI, MACD, SMA 50/200, soportes, resistencias, volumen. Genera chart:area con precios recientes.` },
  { icon: BarChart3, text: "Fundamental", color: "#10b981",
    prompt: `Análisis fundamental de ${ticker}: P/E, P/S, márgenes, ROE, crecimiento revenue/EPS, deuda, FCF. Genera chart:bar con revenue trimestral.` },
  { icon: DollarSign, text: "Earnings", color: "#8b5cf6",
    prompt: `Análisis de earnings de ${ticker}: EPS últimos 4 trimestres, beats/misses, revenue trend, guidance. Genera chart:bar con EPS por trimestre.` },
  { icon: ShieldAlert, text: "Riesgo", color: "#ef4444",
    prompt: `Análisis de riesgo de ${ticker}: beta, volatilidad, deuda/equity, current ratio, max drawdown. Genera chart:radar con perfil de riesgo.` },
  { icon: PieChart, text: "Whales", color: "#06b6d4",
    prompt: `Análisis de ownership de ${ticker}: top holders institucionales, % institutional ownership, insider activity, short interest. Genera chart:bar con top holders.` },
];

const BASE_QUICK_ACTIONS = [
  { icon: TrendingUp, text: "Top Gainers", color: "#10b981",
    prompt: "Top 5 gainers del mercado hoy con precio, cambio % y razón del movimiento. Genera chart:bar." },
  { icon: TrendingDown, text: "Top Losers", color: "#ef4444",
    prompt: "Top 5 losers del mercado hoy con precio, cambio % y razón del movimiento. Genera chart:bar." },
  { icon: Zap, text: "Market Pulse", color: "#f59e0b",
    prompt: "Resumen del mercado: SPY, QQQ, DIA, IWM con precio y cambio %. VIX. Sectores líderes y rezagados. Genera chart:bar con índices." },
];

/** Parse chart blocks from assistant markdown */
function extractCharts(content: string): { cleanContent: string; charts: ActiveWidgetData[] } {
  const charts: ActiveWidgetData[] = [];
  const cleanContent = content.replace(/```chart:(\w+)\s*\n([\s\S]*?)```/g, (_match, type: string, json: string) => {
    try {
      const parsed = JSON.parse(json.trim());
      charts.push({
        id: `chart-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        type, data: parsed.data || [], title: parsed.title || "Chart", color: parsed.color,
      });
    } catch { /* skip malformed */ }
    return "";
  });
  return { cleanContent, charts };
}

/** Fix malformed pipe-tables from LLM output into proper markdown tables */
function fixMarkdownTables(text: string): string {
  // Find lines that look like table rows (contain | separators)
  const lines = text.split('\n');
  const result: string[] = [];
  let inTable = false;
  let headerDone = false;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    // Detect table row: starts and/or contains multiple |
    const pipeCount = (line.match(/\|/g) || []).length;
    const isSeparator = /^\|?[\s\-:|]+\|[\s\-:|]*$/.test(line);

    if (pipeCount >= 2 && !isSeparator) {
      if (!inTable) {
        inTable = true;
        headerDone = false;
      }
      // Ensure line starts and ends with |
      let fixed = line;
      if (!fixed.startsWith('|')) fixed = '| ' + fixed;
      if (!fixed.endsWith('|')) fixed = fixed + ' |';
      result.push(fixed);

      // Add separator after first row (header)
      if (!headerDone) {
        const cols = fixed.split('|').filter(c => c.trim() !== '').length;
        result.push('|' + Array(cols).fill('---').join('|') + '|');
        headerDone = true;
      }
    } else if (isSeparator && inTable) {
      // Skip duplicate separators the LLM might generate
      if (!headerDone) {
        result.push(line);
        headerDone = true;
      }
    } else {
      inTable = false;
      headerDone = false;
      result.push(lines[i]);
    }
  }
  return result.join('\n');
}

/* ── Tooltip that respects the warm theme ── */
const FinancialTooltip = ({ active, payload, label }: { active?: boolean; payload?: Array<{ value: number; dataKey: string; color: string }>; label?: string }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-[#0B0E14]/90 border border-white/10 rounded-xl px-4 py-3 shadow-[0_0_20px_rgba(0,0,0,0.5)] backdrop-blur-md">
      <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2 border-b border-white/5 pb-1">{label}</p>
      {payload.map((entry, i) => (
        <div key={i} className="flex items-center gap-3 mt-1.5">
          <div className="w-2 h-2 rounded-full shadow-[0_0_8px_currentColor]" style={{ backgroundColor: entry.color || "#FF8C00", color: entry.color || "#FF8C00" }} />
          <span className="text-[11px] font-mono font-bold text-white">
            {typeof entry.value === 'number' ? entry.value.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : entry.value}
          </span>
          <span className="text-[9px] font-black text-gray-500 uppercase tracking-widest">{entry.dataKey}</span>
        </div>
      ))}
    </div>
  );
};

const getBarColor = (value: number | undefined, baseColor: string) => {
  if (value === undefined) return baseColor;
  if (value < 0) return "#ef4444";
  return baseColor;
};

/* ── Chart Panel ── */
const ChartPanel = ({ widgets, onRemoveWidget }: { widgets: ActiveWidgetData[]; onRemoveWidget: (id: string) => void }) => {
  if (widgets.length === 0) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(255,140,0,0.06)_0%,transparent_60%)] pointer-events-none" />
        <div className="relative w-40 h-40 flex items-center justify-center">
          <div className="absolute inset-0 rounded-full bg-mango-accent/5 animate-pulse blur-[50px]" />
          <div className="absolute inset-0 border border-mango-accent/10 rounded-full animate-[spin_60s_linear_infinite]">
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-3 h-3 bg-mango-accent rounded-full shadow-[0_0_20px_#FF8C00]" />
          </div>
          <div className="absolute inset-4 border border-mango-accent/5 rounded-full animate-[spin_40s_linear_infinite_reverse]">
            <div className="absolute bottom-0 right-1/2 translate-x-1/2 w-1.5 h-1.5 bg-blue-500 rounded-full shadow-[0_0_15px_#3b82f6]" />
          </div>
          <div className="w-24 h-24 border border-white/10 rounded-full flex items-center justify-center bg-white/[0.02] backdrop-blur-2xl shadow-[inset_0_0_30px_rgba(255,140,0,0.05)]">
            <BrainCircuit size={40} className="text-mango-accent drop-shadow-[0_0_15px_rgba(255,140,0,0.6)]" />
          </div>
        </div>
        <p className="text-[13px] font-black text-gray-300 mt-6 tracking-widest uppercase">Visualización Inteligente</p>
        <p className="text-[11px] text-gray-500 mt-2 max-w-[280px] text-center font-medium leading-relaxed">Los gráficos y datos estructurados aparecerán aquí cuando solicites un análisis profundo.</p>
      </div>
    );
  }

  const gridCols = widgets.length === 1 ? "grid-cols-1" : widgets.length <= 4 ? "grid-cols-1 xl:grid-cols-2" : "grid-cols-1 xl:grid-cols-2 2xl:grid-cols-3";

  return (
    <div className={`flex-1 overflow-y-auto custom-scrollbar p-4 grid ${gridCols} gap-4 auto-rows-min`}>
      <AnimatePresence mode="popLayout">
        {widgets.map((widget) => {
          const hasNegativeValues = widget.data.some(d => typeof d.value === 'number' && d.value < 0);
          const allKeys = widget.data.length > 0 ? Object.keys(widget.data[0]).filter(k => k !== 'label' && k !== 'name') : ['value'];
          const isMultiSeries = allKeys.length > 1;

          return (
            <motion.div
              initial={{ opacity: 0, scale: 0.97, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.97, y: -8 }}
              transition={{ duration: 0.25 }}
              layout
              key={widget.id}
              className="relative bg-[#16181D]/60 border border-white/5 rounded-[1.5rem] p-5 flex flex-col shadow-lg backdrop-blur-xl hover:border-white/20 transition-all group overflow-hidden"
            >
              <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-white/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-2.5 h-2.5 rounded-full shadow-[0_0_8px_rgba(255,140,0,0.8)]" style={{ backgroundColor: widget.color || "#FF8C00" }} />
                  <h4 className="text-[12px] font-black text-white uppercase tracking-widest truncate max-w-[220px]">{widget.title}</h4>
                </div>
                <button onClick={() => onRemoveWidget(widget.id)} className="p-1.5 rounded-lg hover:bg-red-500/10 text-gray-500 hover:text-red-500 transition-all opacity-0 group-hover:opacity-100">
                  <X size={14} />
                </button>
              </div>
              <div className="w-full h-[220px]">
                <ResponsiveContainer width="100%" height="100%">
                  {widget.type === "radar" ? (
                    <RadarChart data={widget.data} cx="50%" cy="50%" outerRadius="70%">
                      <PolarGrid stroke="rgba(255,255,255,0.05)" strokeDasharray="3 3" />
                      <PolarAngleAxis dataKey="label" stroke="#94a3b8" fontSize={9} fontWeight={800} tickLine={false} />
                      <PolarRadiusAxis stroke="rgba(255,255,255,0.02)" fontSize={8} tickCount={4} />
                      <Radar dataKey="value" stroke={widget.color || "#FF8C00"} fill={widget.color || "#FF8C00"} fillOpacity={0.15} strokeWidth={2.5} dot={{ r: 3, fill: widget.color || "#FF8C00", strokeWidth: 0 }} />
                      {isMultiSeries && allKeys.filter(k => k !== 'value').map((key, idx) => {
                        const colors = ["#10b981", "#8b5cf6", "#ef4444", "#06b6d4"];
                        return <Radar key={key} dataKey={key} stroke={colors[idx % colors.length]} fill={colors[idx % colors.length]} fillOpacity={0.06} strokeWidth={1.5} />;
                      })}
                      <Tooltip content={<FinancialTooltip />} />
                      {isMultiSeries && <Legend wrapperStyle={{ fontSize: 9 }} />}
                    </RadarChart>
                  ) : widget.type === "bar" ? (
                    <ComposedChart data={widget.data} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.03)" vertical={false} />
                      <XAxis dataKey="label" tick={{ fontSize: 9, fill: "#94a3b8", fontWeight: 800 }} axisLine={{ stroke: "rgba(255,255,255,0.05)" }} tickLine={false} />
                      <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={false} tickLine={false} width={45} tickFormatter={(v: number) => v >= 1000000 ? `${(v/1000000).toFixed(1)}M` : v >= 1000 ? `${(v/1000).toFixed(0)}K` : String(v)} />
                      {hasNegativeValues && <ReferenceLine y={0} stroke="rgba(255,255,255,0.1)" strokeDasharray="3 3" />}
                      <Tooltip content={<FinancialTooltip />} cursor={{ fill: 'rgba(255,255,255,0.02)' }} />
                      <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={40}>
                        {widget.data.map((entry, index) => (
                          <Cell key={index} fill={getBarColor(entry.value as number | undefined, widget.color || "#FF8C00")} fillOpacity={0.85} />
                        ))}
                      </Bar>
                      {isMultiSeries && allKeys.filter(k => k !== 'value').map((key, idx) => {
                        const colors = ["#10b981", "#8b5cf6", "#ef4444", "#06b6d4"];
                        return <Bar key={key} dataKey={key} fill={colors[idx % colors.length]} radius={[6, 6, 0, 0]} maxBarSize={35} fillOpacity={0.7} />;
                      })}
                      {isMultiSeries && <Legend wrapperStyle={{ fontSize: 9 }} />}
                    </ComposedChart>
                  ) : widget.type === "multi" ? (
                    <ComposedChart data={widget.data} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.03)" vertical={false} />
                      <XAxis dataKey="label" tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={{ stroke: "rgba(255,255,255,0.05)" }} tickLine={false} />
                      <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={false} tickLine={false} width={45} />
                      <Tooltip content={<FinancialTooltip />} cursor={{ stroke: 'rgba(255,255,255,0.1)' }} />
                      {allKeys.map((key, idx) => {
                        const colors = ["#FF8C00", "#10b981", "#8b5cf6", "#ef4444", "#06b6d4", "#f59e0b"];
                        return <Line key={key} type="monotone" dataKey={key} stroke={colors[idx % colors.length]} strokeWidth={2} dot={{ r: 2, fill: colors[idx % colors.length] }} />;
                      })}
                      <Legend wrapperStyle={{ fontSize: 9 }} />
                    </ComposedChart>
                  ) : (
                    <AreaChart data={widget.data} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
                      <defs>
                        <linearGradient id={`grad-${widget.id}`} x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor={widget.color || "#FF8C00"} stopOpacity={0.3} />
                          <stop offset="95%" stopColor={widget.color || "#FF8C00"} stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.03)" vertical={false} />
                      <XAxis dataKey="label" tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={{ stroke: "rgba(255,255,255,0.05)" }} tickLine={false} />
                      <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={false} tickLine={false} width={45} domain={['auto', 'auto']} />
                      <Tooltip content={<FinancialTooltip />} cursor={{ stroke: 'rgba(255,255,255,0.1)' }} />
                      <Area type="monotone" dataKey="value" stroke={widget.color || "#FF8C00"} strokeWidth={2.5} fillOpacity={1} fill={`url(#grad-${widget.id})`} dot={{ r: 2, fill: widget.color || "#FF8C00", strokeWidth: 0 }} activeDot={{ r: 5, fill: widget.color || "#FF8C00", stroke: "#fff", strokeWidth: 2 }} />
                      {isMultiSeries && allKeys.filter(k => k !== 'value').map((key, idx) => {
                        const colors = ["#10b981", "#8b5cf6", "#ef4444", "#06b6d4"];
                        return <Area key={key} type="monotone" dataKey={key} stroke={colors[idx % colors.length]} strokeWidth={1.5} fill="transparent" dot={false} />;
                      })}
                      {isMultiSeries && <Legend wrapperStyle={{ fontSize: 9 }} />}
                    </AreaChart>
                  )}
                </ResponsiveContainer>
              </div>
              <div className="mt-4 pt-3 border-t border-white/5 flex items-center justify-between">
                <span className="text-[9px] font-black text-gray-500 uppercase tracking-widest">{widget.data.length} datapoints</span>
                <span className="text-[9px] font-mono text-gray-500 uppercase bg-white/[0.02] px-2 py-0.5 rounded border border-white/5">{widget.type}</span>
              </div>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
};

/* ── Main Component ── */
export function MangoChat() {
  const { language } = useLanguage();
  const initialMsg = language === "en"
    ? "Ready. Search any ticker or ask about the market."
    : "Lista. Buscá cualquier ticker o preguntá sobre el mercado.";

  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: initialMsg, id: "msg-0" },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeWidgets, setActiveWidgets] = useState<ActiveWidgetData[]>([]);
  const [activeModule, setActiveModule] = useState<string | null>(null);
  const [detectedTicker, setDetectedTicker] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages]);

  useEffect(() => {
    const lastAssistant = [...messages].reverse().find(m => m.role === "assistant");
    if (!lastAssistant || !lastAssistant.content) return;
    const { charts } = extractCharts(lastAssistant.content);
    if (charts.length > 0) {
      setActiveWidgets(prev => {
        const existingIds = new Set(prev.map(w => w.title));
        const newCharts = charts.filter(c => !existingIds.has(c.title));
        return newCharts.length > 0 ? [...prev, ...newCharts] : prev;
      });
    }
  }, [messages]);

  useEffect(() => {
    const lastUserMsg = [...messages].reverse().find(m => m.role === 'user');
    const lastAssistantMsg = [...messages].reverse().find(m => m.role === 'assistant');
    if (lastAssistantMsg) {
      const ctxMatch = lastAssistantMsg.content.match(/\[TICKER_CONTEXT:([A-Z]{1,5})\]/);
      if (ctxMatch) { setDetectedTicker(ctxMatch[1]); return; }
    }
    if (lastUserMsg) {
      const STOP_WORDS = ['AI','EL','LA','LOS','LAS','USD','ETF','UNIT','BUY','SELL','MANGO','RSI','SMA','THE','FOR','AND','NOT','ARE','HAS','HAD','TOP','ALL','NEW','HOW','WHY','DAY','LOW','HIGH','MAX','MIN','AVG','VS','DE','DEL','UN','UNA','QUE','CON','POR','PARA'];
      const words = lastUserMsg.content.match(/\b([A-Z]{2,5})\b/g) || [];
      const ticker = words.find(w => !STOP_WORDS.includes(w));
      if (ticker) { setDetectedTicker(ticker); return; }
    }
    setDetectedTicker(null);
  }, [messages]);

  const handleSend = useCallback(async (e?: React.FormEvent, directInput?: string) => {
    if (e) e.preventDefault();
    const textToSend = directInput || input;
    if (!textToSend.trim() || loading) return;

    const userMessage: Message = { role: "user", content: textToSend, id: `msg-${Date.now()}` };
    const assistantId = `msg-${Date.now() + 1}`;
    setMessages(prev => [...prev, userMessage, { role: "assistant", content: "", id: assistantId }]);
    setInput("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: [...messages, userMessage].slice(-12).map(m => ({ role: m.role, content: m.content })),
          language: language
        })
      });
      if (!response.body) throw new Error("No response body");
      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let done = false;
      let buffer = "";
      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() || "";
          for (const block of blocks) {
            if (block.startsWith("data: ")) {
              try {
                const parsed = JSON.parse(block.slice(6));
                setMessages(prev => prev.map(m => m.id === assistantId ? { ...m, content: m.content + parsed.content } : m));
              } catch { /* skip */ }
            }
          }
        }
      }
    } catch {
      setMessages(prev => prev.map(m => m.id === assistantId ? { ...m, content: m.content + "\n\n❌ Conexión interrumpida." } : m));
    } finally {
      setLoading(false);
    }
  }, [input, loading, messages, language]);

  const handleModuleClick = (mod: IntelligenceModuleDef) => {
    setActiveModule(mod.id);
    handleSend(undefined, mod.prompt);
  };

  const handleClearAll = () => {
    setMessages([{ role: "assistant", content: initialMsg, id: "msg-0" }]);
    setActiveWidgets([]);
    setActiveModule(null);
    setDetectedTicker(null);
    setInput("");
    inputRef.current?.focus();
  };

  const hasConversation = messages.length > 1;
  const quickActions = detectedTicker ? TICKER_QUICK_ACTIONS(detectedTicker) : BASE_QUICK_ACTIONS;

  return (
    <div className="h-full flex flex-col bg-[#090A0F] text-[#E2E8F0] selection:bg-mango-accent selection:text-[#090A0F] overflow-hidden relative font-sans">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(255,140,0,0.05),transparent_50%)] pointer-events-none" />
      <div className="absolute bottom-0 left-0 w-full h-[500px] bg-[radial-gradient(ellipse_at_bottom_left,rgba(59,130,246,0.03),transparent_50%)] pointer-events-none" />

      {/* ── Header ── */}
      <div className="flex-none flex items-center justify-between px-6 py-4 border-b border-white/5 bg-[#090A0F]/80 backdrop-blur-2xl z-20">
        <div className="flex items-center gap-4 min-w-0">
          <div className="p-2.5 bg-mango-accent/10 rounded-2xl border border-mango-accent/20 shadow-[0_0_15px_rgba(255,140,0,0.15)]">
            <BrainCircuit size={24} className="text-mango-accent" />
          </div>
          <div className="min-w-0">
            <h1 className="text-xl font-black tracking-tighter uppercase leading-none">
              Mango <span className="text-transparent bg-clip-text bg-gradient-to-r from-mango-accent to-yellow-400">AI</span>
            </h1>
            <div className="flex items-center gap-2 mt-1">
              <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse shadow-[0_0_10px_rgba(34,197,94,0.5)]" />
              <p className="text-[10px] font-black text-gray-400 uppercase tracking-[0.2em]">
                {language === "en" ? "Institutional Analysis" : "Análisis Institucional"}
              </p>
            </div>
          </div>
        </div>

        <div className="flex gap-2 overflow-x-auto hide-scrollbar pb-1">
          {INTELLIGENCE_MODULES.map(mod => (
            <button key={mod.id} onClick={() => handleModuleClick(mod)} disabled={loading}
              className={`flex-shrink-0 flex items-center gap-2 px-4 py-2.5 rounded-xl border text-[10px] font-black uppercase tracking-wider transition-all duration-300 disabled:opacity-40 disabled:cursor-not-allowed ${
                activeModule === mod.id
                  ? 'bg-mango-accent/10 border-mango-accent/30 shadow-[0_0_15px_rgba(255,140,0,0.1)]'
                  : 'bg-white/[0.02] border-white/5 hover:border-white/20 hover:bg-white/[0.05]'
              }`}>
              <mod.icon size={14} style={{ color: mod.color }} className={activeModule === mod.id ? 'animate-pulse' : ''} />
              <span className={activeModule === mod.id ? 'text-mango-accent drop-shadow-[0_0_5px_rgba(255,140,0,0.5)]' : 'text-gray-400'}>{mod.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* ── Main: Chat + Charts ── */}
      <div className="flex-1 flex min-h-0 relative z-10">

        {/* ── Chat (left) ── */}
        <div className="w-[420px] xl:w-[480px] 2xl:w-[540px] flex-none flex flex-col border-r border-white/5 bg-[#16181D]/60 backdrop-blur-3xl shadow-[20px_0_40px_rgba(0,0,0,0.3)] z-10">

          {/* Chat sub-header */}
          <div className="flex-none flex items-center justify-between px-6 py-3 border-b border-white/5 bg-white/[0.01]">
            <div className="flex items-center gap-3">
              <Cpu size={14} className="text-mango-accent" />
              <span className="text-[10px] font-black text-gray-300 uppercase tracking-widest">Chat Matrix</span>
              {detectedTicker && (
                <span className="flex items-center gap-1.5 px-2.5 py-0.5 bg-mango-accent/10 border border-mango-accent/20 rounded-md">
                  <Target size={10} className="text-mango-accent" />
                  <span className="text-[9px] font-black text-mango-accent tracking-widest">{detectedTicker}</span>
                </span>
              )}
            </div>
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 px-3 py-1.5 bg-white/[0.02] rounded-md border border-white/5">
                <div className={`w-1.5 h-1.5 rounded-full ${loading ? 'bg-mango-accent animate-pulse shadow-[0_0_8px_rgba(255,140,0,0.5)]' : 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.5)]'}`} />
                <span className={`text-[9px] font-black uppercase tracking-[0.2em] ${loading ? 'text-mango-accent' : 'text-green-500'}`}>
                  {loading ? (language === "en" ? "Analyzing" : "Analizando") : (language === "en" ? "Ready" : "Listo")}
                </span>
              </div>
              {hasConversation && (
                <button onClick={handleClearAll}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-white/5 hover:border-red-500/50 bg-white/[0.02] hover:bg-red-500/10 transition-all group">
                  <Trash2 size={12} className="text-gray-500 group-hover:text-red-500 transition-colors" />
                  <span className="text-[9px] font-black text-gray-500 group-hover:text-red-500 uppercase tracking-[0.2em] transition-colors">
                    {language === "en" ? "Clear" : "Limpiar"}
                  </span>
                </button>
              )}
            </div>
          </div>

          {/* Messages */}
          <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-6 custom-scrollbar scroll-smooth">
            <AnimatePresence>
              {messages.map((msg, i) => {
                const rawContent = msg.role === "assistant" ? extractCharts(msg.content).cleanContent : msg.content;
                const displayContent = msg.role === "assistant" ? fixMarkdownTables(rawContent) : rawContent;
                return (
                  <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} key={msg.id || i}
                    className={`flex items-start gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
                    <div className={`w-10 h-10 rounded-[1rem] flex items-center justify-center shrink-0 border ${
                      msg.role === 'user'
                        ? 'bg-white/5 border-white/10 text-gray-300 shadow-lg'
                        : 'bg-mango-accent/10 border-mango-accent/30 text-mango-accent shadow-[0_0_20px_rgba(255,140,0,0.15)]'
                    }`}>
                      {msg.role === 'user' ? <User size={18} /> : <Bot size={18} />}
                    </div>
                    <div className={`max-w-[85%] px-5 py-4 rounded-[1.5rem] text-[13px] leading-relaxed shadow-lg ${
                      msg.role === 'user'
                        ? 'bg-white/5 border border-white/10 text-gray-200 rounded-tr-sm'
                        : 'bg-[#1A1D24] border border-white/5 text-gray-300 rounded-tl-sm'
                    }`}>
                      <ReactMarkdown components={{
                        h1: ({children}) => <h1 className="text-[14px] font-black mb-3 text-mango-accent uppercase tracking-widest border-b border-white/10 pb-3">{children}</h1>,
                        h2: ({children}) => <h2 className="text-[12px] font-black mb-2 text-white uppercase tracking-wider flex items-center gap-2 mt-4"><span className="w-1.5 h-1.5 bg-mango-accent rounded-full shadow-[0_0_8px_rgba(255,140,0,0.8)]" />{children}</h2>,
                        h3: ({children}) => <h3 className="text-[11px] font-black mb-2 text-gray-400 uppercase tracking-widest mt-3">{children}</h3>,
                        p: ({children}) => <p className="mb-3 text-gray-300 text-[13px] leading-[1.8]">{children}</p>,
                        strong: ({children}) => <strong className="text-white font-black">{children}</strong>,
                        em: ({children}) => <em className="text-mango-accent not-italic font-bold">{children}</em>,
                        ul: ({children}) => <ul className="mb-3 text-gray-300 text-[12px] space-y-2 ml-1">{children}</ul>,
                        li: ({children}) => (
                          <li className="text-gray-300 text-[12px] flex items-start gap-2 leading-[1.7]">
                            <ChevronRight size={12} className="text-mango-accent mt-0.5 shrink-0" />
                            <span>{children}</span>
                          </li>
                        ),
                        table: ({children}) => (
                          <div className="overflow-x-auto my-4 rounded-xl border border-white/5 bg-white/[0.02]">
                            <table className="w-full text-[11px]">{children}</table>
                          </div>
                        ),
                        th: ({children}) => <th className="bg-white/[0.02] px-3 py-2.5 text-left font-black text-mango-accent border-b border-white/5 uppercase text-[10px] tracking-widest">{children}</th>,
                        td: ({children}) => <td className="px-3 py-2.5 border-b border-white/5 text-gray-300 font-mono text-[11px]">{children}</td>,
                        code: ({children}) => <code className="bg-mango-accent/10 text-mango-accent px-2 py-0.5 rounded-md text-[11px] font-mono font-bold border border-mango-accent/20">{children}</code>,
                        hr: () => <hr className="border-white/10 my-4" />,
                      }}>
                        {displayContent}
                      </ReactMarkdown>
                    </div>
                  </motion.div>
                );
              })}
            </AnimatePresence>
            {loading && (
              <div className="flex items-center gap-3 pl-1 py-2">
                <div className="flex gap-1">
                  <div className="w-1.5 h-1.5 bg-mango-accent rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                  <div className="w-1.5 h-1.5 bg-mango-accent/60 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                  <div className="w-1.5 h-1.5 bg-mango-accent/30 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
                </div>
                <span className="text-[10px] font-bold text-mango-accent uppercase tracking-wider">
                  {language === "en" ? "Analyzing..." : "Analizando..."}
                </span>
              </div>
            )}
          </div>

          {/* Input area */}
          <div className="flex-none p-5 border-t border-white/5 bg-[#16181D]/80 backdrop-blur-xl">
            {/* Quick actions */}
            <div className="mb-4">
              {detectedTicker && (
                <div className="flex items-center gap-2 mb-2.5">
                  <Target size={12} className="text-mango-accent" />
                  <span className="text-[9px] font-black text-mango-accent uppercase tracking-widest">
                    {language === "en" ? `Tools for ${detectedTicker}` : `Herramientas para ${detectedTicker}`}
                  </span>
                </div>
              )}
              <div className="flex gap-2 overflow-x-auto hide-scrollbar">
                {quickActions.map((action, i) => (
                  <button key={i} onClick={() => handleSend(undefined, action.prompt)} disabled={loading}
                    className="flex-shrink-0 flex items-center gap-2 px-4 py-2 bg-white/[0.02] border border-white/5 rounded-xl hover:border-white/20 hover:bg-white/[0.05] transition-all text-[10px] font-black uppercase tracking-wider group disabled:opacity-30 disabled:cursor-not-allowed">
                    <action.icon size={13} style={{ color: action.color }} className="opacity-70 group-hover:opacity-100 transition-opacity group-hover:scale-110" />
                    <span className="text-gray-400 group-hover:text-gray-200 transition-colors">{action.text}</span>
                  </button>
                ))}
              </div>
            </div>
            <form onSubmit={handleSend} className="flex items-center gap-3">
              <div className="relative flex-1">
                <div className="absolute -inset-0.5 bg-gradient-to-r from-mango-accent/20 to-blue-500/20 rounded-2xl blur opacity-0 focus-within:opacity-100 transition duration-500 pointer-events-none" />
                <input ref={inputRef} value={input} onChange={(e) => setInput(e.target.value)}
                  placeholder={language === "en" ? "Analyze any ticker... (e.g. AAPL, TSLA, BTC)" : "Analizá cualquier ticker... (ej. AAPL, TSLA, BTC)"}
                  className="relative w-full bg-[#090A0F] border border-white/10 focus:border-mango-accent/50 rounded-2xl px-5 py-4 text-sm text-white outline-none placeholder:text-gray-500 font-medium transition-all shadow-inner" />
              </div>
              <button type="submit" disabled={!input.trim() || loading}
                className="w-14 h-14 rounded-2xl bg-mango-accent text-[#090A0F] flex items-center justify-center hover:scale-105 active:scale-95 transition-all shadow-[0_0_20px_rgba(255,140,0,0.3)] hover:shadow-[0_0_30px_rgba(255,140,0,0.5)] disabled:opacity-30 disabled:hover:scale-100 disabled:shadow-none shrink-0 border border-white/20">
                <Send size={20} />
              </button>
            </form>
          </div>
        </div>

        {/* ── Charts (right) ── */}
        <div className="flex-1 flex flex-col min-w-0 bg-[#090A0F] relative">
          <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:50px_50px] pointer-events-none" />

          {/* Charts header */}
          <div className="flex-none flex items-center justify-between px-6 py-4 border-b border-white/5 bg-[#16181D]/40 backdrop-blur-md relative z-10">
            <div className="flex items-center gap-3">
              <LineChart size={18} className="text-mango-accent" />
              <span className="text-[12px] font-black text-white uppercase tracking-widest">
                {language === "en" ? "Visualization Hub" : "Hub de Visualización"}
              </span>
              {activeWidgets.length > 0 && (
                <span className="text-[10px] font-black text-[#090A0F] bg-mango-accent px-2.5 py-0.5 rounded-full shadow-[0_0_10px_rgba(255,140,0,0.5)]">{activeWidgets.length}</span>
              )}
            </div>
            {activeWidgets.length > 0 && (
              <button onClick={() => setActiveWidgets([])}
                className="flex items-center gap-2 px-4 py-2 bg-white/[0.02] hover:bg-white/[0.05] border border-white/5 hover:border-white/20 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all text-gray-400 hover:text-white">
                <X size={12} />
                {language === "en" ? "Clear charts" : "Limpiar gráficos"}
              </button>
            )}
          </div>

          <div className="flex-1 relative z-10 min-h-0 flex">
            <ChartPanel widgets={activeWidgets} onRemoveWidget={(id) => setActiveWidgets(prev => prev.filter(w => w.id !== id))} />
          </div>
        </div>
      </div>
    </div>
  );
}
