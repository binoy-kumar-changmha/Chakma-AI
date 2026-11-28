from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from chakma_api.providers.base import STOP_TOKENS, ProviderError


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def _conn_error(self, exc: Exception) -> ProviderError:
        return ProviderError(
            f"Could not reach Ollama at {self.base_url} with model '{self.model}'. "
            f"Make sure Ollama is running (`ollama serve`) and the model exists. Details: {exc}"
        )

    async def complete(self, messages: list[dict[str, str]]) -> str:
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": False,
                        "options": {"stop": STOP_TOKENS},
                    },
                )
                resp.raise_for_status()
                return resp.json()["message"]["content"]
        except Exception as exc:
            raise self._conn_error(exc) from exc

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        try:
            async with httpx.AsyncClient(timeout=120.0) as client, client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": True,
                    "options": {"stop": STOP_TOKENS},
                },
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    chunk = data.get("message", {}).get("content", "")
                    if chunk:
                        yield chunk
                    if data.get("done"):
                        break
        except Exception as exc:
            raise self._conn_error(exc) from exc
