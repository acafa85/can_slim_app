import asyncio
from backend.api.services.dividend_analyzer import DividendAnalyzer

async def main():
    da = DividendAnalyzer(None)
    res = await da.get_enhanced_calendar(['AAPL', 'JNJ'], '2024-01-01')
    import pprint
    pprint.pprint(res)

if __name__ == "__main__":
    asyncio.run(main())
