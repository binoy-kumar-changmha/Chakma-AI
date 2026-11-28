from __future__ import annotations

import asyncio
import importlib.util
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from starlette.concurrency import iterate_in_threadpool

from chakma_api.core.config import Settings
from chakma_api.providers.base import STOP_TOKENS, ProviderError


def is_available() -> bool:
    return importlib.util.find_spec("llama_cpp") is not None


class GgufProvider:
    name = "gguf"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.hf_gguf_file or "chakma-ai-Q4_K_M.gguf"
        self._llm: Any = None

    def _get_llm(self) -> Any:
        if self._llm is not None:
            return self._llm
        if not is_available():
            raise ProviderError("llama-cpp-python is not installed.")

        from llama_cpp import Llama

        gguf_path = self.settings.gguf_path.strip()
        if not gguf_path or not Path(gguf_path).is_file():
            local_default = self.settings.models_dir / "chakma-ai-Q4_K_M.gguf"
            if local_default.is_file():
                gguf_path = str(local_default)
            else:
                repo_id = self.settings.hf_gguf_repo.strip()
                filename = self.settings.hf_gguf_file.strip() or "chakma-ai-Q4_K_M.gguf"
                if not repo_id:
                    raise ProviderError(
                        "Set HF_GGUF_REPO or GGUF_PATH in apps/api/.env to run GGUF mode."
                    )
                from huggingface_hub import hf_hub_download

                gguf_path = hf_hub_download(repo_id=repo_id, filename=filename)

        self._llm = Llama(
            model_path=gguf_path,
            n_ctx=2048,
            n_threads=os.cpu_count() or 2,
            verbose=False,
        )
        return self._llm

    async def complete(self, messages: list[dict[str, str]]) -> str:
        try:
            def _run() -> str:
                llm = self._get_llm()
                out = llm.create_chat_completion(
                    messages=messages,
                    max_tokens=512,
                    temperature=0.3,
                    stop=STOP_TOKENS,
                )
                return out["choices"][0]["message"]["content"]

            return await asyncio.to_thread(_run)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(f"GGUF inference failed: {exc}") from exc

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        try:
            llm = await asyncio.to_thread(self._get_llm)

            def _iter():
                return llm.create_chat_completion(
                    messages=messages,
                    max_tokens=512,
                    temperature=0.3,
                    stop=STOP_TOKENS,
                    stream=True,
                )

            gen = await asyncio.to_thread(_iter)
            async for chunk in iterate_in_threadpool(gen):
                choices = chunk.get("choices") or []
                if choices:
                    delta = choices[0].get("delta", {}).get("content")
                    if delta:
                        yield delta
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(f"GGUF inference failed: {exc}") from exc
