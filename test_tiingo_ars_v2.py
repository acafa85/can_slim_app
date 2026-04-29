import os
import httpx
from dotenv import load_dotenv

load_dotenv()

TIINGO_KEY = os.getenv("TIINGO_API", "")

def test_fx_proper():
    if not TIINGO_KEY:
        print("TIINGO_API key not found")
        return
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Token {TIINGO_KEY}"
    }
    
    # Try different formats for ARS in FX
    pairs = ["usdars", "usdtars"]
    
    for pair in pairs:
        url = f"https://api.tiingo.com/tiingo/fx/{pair}/top"
        print(f"Checking Top price for {pair}: {url}...")
        try:
            r = httpx.get(url, headers=headers)
            print(f"Status: {r.status_code}")
            print(r.text)
        except Exception as e:
            print(f"Error: {e}")

    # Try Crypto ARS
    url = "https://api.tiingo.com/tiingo/crypto/prices?tickers=usdtars"
    print(f"\nChecking Crypto price for usdtars: {url}...")
    try:
        r = httpx.get(url, headers=headers)
        print(f"Status: {r.status_code}")
        print(r.text)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_fx_proper()
