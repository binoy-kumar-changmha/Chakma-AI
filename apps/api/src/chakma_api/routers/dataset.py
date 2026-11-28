from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from chakma_api.routers.deps import get_rag
from chakma_api.services.rag import RagIndex

router = APIRouter()


@router.get("/dataset")
async def dataset_endpoint(
    rag: Annotated[RagIndex, Depends(get_rag)],
    q: str = "",
    limit: int = 30,
    offset: int = 0,
) -> dict[str, Any]:
    clamped_limit = max(1, min(limit, 100))
    return rag.search_dataset(query=q, limit=clamped_limit, offset=max(offset, 0))
