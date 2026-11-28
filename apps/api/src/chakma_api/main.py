from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from chakma_api.core.config import get_settings
from chakma_api.routers import (
    admin,
    chat,
    config,
    dataset,
    feedback,
    health,
    stats,
    transliterate,
)
from chakma_api.services.rag import RagIndex


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.rag = RagIndex(settings.data_dir)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Chakma AI API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in (
        health.router,
        config.router,
        chat.router,
        transliterate.router,
        dataset.router,
        feedback.router,
        stats.router,
        admin.router,
    ):
        app.include_router(router, prefix="/api")

    return app


app = create_app()
