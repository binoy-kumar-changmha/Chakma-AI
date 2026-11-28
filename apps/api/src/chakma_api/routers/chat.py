from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from chakma_api.providers.base import ChatProvider
from chakma_api.routers.deps import get_provider_dep, get_rag, get_session_factory
from chakma_api.schemas.chat import ChatRequest, ChatResponse
from chakma_api.services.chat_service import complete_chat, stream_chat
from chakma_api.services.rag import RagIndex

router = APIRouter()


@router.post("/chat", response_model=ChatResponse, response_model_exclude_none=True)
async def chat_endpoint(
    req: ChatRequest,
    rag: Annotated[RagIndex, Depends(get_rag)],
    provider: Annotated[ChatProvider, Depends(get_provider_dep)],
) -> ChatResponse:
    return await complete_chat(req, rag, provider)


@router.post("/chat/stream")
async def chat_stream_endpoint(
    req: ChatRequest,
    rag: Annotated[RagIndex, Depends(get_rag)],
    provider: Annotated[ChatProvider, Depends(get_provider_dep)],
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> StreamingResponse:
    return StreamingResponse(
        stream_chat(req, rag, provider, session_factory=session_factory),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
