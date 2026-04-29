import os
import logging
import threading
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Lock global para proteger memoria. Permite I/O paralelo masivo (Yahoo, SEC, etc), 
# pero inferencia atómica uno por uno, salvando la PC de Out-Of-Memory.
_OLLAMA_LOCK = threading.Lock()

class LocalOllamaClient:
    def __init__(self, model_name=None):
        import ollama as _ollama
        self.model_name = model_name or os.getenv("OLLAMA_MODEL", "gemma4")
        self.model_id = self.model_name
        logger.debug("LocalOllamaClient initialized with model: '%s'", self.model_name)
        self.host = os.getenv("OLLAMA_HOST") or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self._ollama = _ollama.Client(host=self.host)

    def generate(self, prompt, system=""):
        try:
            msgs = []
            spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL. Todos los análisis, explicaciones y textos deben estar en español."
            if system:
                msgs.append({"role": "system", "content": system + spanish_instruction})
            else:
                msgs.append({"role": "system", "content": spanish_instruction})
            msgs.append({"role": "user", "content": prompt})
            with _OLLAMA_LOCK:
                resp = self._ollama.chat(
                    model=self.model_name,
                    messages=msgs,
                    options={"num_ctx": 8192},
                )
                return resp["message"]["content"]
        except Exception as e:
            return (
                f"❌ Error de Conexión con Ollama ({self.host}): {e}\n\n"
                "PASO DE REPARACIÓN: Ollama en Windows bloquea conexiones externas por defecto.\n"
                "Para arreglarlo: \n"
                "1. Cerrá Ollama en la bandeja de sistema.\n"
                "2. Abrí PowerShell y ejecutá: $env:OLLAMA_HOST='0.0.0.0'; ollama serve\n"
                "3. Dejá esa ventana abierta e intentá de nuevo."
            )

    async def generate_stream(self, prompt, system=""):
        """Streaming real para Ollama local."""
        msgs = []
        spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
        if system:
            msgs.append({"role": "system", "content": system + spanish_instruction})
        else:
            msgs.append({"role": "system", "content": spanish_instruction})
        msgs.append({"role": "user", "content": prompt})

        try:
            stream = self._ollama.chat(
                model=self.model_name,
                messages=msgs,
                options={"num_ctx": 8192},
                stream=True,
            )
            for chunk in stream:
                if "message" in chunk and "content" in chunk["message"]:
                    yield chunk["message"]["content"]
        except Exception as e:
            error_msg = str(e)
            if "not found" in error_msg.lower() or "404" in error_msg:
                try:
                    # Diagnóstico: Listar modelos disponibles en el host
                    tags_resp = self._ollama.list()
                    available = [m['name'] for m in tags_resp.get('models', [])]
                    available_str = ", ".join(available) if available else "Ninguno"
                    yield f"❌ El modelo '{self.model_name}' no existe en el Ollama de tu host.\n\n"
                    yield f"📊 **Modelos detectados en el host:** {available_str}\n\n"
                    yield f"💡 **Sugerencia:** Si el modelo que querés no aparece, ejecutá `ollama pull {self.model_name}` en tu Windows (no dentro de Docker)."
                except:
                    yield f"❌ Error: El modelo '{self.model_name}' no fue encontrado y no se pudo listar el catálogo. Verificá que Ollama en Windows tenga el acceso permitido (OLLAMA_HOST=0.0.0.0)."
            else:
                yield f"❌ Error de Streaming con Ollama: {e}"

class GoogleGeminiClient:
    def __init__(self, model_name=None):
        from google import genai
        from google.genai import types
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.model_id = model_name or os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        if "gemini" not in self.model_id:
            self.model_id = "gemini-2.0-flash"
        self._types = types

    def generate(self, prompt, system=""):
        try:
            spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
            final_system = (system + spanish_instruction) if system else spanish_instruction
            resp = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=self._types.GenerateContentConfig(
                    system_instruction=final_system,
                    temperature=0.2,
                    max_output_tokens=2048,
                ),
            )
            return resp.text
        except Exception as e:
            return f"❌ Error Gemini: {e}"

    async def generate_stream(self, prompt, system=""):
        spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
        final_system = (system + spanish_instruction) if system else spanish_instruction
        try:
            stream = self.client.models.generate_content_stream(
                model=self.model_id,
                contents=prompt,
                config=self._types.GenerateContentConfig(
                    system_instruction=final_system,
                    temperature=0.2,
                    max_output_tokens=2048,
                ),
            )
            for chunk in stream:
                yield chunk.text
        except Exception as e:
            yield f"❌ Error Streaming Gemini: {e}"

class OpenAIClient:
    def __init__(self, model_name=None):
        from openai import OpenAI
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = model_name or os.getenv("OPENAI_MODEL", "gpt-4o")

    def generate(self, prompt, system=""):
        try:
            msgs = []
            spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
            if system:
                msgs.append({"role": "system", "content": system + spanish_instruction})
            msgs.append({"role": "user", "content": prompt})
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=msgs,
                temperature=0.2,
                max_tokens=2048
            )
            return resp.choices[0].message.content
        except Exception as e:
            return f"❌ Error OpenAI: {e}"

    async def generate_stream(self, prompt, system=""):
        msgs = []
        spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
        if system:
            msgs.append({"role": "system", "content": system + spanish_instruction})
        msgs.append({"role": "user", "content": prompt})
        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=msgs,
                temperature=0.2,
                max_tokens=2048,
                stream=True
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"❌ Error Streaming OpenAI: {e}"

_REAL_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36"
)

class OpenCodeClient:
    def __init__(self, model_name=None):
        from openai import AsyncOpenAI
        import httpx
        self.client = AsyncOpenAI(
            api_key=os.getenv("API_OPENCODE"),
            base_url="https://opencode.ai/zen/go/v1",
            timeout=httpx.Timeout(60.0, connect=10.0),
            max_retries=1,
            default_headers={"User-Agent": _REAL_USER_AGENT}
        )
        self.model = model_name or os.getenv("OPENCODE_MODEL", "qwen-plus")

    async def generate_stream(self, prompt, system=""):
        msgs = []
        spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
        if system:
            msgs.append({"role": "system", "content": system + spanish_instruction})
        msgs.append({"role": "user", "content": prompt})
        
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=msgs,
                temperature=0.3,
                stream=True
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"\n❌ Error OpenCode Streaming (Qwen): {e}"

    def generate(self, prompt, system=""):
        """
        Método síncrono que usa un cliente OpenAI SÍNCRONO interno.
        Esto evita por completo el problema de 'Event loop is closed' que ocurre
        al usar asyncio.run() + AsyncOpenAI desde threads (run_in_threadpool).
        """
        import httpx
        from openai import OpenAI

        sync_client = OpenAI(
            api_key=os.getenv("API_OPENCODE"),
            base_url="https://opencode.ai/zen/go/v1",
            timeout=httpx.Timeout(120.0, connect=10.0),
            max_retries=1,
            default_headers={"User-Agent": _REAL_USER_AGENT}
        )

        msgs = []
        spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
        if system:
            msgs.append({"role": "system", "content": system + spanish_instruction})
        msgs.append({"role": "user", "content": prompt})

        try:
            logger.info("[OpenCodeClient] Calling generate() model=%s prompt_len=%d", self.model, len(prompt))
            resp = sync_client.chat.completions.create(
                model=self.model,
                messages=msgs,
                temperature=0.3,
                stream=False
            )
            content = resp.choices[0].message.content
            logger.info("[OpenCodeClient] Response received, len=%d", len(content))
            return content
        except Exception as e:
            logger.error("[OpenCodeClient] ERROR: %s", e)
            return f"❌ Error OpenCode (Qwen): {e}"

class AnthropicClient:
    def __init__(self, model_name=None):
        from anthropic import Anthropic
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model = model_name or os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20240620")

    def generate(self, prompt, system=""):
        try:
            spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
            final_system = (system + spanish_instruction) if system else spanish_instruction
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=final_system,
                messages=[{"role": "user", "content": prompt}]
            )
            return resp.content[0].text
        except Exception as e:
            return f"❌ Error Anthropic: {e}"

    async def generate_stream(self, prompt, system=""):
        spanish_instruction = "\n\nIMPORTANTE: Responde EXCLUSIVAMENTE en ESPAÑOL."
        final_system = (system + spanish_instruction) if system else spanish_instruction
        try:
            # Anthropic async stream requires AsyncAnthropic
            from anthropic import AsyncAnthropic
            async_client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            async with async_client.messages.stream(
                model=self.model,
                max_tokens=2048,
                system=final_system,
                messages=[{"role": "user", "content": prompt}]
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except Exception as e:
            # Fallback to sync generate if async fails or not configured
            yield self.generate(prompt, system)

def get_best_available_client():
    """Detecta y devuelve el mejor cliente disponible basado en .env.
    Si el proveedor explícito falla, hace fallback automático a los demás."""
    provider = os.getenv("AI_PROVIDER", "").lower()

    # 1. Prioridad explícita vía AI_PROVIDER
    if provider == "ollama":
        try:
            client = LocalOllamaClient()
            logger.info("AI Client: Ollama")
            return client
        except Exception as e:
            logger.warning("Ollama no disponible (%s), buscando fallback...", e)

    if provider in ("google", "gemini"):
        if os.getenv("GEMINI_API_KEY"):
            logger.info("AI Client: Google Gemini")
            return GoogleGeminiClient()

    if provider == "openai":
        if os.getenv("OPENAI_API_KEY"):
            logger.info("AI Client: OpenAI")
            return OpenAIClient()

    if provider == "anthropic":
        if os.getenv("ANTHROPIC_API_KEY"):
            logger.info("AI Client: Anthropic")
            return AnthropicClient()

    if provider == "opencode":
        if os.getenv("API_OPENCODE"):
            logger.info("AI Client: Open Code Go (Qwen 3.6 Plus)")
            return OpenCodeClient()

    # 2. Fallback automático (orden: Gemini → Anthropic → OpenAI → Ollama local)
    if os.getenv("GEMINI_API_KEY"):
        logger.info("AI Client (fallback): Google Gemini")
        return GoogleGeminiClient()

    if os.getenv("ANTHROPIC_API_KEY"):
        logger.info("AI Client (fallback): Anthropic")
        return AnthropicClient()

    if os.getenv("OPENAI_API_KEY"):
        logger.info("AI Client (fallback): OpenAI")
        return OpenAIClient()

    try:
        import ollama  # noqa: F401
        logger.info("AI Client (fallback): Ollama local")
        return LocalOllamaClient()
    except Exception:
        pass

    logger.error("No se encontró ningún cliente IA configurado.")
    return None
