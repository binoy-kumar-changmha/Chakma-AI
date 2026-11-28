from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from chakma_api.db.models import Feedback
from chakma_api.routers.deps import get_db, get_rag
from chakma_api.services.rag import RagIndex

router = APIRouter()


@router.get("/stats")
async def stats_endpoint(
    rag: Annotated[RagIndex, Depends(get_rag)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, int]:
    stats = rag.stats()
    fb_count = await db.scalar(select(func.count(Feedback.id)))
    stats["custom_feedback"] = int(fb_count or 0)
    return stats
