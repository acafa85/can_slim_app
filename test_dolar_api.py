from src.api_clients.dolar_api_client import DolarApiClient

def test_dolar_api():
    client = DolarApiClient()
    print("Fetching mapped rates...")
    rates = client.get_mapped_rates()
    print(f"Mapped Rates: {rates}")
    
    print("\nFetching all rates...")
    all_rates = client.get_all_rates()
    for rate in all_rates:
        print(f"{rate.get('nombre')}: Compra {rate.get('compra')}, Venta {rate.get('venta')}")
    
    client.close()

if __name__ == "__main__":
    test_dolar_api()
