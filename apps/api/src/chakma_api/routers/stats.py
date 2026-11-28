from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from chakma_api.routers.deps import get_rag
from chakma_api.services.rag import RagIndex

router = APIRouter()


@router.get("/stats")
async def stats_endpoint(rag: Annotated[RagIndex, Depends(get_rag)]) -> dict[str, int]:
    return rag.stats()
