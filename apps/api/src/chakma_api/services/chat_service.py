from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator
from typing import Any

from chakma_api.providers.base import ChatProvider, ProviderError
from chakma_api.schemas.chat import ChatReply, ChatRequest, ChatResponse
from chakma_api.services.prompt import build_messages
from chakma_api.services.rag import RagIndex
from chakma_api.services.sanitizer import StreamSanitizer, sanitize_reply
from chakma_api.services.transliterator import detect_script


def _sse_event(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def prepare_chat(
    req: ChatRequest,
    rag: RagIndex,
) -> tuple[str, list[dict[str, Any]], list[dict[str, str]]]:
    detected = detect_script(req.message)
    hits = rag.retrieve(req.message, top_k=6)
    history = [{"role": t.role, "content": t.content} for t in req.history]
    messages = build_messages(
        message=req.message,
        history=history,
        output_script=req.output_script,
        hits=hits,
        feedback=rag.feedback,
    )
    return detected, hits, messages


async def complete_chat(
    req: ChatRequest,
    rag: RagIndex,
    provider: ChatProvider,
) -> ChatResponse:
    detected, hits, messages = prepare_chat(req, rag)
    try:
        raw_text = await provider.complete(messages)
        clean_text = sanitize_reply(raw_text, req.output_script)
        return ChatResponse(
            mode=f"{provider.name} ({provider.model} + amlan107 RAG)",
            detected_script=detected,
            reply=ChatReply(primary=clean_text),
            references=hits[:4],
        )
    except ProviderError as exc:
        return ChatResponse(
            mode=f"{provider.name} (error)",
            detected_script=detected,
            error=str(exc),
            references=hits[:4],
        )
    except Exception as exc:  # noqa: BLE001
        return ChatResponse(
            mode=f"{provider.name} (error)",
            detected_script=detected,
            error=str(exc),
            references=hits[:4],
        )


async def stream_chat(
    req: ChatRequest,
    rag: RagIndex,
    provider: ChatProvider,
) -> AsyncIterator[str]:
    start = time.perf_counter()
    detected, hits, messages = prepare_chat(req, rag)

    yield _sse_event(
        "meta",
        {
            "provider": provider.name,
            "model": provider.model,
            "detected_script": detected,
            "references": hits[:4],
        },
    )

    sanitizer = StreamSanitizer()
    raw_chunks: list[str] = []

    try:
        async for chunk in provider.stream(messages):
            if not chunk:
                continue
            raw_chunks.append(chunk)
            delta = sanitizer.feed(chunk)
            if delta:
                yield _sse_event("delta", {"text": delta})

        tail = sanitizer.flush()
        if tail:
            yield _sse_event("delta", {"text": tail})

        final_text = sanitize_reply("".join(raw_chunks), req.output_script)
        latency_ms = int((time.perf_counter() - start) * 1000)
        yield _sse_event("done", {"text": final_text, "latency_ms": latency_ms})
    except Exception as exc:  # noqa: BLE001
        yield _sse_event("error", {"message": str(exc)})
