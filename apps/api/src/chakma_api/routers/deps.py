from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from chakma_api.core.config import Settings, get_settings
from chakma_api.providers import get_provider
from chakma_api.providers.base import ChatProvider
from chakma_api.schemas.chat import ChatRequest
from chakma_api.services.rag import RagIndex


def get_rag(request: Request) -> RagIndex:
    return request.app.state.rag


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    return request.app.state.session_factory


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


def get_provider_dep(
    req: ChatRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatProvider:
    provider_name = req.provider or settings.llm_provider
    return get_provider(provider_name, settings)
