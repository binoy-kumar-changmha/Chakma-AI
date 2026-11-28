from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

STOP_TOKENS = ["<end_of_turn>", "<start_of_turn>", "<eos>"]


class ProviderError(RuntimeError):
    """Raised when an LLM provider cannot fulfill a request."""


class ChatProvider(Protocol):
    name: str
    model: str

    async def complete(self, messages: list[dict[str, str]]) -> str: ...

    def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]: ...
