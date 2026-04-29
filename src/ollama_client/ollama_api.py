"""
Cliente para Ollama API local (http://localhost:11434).
"""

import httpx
from config import OLLAMA_BASE_URL


class OllamaClient:
    """Wrapper sobre la API REST de Ollama."""

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = "deepseek-r1:7b"):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = httpx.Client(base_url=self.base_url, timeout=120.0)

    # ── Health ─────────────────────────────────────────────────

    def is_alive(self) -> bool:
        """Comprueba si Ollama está respondiendo."""
        try:
            r = self._client.get("/api/tags")
            return r.status_code == 200
        except httpx.ConnectError:
            return False

    def list_models(self) -> list[str]:
        """Lista los modelos disponibles en Ollama."""
        r = self._client.get("/api/tags")
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]

    def has_model(self, model_name: str) -> bool:
        """Verifica si un modelo específico está disponible."""
        models = self.list_models()
        return any(model_name in m for m in models)

    # ── Generation ─────────────────────────────────────────────

    def generate(self, prompt: str, system: str = "", temperature: float = 0.3) -> str:
        """Genera texto con el modelo configurado (non-streaming)."""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system

        r = self._client.post("/api/generate", json=payload)
        r.raise_for_status()
        return r.json().get("response", "")

    def chat(self, messages: list[dict], temperature: float = 0.3) -> str:
        """Chat completion con el modelo configurado."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        r = self._client.post("/api/chat", json=payload)
        r.raise_for_status()
        return r.json().get("message", {}).get("content", "")

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
