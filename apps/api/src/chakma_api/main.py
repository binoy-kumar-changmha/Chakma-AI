from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from chakma_api.core.config import get_settings
from chakma_api.db.models import Feedback
from chakma_api.db.session import create_db_engine, create_session_factory, init_db
from chakma_api.routers import (
    admin,
    chat,
    config,
    conversations,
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
    rag = RagIndex(settings.data_dir)
    app.state.rag = rag

    db_engine = create_db_engine(settings.resolved_database_url())
    session_factory = create_session_factory(db_engine)
    app.state.db_engine = db_engine
    app.state.session_factory = session_factory

    await init_db(db_engine)

    async with session_factory() as db:
        existing_rows = (await db.scalars(select(Feedback).order_by(Feedback.created_at.asc()))).all()
        if not existing_rows and rag.feedback:
            for item in rag.feedback:
                db.add(
                    Feedback(
                        user_message=item.get("user_message", ""),
                        original_reply=item.get("original_reply", ""),
                        corrected_chakma=item.get("corrected_chakma", ""),
                        ccp=item.get("ccp", ""),
                        ccp_bn=item.get("ccp_bn", ""),
                        ccp_roman=item.get("ccp_roman", ""),
                        english_meaning=item.get("english_meaning", ""),
                    )
                )
            await db.commit()
            existing_rows = (await db.scalars(select(Feedback).order_by(Feedback.created_at.asc()))).all()

        rag.feedback = [
            {
                "user_message": r.user_message,
                "original_reply": r.original_reply,
                "corrected_chakma": r.corrected_chakma,
                "ccp": r.ccp,
                "ccp_bn": r.ccp_bn,
                "ccp_roman": r.ccp_roman,
                "english_meaning": r.english_meaning,
            }
            for r in existing_rows
        ]

    yield

    await db_engine.dispose()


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
        conversations.router,
        transliterate.router,
        dataset.router,
        feedback.router,
        stats.router,
        admin.router,
    ):
        app.include_router(router, prefix="/api")

    return app


app = create_app()
