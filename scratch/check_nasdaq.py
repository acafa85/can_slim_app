import httpx
import asyncio

async def main():
    url = "https://api.nasdaq.com/api/calendar/earnings"
    params = {"date": "2026-04-29"}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        rows = data.get("data", {}).get("rows", [])
        print(f"Total rows: {len(rows)}")
        for i, row in enumerate(rows[:10]):
            print(f"Row {i}: {row.get('symbol')} - Time: {row.get('time')}")

if __name__ == "__main__":
    asyncio.run(main())
