import os
import requests
import concurrent.futures
from dotenv import load_dotenv
import time

# Cargar variables de entorno
load_dotenv()

FMP_API_KEY = os.getenv("FMP_API_KEY")
TIINGO_API_KEY = os.getenv("TIINGO_API") # Usaremos Tiingo para obtener la lista COMPLETA

# Directorio destino en el frontend
DEST_DIR = os.path.join(os.getcwd(), "frontend", "public", "logos")

if not os.path.exists(DEST_DIR):
    os.makedirs(DEST_DIR)

def download_logo(symbol):
    symbol = symbol.strip().upper()
    file_path = os.path.join(DEST_DIR, f"{symbol}.png")
    
    # Si ya existe, saltar
    if os.path.exists(file_path):
        return False, symbol

    # Usamos la URL de imagen de FMP (que suele ser abierta para el recurso de imagen)
    url = f"https://financialmodelingprep.com/image-stock/{symbol}.png"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            # Verificar que no sea un HTML de error (a veces devuelven 200 con HTML)
            if b"<html>" not in response.content[:100].lower():
                with open(file_path, "wb") as f:
                    f.write(response.content)
                return True, symbol
        return False, symbol
    except Exception:
        return False, symbol

def main():
    if not TIINGO_API_KEY:
        print("❌ ERROR: Debes configurar TIINGO_API en tu archivo .env")
        return

    print("🔍 Obteniendo lista COMPLETA de tickers desde Tiingo (esto puede tardar un poco)...")
    try:
        # El endpoint de Tiingo Fundamentals Meta devuelve TODOS los tickers soportados
        # Es mucho más completo que el stock-list gratuito de FMP
        list_url = f"https://api.tiingo.com/tiingo/fundamentals/meta?token={TIINGO_API_KEY}"
        response = requests.get(list_url)
        
        if response.status_code != 200:
            print(f"❌ Error de Tiingo ({response.status_code}): {response.text}")
            return

        stocks = response.json()
        
        if not isinstance(stocks, list):
            print(f"❌ Respuesta inesperada de Tiingo: {stocks}")
            return
            
        # Obtenemos todos los símbolos
        tickers = [s["ticker"] for s in stocks if isinstance(s, dict) and s.get("ticker")]
        print(f"✅ Encontrados {len(tickers)} tickers en Tiingo.")
    except Exception as e:
        print(f"❌ Error al obtener la lista de Tiingo: {e}")
        return

    # Usar ThreadPoolExecutor para descargas paralelas
    print(f"🚀 Iniciando descarga masiva en {DEST_DIR}...")
    print("⏳ Esto procesará miles de archivos. Puedes detenerlo con Ctrl+C en cualquier momento.")
    
    start_time = time.time()
    downloaded = 0
    skipped = 0

    # Aumentamos los hilos a 40 para acelerar la descarga masiva
    with concurrent.futures.ThreadPoolExecutor(max_workers=40) as executor:
        future_to_ticker = {executor.submit(download_logo, t): t for t in tickers}
        try:
            for future in concurrent.futures.as_completed(future_to_ticker):
                success, symbol = future.result()
                if success:
                    downloaded += 1
                    if downloaded % 100 == 0:
                        print(f"📦 Descargados: {downloaded}...")
                else:
                    skipped += 1
        except KeyboardInterrupt:
            print("\n🛑 Proceso detenido por el usuario.")

    end_time = time.time()
    print("\n" + "="*40)
    print(f"✅ RESUMEN")
    print(f"⏱️ Tiempo total: {int(end_time - start_time)} segundos")
    print(f"📥 Logos nuevos descargados: {downloaded}")
    print(f"⏩ Tickers analizados: {downloaded + skipped}")
    print("="*40)

if __name__ == "__main__":
    main()
