#!/usr/bin/env python3
"""Test script for earnings calendar API."""

import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api/v1"

def test_earnings_calendar():
    """Test the earnings calendar endpoint."""
    print("Testing Earnings Calendar API...")
    
    # Calculate date range for next week
    today = datetime.now()
    start_date = today.strftime("%Y-%m-%d")
    end_date = (today + timedelta(days=7)).strftime("%Y-%m-%d")
    
    try:
        # Test basic earnings endpoint
        response = requests.get(
            f"{BASE_URL}/calendar/earnings",
            params={
                "start": start_date,
                "end": end_date,
                "filter": "popular",
                "sort": "marketCap"
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Success! Found {data.get('count', 0)} earnings events")
            
            # Display sample data
            if data.get('earnings'):
                print("\nSample earnings:")
                for earning in data['earnings'][:3]:
                    print(f"  - {earning['symbol']}: {earning['name']}")
                    print(f"    Date: {earning['date']} | Market Cap: ${earning['marketCap']/1e9:.1f}B")
                    print(f"    EPS Est: ${earning['eps_est']} | Revenue Est: ${earning['revenue_est']/1e9:.2f}B")
                    print()
        else:
            print(f"✗ Error: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to backend. Make sure the server is running on port 8000.")
        print("   Run: cd backend && python -m uvicorn main:app --reload")
    except Exception as e:
        print(f"✗ Error: {e}")

def test_earnings_stats():
    """Test the earnings stats endpoint."""
    print("\nTesting Earnings Stats API...")
    
    try:
        response = requests.get(f"{BASE_URL}/calendar/earnings/stats", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✓ Success! Earnings stats retrieved")
            print(f"  Total earnings this week: {data.get('total_earnings_this_week', 0)}")
            print(f"  Large cap earnings: {data.get('large_cap_earnings', 0)}")
            print(f"  Average surprise: {data.get('average_surprise_pct', 0)}%")
        else:
            print(f"✗ Error: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to backend.")
    except Exception as e:
        print(f"✗ Error: {e}")

def test_earnings_detail():
    """Test the earnings detail endpoint."""
    print("\nTesting Earnings Detail API...")
    
    try:
        response = requests.get(f"{BASE_URL}/calendar/earnings/NVDA", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✓ Success! Earnings detail retrieved for NVDA")
            print(f"  Company: {data.get('name', 'N/A')}")
            print(f"  Sector: {data.get('sector', 'N/A')}")
            print(f"  Market Cap: ${data.get('company_metrics', {}).get('market_cap', 0)/1e9:.1f}B")
        else:
            print(f"✗ Error: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to backend.")
    except Exception as e:
        print(f"✗ Error: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("Earnings Calendar API Test Suite")
    print("=" * 50)
    
    test_earnings_calendar()
    test_earnings_stats()
    test_earnings_detail()
    
    print("\n" + "=" * 50)
    print("Test completed!")
    print("=" * 50)
