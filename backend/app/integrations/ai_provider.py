"""
AI Provider — configurable interface for cloud VLM/LLM fallback (Phase 7).
Supports:
  - 'offline' (default — zero external network calls, evidence-assembled response)
  - 'gemini'  (Google Gemini API via httpx)
  - 'openai'  (OpenAI / OpenAI-compatible Chat Completions API via httpx)

Privacy & Cost Notice:
  - In 'offline' mode, ZERO user data or evidence leaves the backend.
  - When 'gemini' or 'openai' is enabled via environment variables, ONLY the grounded
    evidence summary text and user question are transmitted (NEVER user_id or raw images).
  - External provider usage incurs API token charges and external network latency.
"""
from __future__ import annotations

from typing import Protocol

from app.config import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AIProviderError(RuntimeError):
    """Raised when an external AI provider fails (network, auth, timeout, rate limit)."""


class IAIProvider(Protocol):
    """Interface that every AI provider must satisfy."""

    async def generate(self, prompt: str, context: str) -> str:
        """Generate a text response from the given prompt and evidence context."""
        ...


class OfflineStructuredProvider:
    """
    Offline evidence-assembly provider.
    Generates responses purely from structured evidence — no cloud calls, no hallucinations.
    Default provider when no cloud API key is configured.
    """

    async def generate(self, prompt: str, context: str) -> str:
        logger.debug("OfflineStructuredProvider.generate called.")
        return context


class GeminiProvider:
    """
    Cloud reasoning provider using Google Gemini REST API.
    Only activated when AI_PROVIDER_TYPE=gemini and AI_PROVIDER_API_KEY is set.
    """

    def __init__(self, api_key: str, model: str, base_url: str = "") -> None:
        self._api_key = api_key
        self._model = model or "gemini-1.5-flash"
        self._base_url = base_url or "https://generativelanguage.googleapis.com"

    async def generate(self, prompt: str, context: str) -> str:
        if not self._api_key:
            raise AIProviderError("AI_PROVIDER_API_KEY is required for Gemini provider.")
        try:
            import httpx
            full_prompt = f"{prompt}\n\nVerified Evidence Context:\n{context}"
            payload = {"contents": [{"parts": [{"text": full_prompt}]}]}
            url = (
                f"{self._base_url}/v1beta/models/{self._model}:generateContent"
                f"?key={self._api_key}"
            )
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 429:
                    raise AIProviderError("Gemini API rate limit exceeded (HTTP 429).")
                resp.raise_for_status()
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except AIProviderError:
            raise
        except Exception as exc:
            logger.error("Gemini API call failed: %s", type(exc).__name__)
            raise AIProviderError(f"Gemini provider failed: {type(exc).__name__}") from exc


class OpenAIProvider:
    """
    Cloud reasoning provider using OpenAI-compatible Chat Completions API.
    Only activated when AI_PROVIDER_TYPE=openai and AI_PROVIDER_API_KEY is set.
    """

    def __init__(self, api_key: str, model: str, base_url: str = "") -> None:
        self._api_key = api_key
        self._model = model or "gpt-4o-mini"
        self._base_url = (base_url or "https://api.openai.com/v1").rstrip("/")

    async def generate(self, prompt: str, context: str) -> str:
        if not self._api_key:
            raise AIProviderError("AI_PROVIDER_API_KEY is required for OpenAI provider.")
        try:
            import httpx
            url = f"{self._base_url}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self._model,
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": f"Verified Evidence Context:\n{context}"},
                ],
            }
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
                if resp.status_code == 429:
                    raise AIProviderError("OpenAI API rate limit exceeded (HTTP 429).")
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except AIProviderError:
            raise
        except Exception as exc:
            logger.error("OpenAI API call failed: %s", type(exc).__name__)
            raise AIProviderError(f"OpenAI provider failed: {type(exc).__name__}") from exc


def get_ai_provider() -> IAIProvider:
    """
    Return the configured AI provider.
    Defaults to OfflineStructuredProvider when offline or API key is not configured.
    Never pretends a cloud service is active when credentials are missing.
    """
    ptype = settings.AI_PROVIDER_TYPE.strip().lower()

    if ptype == "gemini":
        if not settings.AI_PROVIDER_API_KEY:
            logger.warning(
                "AI_PROVIDER_TYPE=gemini but AI_PROVIDER_API_KEY is empty. "
                "Using OfflineStructuredProvider instead."
            )
            return OfflineStructuredProvider()
        return GeminiProvider(
            api_key=settings.AI_PROVIDER_API_KEY,
            model=settings.AI_MODEL_NAME,
            base_url=settings.AI_PROVIDER_BASE_URL,
        )

    if ptype == "openai":
        if not settings.AI_PROVIDER_API_KEY:
            logger.warning(
                "AI_PROVIDER_TYPE=openai but AI_PROVIDER_API_KEY is empty. "
                "Using OfflineStructuredProvider instead."
            )
            return OfflineStructuredProvider()
        return OpenAIProvider(
            api_key=settings.AI_PROVIDER_API_KEY,
            model=settings.AI_MODEL_NAME,
            base_url=settings.AI_PROVIDER_BASE_URL,
        )

    if ptype not in ("offline", "mock"):
        logger.warning("Unknown AI_PROVIDER_TYPE '%s'. Falling back to offline.", ptype)

    return OfflineStructuredProvider()
