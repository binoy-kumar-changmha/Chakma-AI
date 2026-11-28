from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from chakma_api.db.models import Conversation, Message
from chakma_api.providers.base import ChatProvider, ProviderError
from chakma_api.schemas.chat import ChatReply, ChatRequest, ChatResponse
from chakma_api.services.prompt import build_messages
from chakma_api.services.rag import RagIndex
from chakma_api.services.sanitizer import StreamSanitizer, sanitize_reply
from chakma_api.services.transliterator import detect_script


def _sse_event(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _make_title(text: str) -> str:
    clean = " ".join(text.strip().split())
    if not clean:
        return "New chat"
    return f"{clean[:40]}…" if len(clean) > 40 else clean


async def _ensure_conversation_and_save_user(
    session_factory: async_sessionmaker[AsyncSession],
    conversation_id: str,
    user_message: str,
    skip_save_user: bool,
) -> None:
    now = datetime.now(UTC)
    async with session_factory() as db:
        conv = await db.get(Conversation, conversation_id)
        if conv is None:
            conv = Conversation(
                id=conversation_id,
                title=_make_title(user_message),
                created_at=now,
                updated_at=now,
            )
            db.add(conv)
        else:
            conv.updated_at = now

        if not skip_save_user:
            db.add(
                Message(
                    conversation_id=conversation_id,
                    role="user",
                    content=user_message,
                    status="done",
                    created_at=now,
                )
            )
        await db.commit()


async def _save_assistant_message(
    session_factory: async_sessionmaker[AsyncSession],
    conversation_id: str,
    content: str,
    status: str,
    meta: dict[str, Any] | None,
) -> str:
    now = datetime.now(UTC)
    async with session_factory() as db:
        conv = await db.get(Conversation, conversation_id)
        if conv is not None:
            conv.updated_at = now
        msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            status=status,
            meta_json=json.dumps(meta, ensure_ascii=False) if meta else None,
            created_at=now,
        )
        db.add(msg)
        await db.commit()
        await db.refresh(msg)
        return msg.id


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
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> AsyncIterator[str]:
    start = time.perf_counter()
    detected, hits, messages = prepare_chat(req, rag)

    if req.conversation_id and session_factory is not None:
        await _ensure_conversation_and_save_user(
            session_factory=session_factory,
            conversation_id=req.conversation_id,
            user_message=req.message,
            skip_save_user=req.skip_save_user,
        )

    meta_payload: dict[str, Any] = {
        "provider": provider.name,
        "model": provider.model,
        "detected_script": detected,
        "references": hits[:4],
    }
    yield _sse_event("meta", meta_payload)

    sanitizer = StreamSanitizer()
    raw_chunks: list[str] = []
    streamed_parts: list[str] = []

    try:
        async for chunk in provider.stream(messages):
            if not chunk:
                continue
            raw_chunks.append(chunk)
            delta = sanitizer.feed(chunk)
            if delta:
                streamed_parts.append(delta)
                yield _sse_event("delta", {"text": delta})

        tail = sanitizer.flush()
        if tail:
            streamed_parts.append(tail)
            yield _sse_event("delta", {"text": tail})

        final_text = sanitize_reply("".join(raw_chunks), req.output_script)
        latency_ms = int((time.perf_counter() - start) * 1000)

        done_payload: dict[str, Any] = {"text": final_text, "latency_ms": latency_ms}
        if req.conversation_id and session_factory is not None:
            saved_meta = {**meta_payload, "latency_ms": latency_ms}
            saved_id = await _save_assistant_message(
                session_factory=session_factory,
                conversation_id=req.conversation_id,
                content=final_text,
                status="done",
                meta=saved_meta,
            )
            done_payload["message_id"] = saved_id

        yield _sse_event("done", done_payload)
    except asyncio.CancelledError:
        if req.conversation_id and session_factory is not None and streamed_parts:
            partial_text = sanitize_reply("".join(raw_chunks), req.output_script) or "".join(streamed_parts)
            latency_ms = int((time.perf_counter() - start) * 1000)
            saved_meta = {**meta_payload, "latency_ms": latency_ms}
            await asyncio.shield(
                _save_assistant_message(
                    session_factory=session_factory,
                    conversation_id=req.conversation_id,
                    content=partial_text,
                    status="stopped",
                    meta=saved_meta,
                )
            )
        raise
    except Exception as exc:  # noqa: BLE001
        yield _sse_event("error", {"message": str(exc)})
