import os
from src.api_clients.tiingo_client import TiingoClient
from dotenv import load_dotenv

load_dotenv()

TIINGO_KEY = os.getenv("TIINGO_API", "")

def test_search():
    if not TIINGO_KEY:
        print("TIINGO_API key not found")
        return
    
    client = TiingoClient(TIINGO_KEY)
    print("Searching for ARS...")
    results = client.search_tickers("ARS")
    for r in results:
        print(r)
    
    print("\nSearching for USDARS...")
    results = client.search_tickers("USDARS")
    for r in results:
        print(r)

    print("\nSearching for USDTARS...")
    results = client.search_tickers("USDTARS")
    for r in results:
        print(r)

    client.close()

if __name__ == "__main__":
    test_search()
