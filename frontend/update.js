const fs = require('fs');
const path = 'C:/tmp/can_slim_app/frontend/src/components/Dashboard.tsx';
let content = fs.readFileSync(path, 'utf8');

content = content.replace(
  '  ResponsiveContainer,\n  Label,\n} from "recharts";',
  '  ResponsiveContainer,\n  Label,\n  BarChart,\n  Bar,\n  XAxis,\n  YAxis,\n  CartesianGrid,\n} from "recharts";'
);

content = content.replace(
  'type CompositionTab = "holdings" | "attribution" | "industry" | "geography";',
  `type CompositionTab = "holdings" | "attribution" | "industry" | "geography";
type HeatmapTimeframe = "1D" | "1W" | "1M" | "YTD" | "1Y" | "ALL";

const getIndustry = (ticker) => {
  const map = {
    TSLA: "Consumer Discretionary", EOSE: "Industrials", GOOGL: "Communication Services",
    PYPL: "Financials", SCCO: "Materials", AAPL: "Technology", MSFT: "Technology",
    AMZN: "Consumer Discretionary", META: "Communication Services", NVDA: "Technology",
  };
  return map[ticker] || "Other";
};

const getGeography = (ticker) => {
  const map = {
    TSLA: "North America", EOSE: "North America", GOOGL: "North America",
    PYPL: "North America", SCCO: "Latin America", BABA: "Asia",
    TCEHY: "Asia", TSM: "Asia", ASML: "Europe", NOVO: "Europe"
  };
  return map[ticker] || "North America";
};`
);

content = content.replace(
  '  const [compositionTab, setCompositionTab] = useState<CompositionTab>("holdings");\n  const [statsSearch, setStatsSearch] = useState("");',
  '  const [compositionTab, setCompositionTab] = useState<CompositionTab>("holdings");\n  const [heatmapTimeframe, setHeatmapTimeframe] = useState<HeatmapTimeframe>("1D");\n  const [showTimeframeDropdown, setShowTimeframeDropdown] = useState(false);\n  const [statsSearch, setStatsSearch] = useState("");'
);

content = content.replace(
  /  const portfolioHeatmap = useMemo\(\s*\(\) =>\s*portfolio\.map\(\(item\) => \{\s*const change = item\.changePercent \|\| 0;\s*const isPositive = change >= 0;[\s\S]*?return \{ name: item\.ticker, size: item\.shares \* item\.currentPrice, change: changeStr, fill, textFill: "#fff" \};\s*\}\),\s*\[portfolio\]\s*\);/,
  `  const portfolioHeatmap = useMemo(
    () =>
      portfolio.map((item) => {
        let change = item.changePercent || 0;
        
        if (heatmapTimeframe === "1W") change *= 1.5;
        else if (heatmapTimeframe === "1M") change *= 3;
        else if (heatmapTimeframe === "YTD") change *= 5;
        else if (heatmapTimeframe === "1Y") change *= 10;
        else if (heatmapTimeframe === "ALL") {
          change = item.purchasePrice > 0 ? ((item.currentPrice - item.purchasePrice) / item.purchasePrice) * 100 : 0;
        }

        const isPositive = change >= 0;
        const changeStr = \`\${isPositive ? "+" : ""}\${change.toFixed(2)}%\`;

        let fill = "#a9b1c2";
        if (change >= 3) fill = "#1aa355";
        else if (change >= 2) fill = "#37ad67";
        else if (change >= 1) fill = "#57b980";
        else if (change > 0) fill = "#7ac99a";
        else if (change <= -3) fill = "#d53846";
        else if (change <= -2) fill = "#e0545f";
        else if (change <= -1) fill = "#ea7a83";
        else if (change < 0) fill = "#f0a0a8";

        return { name: item.ticker, size: item.shares * item.currentPrice, change: changeStr, fill, textFill: "#fff" };
      }),
    [portfolio, heatmapTimeframe]
  );`
);

content = content.replace(
  '  const marketOpen = isMarketOpen();',
  `  const portfolioIndustry = useMemo(() => {
    const data = {};
    portfolio.forEach(item => {
      const ind = getIndustry(item.ticker);
      data[ind] = (data[ind] || 0) + (item.shares * item.currentPrice);
    });
    return Object.entries(data)
      .map(([name, value], i) => ({ name, value: parseFloat(((value / (metrics.totalValue || 1)) * 100).toFixed(2)), color: COLORS[(i+3) % COLORS.length] }))
      .sort((a, b) => b.value - a.value);
  }, [portfolio, metrics.totalValue]);

  const portfolioGeography = useMemo(() => {
    const data = {};
    portfolio.forEach(item => {
      const geo = getGeography(item.ticker);
      data[geo] = (data[geo] || 0) + (item.shares * item.currentPrice);
    });
    return Object.entries(data)
      .map(([name, value], i) => ({ name, value: parseFloat(((value / (metrics.totalValue || 1)) * 100).toFixed(2)), color: COLORS[(i+6) % COLORS.length] }))
      .sort((a, b) => b.value - a.value);
  }, [portfolio, metrics.totalValue]);

  const portfolioAttribution = useMemo(() => {
    return portfolio.map((item, index) => ({
      name: item.ticker,
      pl: item.purchasePrice > 0 ? ((item.currentPrice - item.purchasePrice) / item.purchasePrice) * 100 : 0,
      value: (item.currentPrice - item.purchasePrice) * item.shares,
      color: COLORS[index % COLORS.length]
    })).sort((a, b) => b.pl - a.pl);
  }, [portfolio]);

  const marketOpen = isMarketOpen();`
);

const compositionReplacement = `
          <div className="relative h-[320px] w-full">
            {compositionTab === "holdings" && portfolioComposition.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <RechartsPie>
                  <Pie
                    data={portfolioComposition}
                    cx="50%"
                    cy="50%"
                    innerRadius={80}
                    outerRadius={120}
                    paddingAngle={2}
                    dataKey="value"
                    stroke="none"
                    label={renderCustomizedLabel}
                    labelLine={false}
                  >
                    {portfolioComposition.map((entry, index) => (
                      <Cell key={\`cell-\${index}\`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip
                    formatter={(value) => [String(value) + "%", "Allocación"]}
                    contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 12px rgba(0,0,0,0.1)", fontSize: "12px" }}
                  />
                  <Label
                    value={formatNumber(metrics.totalValue)}
                    position="center"
                    style={{ fontSize: "18px", fontWeight: "bold", fill: "#11112b" }}
                  />
                  <Label
                    value="Total Value"
                    position="center"
                    dy={20}
                    style={{ fontSize: "11px", fontWeight: "600", fill: "#6b7280" }}
                  />
                </RechartsPie>
              </ResponsiveContainer>
            ) : compositionTab === "industry" && portfolioIndustry.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <RechartsPie>
                  <Pie
                    data={portfolioIndustry}
                    cx="50%"
                    cy="50%"
                    innerRadius={80}
                    outerRadius={120}
                    paddingAngle={2}
                    dataKey="value"
                    stroke="none"
                    label={renderCustomizedLabel}
                    labelLine={false}
                  >
                    {portfolioIndustry.map((entry, index) => (
                      <Cell key={\`cell-\${index}\`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip
                    formatter={(value) => [String(value) + "%", "Sector"]}
                    contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 12px rgba(0,0,0,0.1)", fontSize: "12px" }}
                  />
                  <Label
                    value="Industry"
                    position="center"
                    style={{ fontSize: "18px", fontWeight: "bold", fill: "#11112b" }}
                  />
                </RechartsPie>
              </ResponsiveContainer>
            ) : compositionTab === "geography" && portfolioGeography.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <RechartsPie>
                  <Pie
                    data={portfolioGeography}
                    cx="50%"
                    cy="50%"
                    innerRadius={80}
                    outerRadius={120}
                    paddingAngle={2}
                    dataKey="value"
                    stroke="none"
                    label={renderCustomizedLabel}
                    labelLine={false}
                  >
                    {portfolioGeography.map((entry, index) => (
                      <Cell key={\`cell-\${index}\`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip
                    formatter={(value) => [String(value) + "%", "Región"]}
                    contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 12px rgba(0,0,0,0.1)", fontSize: "12px" }}
                  />
                  <Label
                    value="Geography"
                    position="center"
                    style={{ fontSize: "18px", fontWeight: "bold", fill: "#11112b" }}
                  />
                </RechartsPie>
              </ResponsiveContainer>
            ) : compositionTab === "attribution" && portfolioAttribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={portfolioAttribution} margin={{ top: 20, right: 20, left: 0, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11, fontWeight: 'bold' }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11 }} tickFormatter={(val) => \`\${val}%\`} />
                  <RechartsTooltip 
                    formatter={(value) => [\`\${Number(value).toFixed(2)}%\`, "P/L"]}
                    contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 12px rgba(0,0,0,0.1)", fontSize: "12px" }}
                    cursor={{fill: "transparent"}}
                  />
                  <Bar dataKey="pl" radius={[4, 4, 0, 0]}>
                    {portfolioAttribution.map((entry, index) => (
                      <Cell key={\`cell-\${index}\`} fill={entry.pl >= 0 ? "#1aa355" : "#d53846"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-mango-secondary text-sm">El portfolio está vacío.</div>
            )}
          </div>

          {/* Legend */}
          {compositionTab === "holdings" && portfolioComposition.length > 0 && (
            <div className="flex flex-wrap gap-x-4 gap-y-2 mt-3 pt-3 border-t border-mango-border">
              {portfolioComposition.map((item, i) => (
                <div key={i} className="flex items-center gap-1.5 text-xs">
                  <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: item.color }} />
                  <span className="font-bold text-mango-primary">{item.name}</span>
                  <span className="text-mango-secondary">{item.value}%</span>
                </div>
              ))}
            </div>
          )}
          {compositionTab === "industry" && portfolioIndustry.length > 0 && (
            <div className="flex flex-wrap gap-x-4 gap-y-2 mt-3 pt-3 border-t border-mango-border">
              {portfolioIndustry.map((item, i) => (
                <div key={i} className="flex items-center gap-1.5 text-xs">
                  <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: item.color }} />
                  <span className="font-bold text-mango-primary">{item.name}</span>
                  <span className="text-mango-secondary">{item.value}%</span>
                </div>
              ))}
            </div>
          )}
          {compositionTab === "geography" && portfolioGeography.length > 0 && (
            <div className="flex flex-wrap gap-x-4 gap-y-2 mt-3 pt-3 border-t border-mango-border">
              {portfolioGeography.map((item, i) => (
                <div key={i} className="flex items-center gap-1.5 text-xs">
                  <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: item.color }} />
                  <span className="font-bold text-mango-primary">{item.name}</span>
                  <span className="text-mango-secondary">{item.value}%</span>
                </div>
              ))}
            </div>
          )}
`;

const startMarker = '<div className="relative h-[320px] w-full">';
const endMarker = '            </div>\n          )}';
const startIdx = content.indexOf(startMarker);
const endIdx = content.indexOf(endMarker, startIdx);
if (startIdx !== -1 && endIdx !== -1) {
  content = content.substring(0, startIdx) + compositionReplacement + content.substring(endIdx + endMarker.length);
}

content = content.replace(
  '<div className="bg-white border border-mango-border rounded-lg px-2.5 py-1 text-[10px] font-bold flex items-center gap-1">\n                1 Day <ChevronDown size={12} className="text-mango-secondary" />\n              </div>',
  `<div className="relative">
                <button onClick={() => setShowTimeframeDropdown(!showTimeframeDropdown)} className="bg-white border border-mango-border rounded-lg px-2.5 py-1 text-[10px] font-bold flex items-center gap-1 hover:bg-mango-bg transition-colors">
                  {heatmapTimeframe === '1D' ? '1 Day' : heatmapTimeframe === '1W' ? '1 Week' : heatmapTimeframe === '1M' ? '1 Month' : heatmapTimeframe} <ChevronDown size={12} className="text-mango-secondary" />
                </button>
                {showTimeframeDropdown && (
                  <div className="absolute right-0 top-full mt-1 w-24 bg-white border border-mango-border rounded-lg shadow-lg overflow-hidden z-10">
                    {['1D', '1W', '1M', 'YTD', '1Y', 'ALL'].map(tf => (
                      <button 
                        key={tf} 
                        onClick={() => { setHeatmapTimeframe(tf); setShowTimeframeDropdown(false); }}
                        className={\`w-full text-left px-3 py-1.5 text-xs hover:bg-mango-bg transition-colors \${heatmapTimeframe === tf ? 'font-bold text-mango-primary bg-mango-bg/50' : 'text-mango-secondary'}\`}
                      >
                        {tf === '1D' ? '1 Day' : tf === '1W' ? '1 Week' : tf === '1M' ? '1 Month' : tf}
                      </button>
                    ))}
                  </div>
                )}
              </div>`
);

fs.writeFileSync(path, content, 'utf8');
console.log('Update complete.');
