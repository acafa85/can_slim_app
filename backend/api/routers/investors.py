from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse
from fastapi.concurrency import run_in_threadpool
import os
import asyncio
import httpx
from typing import Dict, Any, List, Optional
from datetime import datetime
from functools import lru_cache
from src.api_clients.tiingo_client import TiingoClient

router = APIRouter()

TIINGO_KEY = os.getenv("TIINGO_API", "")
tiingo_client = TiingoClient(TIINGO_KEY) if TIINGO_KEY else None

# --- CACHÉ DE IMÁGENES (Simple dict para persistencia en sesión) ---
IMAGE_CACHE = {}

# Lista de Inversores Famosos (Real-time y Estilo Gainify)
FAMOUS_INVESTORS = [
    {
        "id": "buffett",
        "name": "Warren Buffett",
        "fund": "Berkshire Hathaway",
        "cik": "0001067983",
        "type": "Value Investor",
        "description": "Considerado uno de los inversores más exitosos del mundo, Buffett es el presidente y CEO de Berkshire Hathaway.",
        "rating": 1,
        "portfolioValue": 350000000000,
        "aum": "350B",
        "ytd": "12.5%",
        "return1y": 15.2,
        "return3y": 45.8,
        "return5y": 92.4,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 24,
        "numHoldings": 45,
        "topHoldings": [
            {"ticker": "AAPL", "name": "Apple Inc.", "weight": 42.5},
            {"ticker": "BAC", "name": "Bank of America Corp.", "weight": 10.8},
            {"ticker": "AXP", "name": "American Express Co.", "weight": 8.2}
        ]
    },
    {
        "id": "dalio",
        "name": "Ray Dalio",
        "fund": "Bridgewater Associates",
        "cik": "0001350694",
        "type": "Macro Investor",
        "description": "Fundador de Bridgewater Associates, la firma de fondos de cobertura más grande del mundo.",
        "rating": 2,
        "portfolioValue": 125000000000,
        "aum": "125B",
        "ytd": "5.2%",
        "return1y": 8.4,
        "return3y": 22.1,
        "return5y": 48.6,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 8,
        "numHoldings": 850,
        "topHoldings": [
            {"ticker": "IVV", "name": "iShares Core S&P 500 ETF", "weight": 5.4},
            {"ticker": "IEMG", "name": "iShares Core MSCI Emerging Markets ETF", "weight": 4.8},
            {"ticker": "PG", "name": "Procter & Gamble Co.", "weight": 3.9}
        ]
    },
    {
        "id": "ackman",
        "name": "Bill Ackman",
        "fund": "Pershing Square",
        "cik": "0001336528",
        "type": "Activist Investor",
        "description": "Inversor activista y fundador de Pershing Square Capital Management.",
        "rating": 3,
        "portfolioValue": 10500000000,
        "aum": "10.5B",
        "ytd": "18.4%",
        "return1y": 22.6,
        "return3y": 58.2,
        "return5y": 145.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 16,
        "numHoldings": 8,
        "topHoldings": [
            {"ticker": "CMG", "name": "Chipotle Mexican Grill", "weight": 18.2},
            {"ticker": "HLT", "name": "Hilton Worldwide Holdings", "weight": 16.5},
            {"ticker": "QSR", "name": "Restaurant Brands International", "weight": 14.8}
        ]
    },
    {
        "id": "cathie",
        "name": "Cathie Wood",
        "fund": "ARK Invest",
        "cik": "0001691193",
        "type": "Growth Investor",
        "description": "Fundadora y CEO de ARK Invest, enfocada en la innovación disruptiva.",
        "rating": 4,
        "portfolioValue": 15000000000,
        "aum": "15B",
        "ytd": "-8.4%",
        "return1y": 12.5,
        "return3y": -45.2,
        "return5y": 68.4,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 12,
        "numHoldings": 120,
        "topHoldings": [
            {"ticker": "TSLA", "name": "Tesla Inc.", "weight": 10.5},
            {"ticker": "COIN", "name": "Coinbase Global", "weight": 8.4},
            {"ticker": "ROKU", "name": "Roku Inc.", "weight": 7.2}
        ]
    },
    {
        "id": "burry",
        "name": "Michael Burry",
        "fund": "Scion Asset Management",
        "cik": "0001649339",
        "type": "Contrarian Investor",
        "description": "Famoso por predecir la crisis de las hipotecas subprime, como se ve en 'The Big Short'.",
        "rating": 5,
        "portfolioValue": 95000000,
        "aum": "95M",
        "ytd": "4.2%",
        "return1y": -12.4,
        "return3y": 15.6,
        "return5y": 32.8,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 2,
        "numHoldings": 12,
        "topHoldings": [
            {"ticker": "BABA", "name": "Alibaba Group Holding", "weight": 15.4},
            {"ticker": "JD", "name": "JD.com Inc.", "weight": 12.8},
            {"ticker": "GEO", "name": "The Geo Group", "weight": 10.2}
        ]
    },
    {
        "id": "simons",
        "name": "Jim Simons",
        "fund": "Renaissance Technologies",
        "cik": "0001037389",
        "type": "Quant/Math",
        "description": "El padre de la inversión cuantitativa. Su fondo Medallion es considerado el más exitoso de la historia.",
        "rating": 1,
        "portfolioValue": 65000000000,
        "aum": "65B",
        "ytd": "14.2%",
        "return1y": 18.5,
        "return3y": 52.4,
        "return5y": 110.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 3,
        "numHoldings": 3800,
        "topHoldings": [
            {"ticker": "META", "name": "Meta Platforms", "weight": 2.1},
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "weight": 1.9},
            {"ticker": "VRTX", "name": "Vertex Pharma", "weight": 1.5}
        ]
    },
    {
        "id": "druckenmiller",
        "name": "Stanley Druckenmiller",
        "fund": "Duquesne Family Office",
        "cik": "0001502422",
        "type": "Macro Legend",
        "description": "Ex-estratega de Soros. Nunca tuvo un año negativo en 30 años de gestión pública.",
        "rating": 1,
        "portfolioValue": 3500000000,
        "aum": "3.5B",
        "ytd": "22.1%",
        "return1y": 28.4,
        "return3y": 64.2,
        "return5y": 135.8,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 6,
        "numHoldings": 60,
        "topHoldings": [
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "weight": 14.2},
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 12.5},
            {"ticker": "LLY", "name": "Eli Lilly", "weight": 9.4}
        ]
    },
    {
        "id": "soros",
        "name": "George Soros",
        "fund": "Soros Fund Management",
        "cik": "0001029160",
        "type": "Macro Theory",
        "description": "Famoso por 'doblar el Banco de Inglaterra'. Maestro de la reflexividad en los mercados.",
        "rating": 2,
        "portfolioValue": 6500000000,
        "aum": "6.5B",
        "ytd": "6.8%",
        "return1y": 9.2,
        "return3y": 28.4,
        "return5y": 58.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 5,
        "numHoldings": 180,
        "topHoldings": [
            {"ticker": "GOOGL", "name": "Alphabet Inc.", "weight": 5.8},
            {"ticker": "AMZN", "name": "Amazon.com", "weight": 4.2},
            {"ticker": "AER", "name": "AerCap Holdings", "weight": 3.9}
        ]
    },
    {
        "id": "tepper",
        "name": "David Tepper",
        "fund": "Appaloosa Management",
        "cik": "0001006438",
        "type": "Event Driven",
        "description": "Especialista en distressed debt y situaciones especiales. Dueño de los Carolina Panthers.",
        "rating": 2,
        "portfolioValue": 5500000000,
        "aum": "5.5B",
        "ytd": "31.5%",
        "return1y": 42.1,
        "return3y": 88.4,
        "return5y": 165.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 4,
        "numHoldings": 40,
        "topHoldings": [
            {"ticker": "META", "name": "Meta Platforms", "weight": 12.4},
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 10.8},
            {"ticker": "AMZN", "name": "Amazon.com", "weight": 9.5}
        ]
    },
    {
        "id": "griffin",
        "name": "Ken Griffin",
        "fund": "Citadel Advisors",
        "cik": "0001423053",
        "type": "Multi-Strategy",
        "description": "Líder de Citadel, el hedge fund más rentable de 2022 y 2023. Pionero en market making.",
        "rating": 1,
        "portfolioValue": 95000000000,
        "aum": "95B",
        "ytd": "15.8%",
        "return1y": 20.4,
        "return3y": 55.2,
        "return5y": 125.8,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 2,
        "numHoldings": 5000,
        "topHoldings": [
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 2.2},
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "weight": 2.0},
            {"ticker": "AMZN", "name": "Amazon.com", "weight": 1.8}
        ]
    },
    {
        "id": "vanguard_500",
        "name": "Vanguard Group",
        "fund": "Vanguard S&P 500 (VOO)",
        "cik": "0000102905",
        "type": "Institutional Giant",
        "description": "El inversor indexado más grande del mundo. Fundado por Jack Bogle.",
        "rating": 1,
        "portfolioValue": 8500000000000,
        "aum": "8.5T",
        "ytd": "10.2%",
        "return1y": 18.5,
        "return3y": 32.4,
        "return5y": 88.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 120,
        "numHoldings": 500,
        "topHoldings": [
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 7.1},
            {"ticker": "AAPL", "name": "Apple Inc.", "weight": 6.2},
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "weight": 4.5}
        ]
    },
    {
        "id": "blackrock",
        "name": "Larry Fink",
        "fund": "BlackRock Inc.",
        "cik": "0001086364",
        "type": "Global Manager",
        "description": "La gestora de activos más grande del planeta. Administra el sistema Aladdin.",
        "rating": 1,
        "portfolioValue": 10000000000000,
        "aum": "10T",
        "ytd": "10.1%",
        "return1y": 18.4,
        "return3y": 31.8,
        "return5y": 86.5,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 100,
        "numHoldings": 6000,
        "topHoldings": [
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 6.8},
            {"ticker": "AAPL", "name": "Apple Inc.", "weight": 5.9},
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "weight": 4.2}
        ]
    },
    {
        "id": "loeb",
        "name": "Daniel Loeb",
        "fund": "Third Point LLC",
        "cik": "0001040275",
        "type": "Event Driven",
        "description": "Famoso por sus cartas activistas agresivas. Enfocado en cambios corporativos.",
        "rating": 3,
        "portfolioValue": 8500000000,
        "aum": "8.5B",
        "ytd": "11.2%",
        "return1y": 14.5,
        "return3y": 38.2,
        "return5y": 92.4,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 18,
        "numHoldings": 50,
        "topHoldings": [
            {"ticker": "PGRE", "name": "Pacific Gas & Electric", "weight": 11.2},
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 9.8},
            {"ticker": "AMZN", "name": "Amazon.com", "weight": 8.5}
        ]
    },
    {
        "id": "pabrai",
        "name": "Mohnish Pabrai",
        "fund": "Pabrai Investment Funds",
        "cik": "0001549991",
        "type": "Value Concentrated",
        "description": "Discípulo de Buffett y Munger. Famoso por su enfoque de 'pocas apuestas pero grandes'.",
        "rating": 3,
        "portfolioValue": 250000000,
        "aum": "250M",
        "ytd": "45.2%",
        "return1y": 62.4,
        "return3y": 115.8,
        "return5y": 210.4,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 36,
        "numHoldings": 5,
        "topHoldings": [
            {"ticker": "AMR", "name": "Alpha Metallurgical", "weight": 48.2},
            {"ticker": "CEIX", "name": "Consol Energy", "weight": 22.5},
            {"ticker": "HFC", "name": "HollyFrontier", "weight": 15.8}
        ]
    },
    {
        "id": "coleman",
        "name": "Chase Coleman",
        "fund": "Tiger Global Management",
        "cik": "0001167483",
        "type": "Tech/Growth",
        "description": "El 'Tiger Cub' más exitoso. Enfocado en tecnología, software y mercados emergentes.",
        "rating": 2,
        "portfolioValue": 12000000000,
        "aum": "12B",
        "ytd": "25.4%",
        "return1y": 32.1,
        "return3y": -15.4,
        "return5y": 140.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 10,
        "numHoldings": 45,
        "topHoldings": [
            {"ticker": "META", "name": "Meta Platforms", "weight": 18.5},
            {"ticker": "MSFT", "name": "Microsoft Corp.", "weight": 14.2},
            {"ticker": "AMZN", "name": "Amazon.com", "weight": 10.8}
        ]
    },
    {
        "id": "cohen",
        "name": "Steve Cohen",
        "fund": "Point72 Asset Mgmt",
        "cik": "0001603466",
        "type": "Multi-Strategy",
        "description": "Dueño de los NY Mets y leyenda de SAC Capital. Maestro del trading institucional.",
        "rating": 1,
        "portfolioValue": 32000000000,
        "aum": "32B",
        "ytd": "12.2%",
        "return1y": 15.4,
        "return3y": 42.1,
        "return5y": 95.8,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 2,
        "numHoldings": 1500,
        "topHoldings": [
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "weight": 3.2},
            {"ticker": "AMZN", "name": "Amazon.com", "weight": 2.8},
            {"ticker": "META", "name": "Meta Platforms", "weight": 2.5}
        ]
    },
    {
        "id": "peltz",
        "name": "Nelson Peltz",
        "fund": "Trian Partners",
        "cik": "0001345471",
        "type": "Activist",
        "description": "Especialista en consumo masivo. Famoso por sus batallas en Disney y P&G.",
        "rating": 3,
        "portfolioValue": 6500000000,
        "aum": "6.5B",
        "ytd": "8.5%",
        "return1y": 12.1,
        "return3y": 28.4,
        "return5y": 62.1,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 20,
        "numHoldings": 10,
        "topHoldings": [
            {"ticker": "DIS", "name": "Walt Disney Co.", "weight": 35.2},
            {"ticker": "INVH", "name": "Invitation Homes", "weight": 15.4},
            {"ticker": "SYY", "name": "Sysco Corp.", "weight": 12.8}
        ]
    },
    {
        "id": "chamath",
        "name": "Chamath Palihapitiya",
        "fund": "Social Capital",
        "cik": "0001818874",
        "type": "VC/Tech",
        "description": "Ex-Facebook, pionero de los SPACs y host del podcast All-In.",
        "rating": 4,
        "portfolioValue": 1200000000,
        "aum": "1.2B",
        "ytd": "-5.2%",
        "return1y": 4.1,
        "return3y": -42.8,
        "return5y": 110.4,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 14,
        "numHoldings": 15,
        "topHoldings": [
            {"ticker": "OPEN", "name": "Opendoor Tech", "weight": 25.4},
            {"ticker": "CLOV", "name": "Clover Health", "weight": 18.2},
            {"ticker": "SOFI", "name": "SoFi Technologies", "weight": 15.1}
        ]
    },
    {
        "id": "lilu",
        "name": "Li Lu",
        "fund": "Himalaya Capital",
        "cik": "0001423401",
        "type": "Value Legend",
        "description": "El único gestor externo en el que Charlie Munger confió su dinero personal.",
        "rating": 1,
        "portfolioValue": 2200000000,
        "aum": "2.2B",
        "ytd": "18.2%",
        "return1y": 24.5,
        "return3y": 58.4,
        "return5y": 125.2,
        "filingDate": "2024-02-14",
        "quarter": "Q4 2023",
        "avgHoldingPeriod": 48,
        "numHoldings": 6,
        "topHoldings": [
            {"ticker": "GOOGL", "name": "Alphabet Inc.", "weight": 32.4},
            {"ticker": "BAC", "name": "Bank of America", "weight": 25.1},
            {"ticker": "AAPL", "name": "Apple Inc.", "weight": 15.8}
        ]
    }
]

@router.get("/image/{name}")
@lru_cache(maxsize=128)
async def get_investor_image(name: str):
    """
    Proxy de imagen para inversores.
    Busca en Wikipedia REST API y devuelve el thumbnail o un avatar por defecto.
    """
    if name in IMAGE_CACHE:
        return RedirectResponse(url=IMAGE_CACHE[name])

    formatted_name = name.replace(" ", "_")
    wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{formatted_name}"
    fallback_url = f"https://ui-avatars.com/api/?name={name}&background=random&color=fff&size=128"

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(wiki_url, timeout=3.0)
            if resp.status_code == 200:
                data = resp.json()
                thumbnail = data.get("thumbnail", {}).get("source")
                if thumbnail:
                    IMAGE_CACHE[name] = thumbnail
                    return RedirectResponse(url=thumbnail)
    except Exception:
        pass

    return RedirectResponse(url=fallback_url)

@router.get("/types")
async def get_investor_types():
    """Retorna los tipos de inversores disponibles."""
    types = sorted(list(set(inv["type"] for inv in FAMOUS_INVESTORS)))
    return {"status": "success", "data": types}

@router.get("/top")
async def get_top_investors():
    """Retorna la lista de inversores con sus metadatos y endpoint de imagen."""
    results = []
    for inv in FAMOUS_INVESTORS:
        results.append({
            **inv,
            "image": f"/api/v1/investors/image/{inv['name']}"
        })
    return {"status": "success", "data": results}

@router.get("/search")
async def search_funds(q: str = Query(..., min_length=2)):
    """Busca fondos/ETFs y les asigna logos de AllInvestView."""
    if not tiingo_client:
        return {"status": "error", "message": "Tiingo no configurado"}
        
    try:
        raw_results = await run_in_threadpool(tiingo_client.search_tickers, q, 10)
        
        async def _enrich(res):
            ticker = res.get("ticker", "")
            logo = await run_in_threadpool(tiingo_client.get_logo_url, ticker)
            return {
                "id": ticker,
                "name": res.get("name"),
                "ticker": ticker,
                "type": res.get("assetType", "ETF"),
                "image": logo
            }
        
        enriched = await asyncio.gather(*[_enrich(r) for r in raw_results])
        return {"status": "success", "data": enriched}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.get("/{ticker}/full-portfolio")
async def get_institution_portfolio(ticker: str):
    """Obtiene el portafolio real enriqueciendo los holdings con logos."""
    ticker = ticker.upper()
    if not tiingo_client:
        raise HTTPException(status_code=503, detail="Tiingo no configurado")

    try:
        # Check if it's one of our famous investors
        investor = next((i for i in FAMOUS_INVESTORS if i["id"].lower() == ticker.lower()), None)
        
        holdings = await run_in_threadpool(tiingo_client.get_fund_holdings, ticker)
        meta = await run_in_threadpool(tiingo_client.get_metadata, ticker)
        
        if not holdings and investor:
            # Fallback to hardcoded top holdings if Tiingo fails for famous IDs
            holdings = [{"ticker": h["ticker"], "name": h["name"], "weight": h["weight"]} for h in investor["topHoldings"]]
            meta = {"name": investor["name"]}

        if not holdings:
            return {
                "status": "partial",
                "name": meta.get("name", ticker),
                "message": f"No se encontraron holdings detallados para {ticker}.",
                "holdings": []
            }

        async def _enrich_holding(h):
            t = h["ticker"]
            logo = await run_in_threadpool(tiingo_client.get_logo_url, t)
            return {**h, "logo": logo}
        
        enriched_holdings = await asyncio.gather(*[_enrich_holding(h) for h in holdings[:40]])
        
        return {
            "status": "success",
            "name": meta.get("name", ticker),
            "ticker": ticker,
            "holdings": enriched_holdings,
            "total_assets": len(holdings)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
