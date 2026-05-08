import { MarketRegion } from "@/context/ViewContext";

export interface RegionInfo {
  id: MarketRegion;
  name: string;
  nameEs: string;
  flag: string;
  currency: string;
  timezone: string;
  exchange: string;
  marketCap: string;
  category: "americas" | "europe" | "asiapacific" | "middleeast" | "africa" | "composite";
  parentRegion?: MarketRegion;
  color: string;
}

export const REGIONS_DATA: RegionInfo[] = [
  // ═══════════════════════════════════════════════════════════════════════════
  // AMERICAS
  // ═══════════════════════════════════════════════════════════════════════════
  { id: "US", name: "United States", nameEs: "Estados Unidos", flag: "🇺🇸", currency: "USD", timezone: "EST/PST", exchange: "NYSE/NASDAQ", marketCap: "$45.7T", category: "americas", color: "#3b82f6" },
  { id: "CA", name: "Canada", nameEs: "Canadá", flag: "🇨🇦", currency: "CAD", timezone: "EST/PST", exchange: "TSX", marketCap: "$2.9T", category: "americas", color: "#ef4444" },
  { id: "MX", name: "Mexico", nameEs: "México", flag: "🇲🇽", currency: "MXN", timezone: "CST", exchange: "BMV", marketCap: "$480B", category: "americas", color: "#22c55e" },
  { id: "BR", name: "Brazil", nameEs: "Brasil", flag: "🇧🇷", currency: "BRL", timezone: "BRT", exchange: "B3", marketCap: "$890B", category: "americas", color: "#eab308" },
  { id: "AR", name: "Argentina", nameEs: "Argentina", flag: "🇦🇷", currency: "ARS", timezone: "ART", exchange: "BYMA", marketCap: "$120B", category: "americas", color: "#60a5fa" },
  { id: "AR_BA", name: "Argentina - Buenos Aires", nameEs: "Argentina - Buenos Aires", flag: "🇦🇷", currency: "ARS", timezone: "ART", exchange: "BYMA (MULC)", marketCap: "$120B", category: "americas", color: "#93c5fd" },
  { id: "CL", name: "Chile", nameEs: "Chile", flag: "🇨🇱", currency: "CLP", timezone: "CLT", exchange: "Santiago", marketCap: "$280B", category: "americas", color: "#f97316" },
  { id: "CO", name: "Colombia", nameEs: "Colombia", flag: "🇨🇴", currency: "COP", timezone: "COT", exchange: "BVC", marketCap: "$150B", category: "americas", color: "#fbbf24" },
  { id: "PE", name: "Peru", nameEs: "Perú", flag: "🇵🇪", currency: "PEN", timezone: "PET", exchange: "BVL", marketCap: "$110B", category: "americas", color: "#84cc16" },

  // ═══════════════════════════════════════════════════════════════════════════
  // EUROPE
  // ═══════════════════════════════════════════════════════════════════════════
  { id: "GB", name: "United Kingdom", nameEs: "Reino Unido", flag: "🇬🇧", currency: "GBP", timezone: "GMT", exchange: "LSE", marketCap: "$3.4T", category: "europe", color: "#1d4ed8" },
  { id: "DE", name: "Germany", nameEs: "Alemania", flag: "🇩🇪", currency: "EUR", timezone: "CET", exchange: "XETRA/Frankfurt", marketCap: "$2.4T", category: "europe", color: "#dc2626" },
  { id: "FR", name: "France", nameEs: "Francia", flag: "🇫🇷", currency: "EUR", timezone: "CET", exchange: "Euronext Paris", marketCap: "$2.8T", category: "europe", color: "#2563eb" },
  { id: "IT", name: "Italy", nameEs: "Italia", flag: "🇮🇹", currency: "EUR", timezone: "CET", exchange: "Borsa Italiana", marketCap: "$720B", category: "europe", color: "#16a34a" },
  { id: "ES", name: "Spain", nameEs: "España", flag: "🇪🇸", currency: "EUR", timezone: "CET", exchange: "BME", marketCap: "$780B", category: "europe", color: "#ea580c" },
  { id: "NL", name: "Netherlands", nameEs: "Países Bajos", flag: "🇳🇱", currency: "EUR", timezone: "CET", exchange: "Euronext Amsterdam", marketCap: "$1.1T", category: "europe", color: "#f97316" },
  { id: "CH", name: "Switzerland", nameEs: "Suiza", flag: "🇨🇭", currency: "CHF", timezone: "CET", exchange: "SIX", marketCap: "$1.8T", category: "europe", color: "#dc2626" },
  { id: "SE", name: "Sweden", nameEs: "Suecia", flag: "🇸🇪", currency: "SEK", timezone: "CET", exchange: "Nasdaq Stockholm", marketCap: "$920B", category: "europe", color: "#3b82f6" },
  { id: "NO", name: "Norway", nameEs: "Noruega", flag: "🇳🇴", currency: "NOK", timezone: "CET", exchange: "Oslo Børs", marketCap: "$480B", category: "europe", color: "#dc2626" },
  { id: "DK", name: "Denmark", nameEs: "Dinamarca", flag: "🇩🇰", currency: "DKK", timezone: "CET", exchange: "Nasdaq Copenhagen", marketCap: "$520B", category: "europe", color: "#dc2626" },
  { id: "FI", name: "Finland", nameEs: "Finlandia", flag: "🇫🇮", currency: "EUR", timezone: "CET", exchange: "Nasdaq Helsinki", marketCap: "$290B", category: "europe", color: "#3b82f6" },
  { id: "BE", name: "Belgium", nameEs: "Bélgica", flag: "🇧🇪", currency: "EUR", timezone: "CET", exchange: "Euronext Brussels", marketCap: "$280B", category: "europe", color: "#fbbf24" },
  { id: "AT", name: "Austria", nameEs: "Austria", flag: "🇦🇹", currency: "EUR", timezone: "CET", exchange: "Wiener Börse", marketCap: "$120B", category: "europe", color: "#dc2626" },
  { id: "IE", name: "Ireland", nameEs: "Irlanda", flag: "🇮🇪", currency: "EUR", timezone: "GMT", exchange: "Euronext Dublin", marketCap: "$160B", category: "europe", color: "#16a34a" },
  { id: "PT", name: "Portugal", nameEs: "Portugal", flag: "🇵🇹", currency: "EUR", timezone: "WET", exchange: "Euronext Lisbon", marketCap: "$85B", category: "europe", color: "#16a34a" },
  { id: "PL", name: "Poland", nameEs: "Polonia", flag: "🇵🇱", currency: "PLN", timezone: "CET", exchange: "Warsaw SE", marketCap: "$200B", category: "europe", color: "#dc2626" },
  { id: "CZ", name: "Czech Republic", nameEs: "República Checa", flag: "🇨🇿", currency: "CZK", timezone: "CET", exchange: "PSE", marketCap: "$80B", category: "europe", color: "#dc2626" },
  { id: "HU", name: "Hungary", nameEs: "Hungría", flag: "🇭🇺", currency: "HUF", timezone: "CET", exchange: "BSE", marketCap: "$55B", category: "europe", color: "#1d4ed8" },
  { id: "RO", name: "Romania", nameEs: "Rumanía", flag: "🇷🇴", currency: "RON", timezone: "EET", exchange: "BVB", marketCap: "$45B", category: "europe", color: "#1d4ed8" },
  { id: "GR", name: "Greece", nameEs: "Grecia", flag: "🇬🇷", currency: "EUR", timezone: "EET", exchange: "ATHEX", marketCap: "$70B", category: "europe", color: "#3b82f6" },
  { id: "RU", name: "Russia", nameEs: "Rusia", flag: "🇷🇺", currency: "RUB", timezone: "MSK", exchange: "MOEX", marketCap: "$450B", category: "europe", color: "#dc2626" },
  { id: "UA", name: "Ukraine", nameEs: "Ucrania", flag: "🇺🇦", currency: "UAH", timezone: "EET", exchange: "PFTS", marketCap: "$25B", category: "europe", color: "#3b82f6" },

  // ═══════════════════════════════════════════════════════════════════════════
  // ASIA PACIFIC
  // ═══════════════════════════════════════════════════════════════════════════
  { id: "JP", name: "Japan", nameEs: "Japón", flag: "🇯🇵", currency: "JPY", timezone: "JST", exchange: "TSE", marketCap: "$6.2T", category: "asiapacific", color: "#dc2626" },
  { id: "HK", name: "Hong Kong", nameEs: "Hong Kong", flag: "🇭🇰", currency: "HKD", timezone: "HKT", exchange: "HKEX", marketCap: "$4.5T", category: "asiapacific", color: "#dc2626" },
  { id: "SG", name: "Singapore", nameEs: "Singapur", flag: "🇸🇬", currency: "SGD", timezone: "SGT", exchange: "SGX", marketCap: "$680B", category: "asiapacific", color: "#dc2626" },
  { id: "AU", name: "Australia", nameEs: "Australia", flag: "🇦🇺", currency: "AUD", timezone: "AEST", exchange: "ASX", marketCap: "$1.7T", category: "asiapacific", color: "#3b82f6" },
  { id: "NZ", name: "New Zealand", nameEs: "Nueva Zelanda", flag: "🇳🇿", currency: "NZD", timezone: "NZST", exchange: "NZX", marketCap: "$100B", category: "asiapacific", color: "#1d4ed8" },
  { id: "KR", name: "South Korea", nameEs: "Corea del Sur", flag: "🇰🇷", currency: "KRW", timezone: "KST", exchange: "KRX", marketCap: "$1.8T", category: "asiapacific", color: "#3b82f6" },
  { id: "TW", name: "Taiwan", nameEs: "Taiwán", flag: "🇹🇼", currency: "TWD", timezone: "CST", exchange: "TWSE", marketCap: "$1.9T", category: "asiapacific", color: "#dc2626" },
  { id: "IN", name: "India", nameEs: "India", flag: "🇮🇳", currency: "INR", timezone: "IST", exchange: "BSE/NSE", marketCap: "$4.2T", category: "asiapacific", color: "#f97316" },
  { id: "CN", name: "China", nameEs: "China", flag: "🇨🇳", currency: "CNY", timezone: "CST", exchange: "SSE/SZSE", marketCap: "$12.5T", category: "asiapacific", color: "#dc2626" },
  { id: "ID", name: "Indonesia", nameEs: "Indonesia", flag: "🇮🇩", currency: "IDR", timezone: "WIB", exchange: "IDX", marketCap: "$650B", category: "asiapacific", color: "#dc2626" },
  { id: "MY", name: "Malaysia", nameEs: "Malasia", flag: "🇲🇾", currency: "MYR", timezone: "MYT", exchange: "Bursa Malaysia", marketCap: "$380B", category: "asiapacific", color: "#1d4ed8" },
  { id: "TH", name: "Thailand", nameEs: "Tailandia", flag: "🇹🇭", currency: "THB", timezone: "ICT", exchange: "SET", marketCap: "$520B", category: "asiapacific", color: "#3b82f6" },
  { id: "PH", name: "Philippines", nameEs: "Filipinas", flag: "🇵🇭", currency: "PHP", timezone: "PHT", exchange: "PSE", marketCap: "$320B", category: "asiapacific", color: "#f97316" },
  { id: "VN", name: "Vietnam", nameEs: "Vietnam", flag: "🇻🇳", currency: "VND", timezone: "ICT", exchange: "HOSE", marketCap: "$200B", category: "asiapacific", color: "#dc2626" },

  // ═══════════════════════════════════════════════════════════════════════════
  // MIDDLE EAST
  // ═══════════════════════════════════════════════════════════════════════════
  { id: "SA", name: "Saudi Arabia", nameEs: "Arabia Saudita", flag: "🇸🇦", currency: "SAR", timezone: "AST", exchange: "Tadawul", marketCap: "$2.5T", category: "middleeast", color: "#16a34a" },
  { id: "AE", name: "UAE", nameEs: "Emiratos Árabes", flag: "🇦🇪", currency: "AED", timezone: "GST", exchange: "ADX/DFM", marketCap: "$950B", category: "middleeast", color: "#16a34a" },
  { id: "IL", name: "Israel", nameEs: "Israel", flag: "🇮🇱", currency: "ILS", timezone: "IST", exchange: "TASE", marketCap: "$580B", category: "middleeast", color: "#3b82f6" },
  { id: "TR", name: "Turkey", nameEs: "Turquía", flag: "🇹🇷", currency: "TRY", timezone: "TRT", exchange: "BIST", marketCap: "$350B", category: "middleeast", color: "#dc2626" },

  // ═══════════════════════════════════════════════════════════════════════════
  // AFRICA
  // ═══════════════════════════════════════════════════════════════════════════
  { id: "ZA", name: "South Africa", nameEs: "Sudáfrica", flag: "🇿🇦", currency: "ZAR", timezone: "SAST", exchange: "JSE", marketCap: "$420B", category: "africa", color: "#16a34a" },
  { id: "NG", name: "Nigeria", nameEs: "Nigeria", flag: "🇳🇬", currency: "NGN", timezone: "WAT", exchange: "NGX", marketCap: "$70B", category: "africa", color: "#16a34a" },
  { id: "KE", name: "Kenya", nameEs: "Kenia", flag: "🇰🇪", currency: "KES", timezone: "EAT", exchange: "NSE", marketCap: "$25B", category: "africa", color: "#1d4ed8" },
  { id: "EG", name: "Egypt", nameEs: "Egipto", flag: "🇪🇬", currency: "EGP", timezone: "EET", exchange: "EGX", marketCap: "$80B", category: "africa", color: "#ea580c" },

  // ═══════════════════════════════════════════════════════════════════════════
  // COMPOSITE REGIONS
  // ═══════════════════════════════════════════════════════════════════════════
  { id: "GLOBAL", name: "Global Markets", nameEs: "Mercados Globales", flag: "🌍", currency: "MULTI", timezone: "UTC", exchange: "All Exchanges", marketCap: "$110T+", category: "composite", color: "#8b5cf6" },
  { id: "EMERGING", name: "Emerging Markets", nameEs: "Mercados Emergentes", flag: "🌐", currency: "MULTI", timezone: "MULTI", exchange: "EM Index", marketCap: "$35T+", category: "composite", color: "#f59e0b" },
  { id: "DEVELOPED", name: "Developed Markets", nameEs: "Mercados Desarrollados", flag: "🏛️", currency: "MULTI", timezone: "MULTI", exchange: "DM Index", marketCap: "$75T+", category: "composite", color: "#10b981" },
  { id: "ASIAPAC", name: "Asia Pacific", nameEs: "Asia Pacífico", flag: "🌏", currency: "MULTI", timezone: "MULTI", exchange: "APAC Index", marketCap: "$25T+", category: "composite", color: "#ef4444" },
  { id: "EUROPE", name: "Europe", nameEs: "Europa", flag: "🇪🇺", currency: "EUR", timezone: "CET", exchange: "EU Index", marketCap: "$15T+", category: "composite", color: "#3b82f6" },
  { id: "AMERICAS", name: "Americas", nameEs: "Américas", flag: "🌎", currency: "MULTI", timezone: "MULTI", exchange: "Americas Index", marketCap: "$50T+", category: "composite", color: "#06b6d4" },
];

export const REGION_CATEGORIES = [
  { id: "composite", name: "Composite", nameEs: "Compuestos", icon: "🌐" },
  { id: "americas", name: "Americas", nameEs: "Américas", icon: "🌎" },
  { id: "europe", name: "Europe", nameEs: "Europa", icon: "🇪🇺" },
  { id: "asiapacific", name: "Asia Pacific", nameEs: "Asia Pacífico", icon: "🌏" },
  { id: "middleeast", name: "Middle East", nameEs: "Medio Oriente", icon: "🕌" },
  { id: "africa", name: "Africa", nameEs: "África", icon: "🌍" },
] as const;

export function getRegionsByCategory(category: string): RegionInfo[] {
  return REGIONS_DATA.filter(r => r.category === category);
}

export function getRegionById(id: MarketRegion): RegionInfo | undefined {
  return REGIONS_DATA.find(r => r.id === id);
}
