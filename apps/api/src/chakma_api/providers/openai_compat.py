from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from chakma_api.providers.base import ProviderError


class OpenAICompatProvider:
    name = "openai"

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _validate(self) -> None:
        if not self.base_url or not self.model:
            raise ProviderError("OPENAI_BASE_URL and OPENAI_MODEL must be set in apps/api/.env.")

    async def complete(self, messages: list[dict[str, str]]) -> str:
        self._validate()
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json={"model": self.model, "messages": messages, "temperature": 0.4},
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
        except Exception as exc:
            raise ProviderError(f"API call failed: {exc}") from exc

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        self._validate()
        try:
            async with httpx.AsyncClient(timeout=60.0) as client, client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json={"model": self.model, "messages": messages, "temperature": 0.4, "stream": True},
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    data = json.loads(payload)
                    choices = data.get("choices") or []
                    if choices:
                        delta = choices[0].get("delta", {}).get("content")
                        if delta:
                            yield delta
        except Exception as exc:
            raise ProviderError(f"API call failed: {exc}") from exc
