from __future__ import annotations

from chakma_api.core.config import Settings
from chakma_api.providers.base import ChatProvider, ProviderError
from chakma_api.providers.gguf import GgufProvider
from chakma_api.providers.gguf import is_available as gguf_available
from chakma_api.providers.ollama import OllamaProvider
from chakma_api.providers.openai_compat import OpenAICompatProvider


def available_providers(settings: Settings) -> list[str]:
    providers = ["ollama"]
    if settings.openai_base_url.strip() and settings.openai_model.strip():
        providers.append("openai")
    if gguf_available():
        providers.append("gguf")
    return providers


def get_provider(name: str, settings: Settings) -> ChatProvider:
    if name == "ollama":
        return OllamaProvider(base_url=settings.ollama_url, model=settings.ollama_model)
    if name == "openai":
        return OpenAICompatProvider(
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )
    if name == "gguf":
        return GgufProvider(settings)
    raise ProviderError(f"Unknown provider: {name}")
