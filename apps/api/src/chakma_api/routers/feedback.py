from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from chakma_api.routers.deps import get_rag
from chakma_api.schemas.chat import FeedbackRequest
from chakma_api.services.rag import RagIndex

router = APIRouter()


@router.post("/feedback")
async def feedback_endpoint(
    req: FeedbackRequest,
    rag: Annotated[RagIndex, Depends(get_rag)],
) -> dict[str, Any]:
    saved = rag.save_feedback(
        user_message=req.user_message,
        original_reply=req.original_reply,
        corrected_chakma=req.corrected_chakma,
        english_meaning=req.english_meaning,
    )
    return {"ok": True, "saved": saved, "total_feedback": len(rag.feedback)}
