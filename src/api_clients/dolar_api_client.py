import httpx
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class DolarApiClient:
    """Cliente para DolarAPI.com — Fuente de tipos de cambio de Argentina."""

    BASE_URL = "https://dolarapi.com/v1"

    def __init__(self):
        self._client = httpx.Client(base_url=self.BASE_URL, timeout=10.0)

    def get_all_rates(self) -> List[Dict[str, Any]]:
        """Obtiene todas las cotizaciones de dólares."""
        try:
            r = self._client.get("/dolares")
            r.raise_for_status()
            return r.json()
        except Exception as e:
            logger.error(f"Error fetching from DolarAPI: {e}")
            return []

    def get_mapped_rates(self) -> Dict[str, float]:
        """Obtiene tasas mapeadas para el frontend (mep, ccl, blue)."""
        raw = self.get_all_rates()
        mapping = {
            "bolsa": "mep",
            "contadoconliqui": "ccl",
            "blue": "blue",
            "oficial": "oficial",
            "cripto": "cripto"
        }
        
        results = {}
        for item in raw:
            casa = item.get("casa")
            if casa in mapping:
                results[mapping[casa]] = float(item.get("venta") or 0)
        
        return results

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
