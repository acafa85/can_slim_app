import asyncio
import yfinance as yf
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)

async def test_yfinance_dividends():
    tickers = ["AAPL", "JNJ", "MSFT"]
    
    def fetch(t):
        ticker = yf.Ticker(t)
        info = ticker.info
        hist_divs = ticker.dividends
        return t, info, hist_divs
        
    results = await asyncio.gather(*[asyncio.to_thread(fetch, t) for t in tickers])
    
    for t, info, hist in results:
        ex_timestamp = info.get("exDividendDate")
        ex_date = datetime.fromtimestamp(ex_timestamp).strftime('%Y-%m-%d') if ex_timestamp else None
        print(f"[{t}] ExDate: {ex_date}, Rate: {info.get('dividendRate')}, Yield: {info.get('dividendYield')}")

if __name__ == "__main__":
    asyncio.run(test_yfinance_dividends())
