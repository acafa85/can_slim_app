import os
import httpx
from dotenv import load_dotenv

load_dotenv()

TIINGO_KEY = os.getenv("TIINGO_API", "")

def test_fx():
    if not TIINGO_KEY:
        print("TIINGO_API key not found")
        return
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Token {TIINGO_KEY}"
    }
    
    url = "https://api.tiingo.com/tiingo/fx/usdars/prices"
    print(f"Checking {url}...")
    try:
        r = httpx.get(url, headers=headers)
        print(f"Status: {r.status_code}")
        print(r.text)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_fx()
