"""
Streaming chat client for any OpenAI-compatible endpoint.

Groq, Hugging Face's inference router and Ollama all speak the OpenAI
chat completions protocol, so one client covers every provider and only
the base URL, key and model change.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol

from openai import AsyncOpenAI

import config


@dataclass(frozen=True)
class ProviderSettings:
    base_url: str
    api_key: str
    model: str


def provider_settings(provider: str | None = None) -> ProviderSettings:
    provider = (provider or config.LLM_PROVIDER).lower()
    if provider == "groq":
        return ProviderSettings(
            "https://api.groq.com/openai/v1", config.GROQ_API_KEY or "", config.GROQ_MODEL
        )
    if provider == "huggingface":
        return ProviderSettings(
            "https://router.huggingface.co/v1", config.HF_TOKEN or "", config.MODEL_ID
        )
    if provider == "ollama":
        return ProviderSettings(
            config.OLLAMA_BASE_URL.rstrip("/") + "/v1", "ollama", config.OLLAMA_MODEL
        )
    raise ValueError(f"Unknown LLM provider: {provider}")


class ChatModel(Protocol):
    def stream(self, system: str, user: str) -> AsyncIterator[str]: ...


class OpenAICompatibleChat:

    def __init__(self, settings: ProviderSettings, temperature: float = 0.2,
                 max_tokens: int = 1200, timeout: float = 60.0):
        self.settings = settings
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client = AsyncOpenAI(
            base_url=settings.base_url, api_key=settings.api_key, timeout=timeout, max_retries=1
        )

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        response = await self._client.chat.completions.create(
            model=self.settings.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=True,
        )
        async for chunk in response:
            if chunk.choices and (delta := chunk.choices[0].delta.content):
                yield delta


class MockChat:
    """Deterministic offline stand-in (USE_MOCK_LLM=true, tests, demos without keys)."""

    def __init__(self, text: str | None = None):
        self.text = text

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        text = self.text or (
            "## Summary\n\nThis is a mock answer. The retrieved work suggests a "
            "clear direction [P1], with supporting evidence from a second study [P2].\n"
        )
        for word in text.split(" "):
            yield word + " "


_chat_model: ChatModel | None = None


def get_chat_model() -> ChatModel:
    global _chat_model
    if _chat_model is None:
        _chat_model = MockChat() if config.USE_MOCK_LLM else OpenAICompatibleChat(provider_settings())
    return _chat_model
