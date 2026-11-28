from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from chakma_api.db.models import Feedback
from chakma_api.routers.deps import get_db, get_rag
from chakma_api.schemas.chat import FeedbackRequest
from chakma_api.services.rag import RagIndex
from chakma_api.services.transliterator import to_all_scripts

router = APIRouter()


@router.post("/feedback")
async def feedback_endpoint(
    req: FeedbackRequest,
    rag: Annotated[RagIndex, Depends(get_rag)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    corrected = req.corrected_chakma.strip()
    scripts = to_all_scripts(corrected)
    row = Feedback(
        user_message=req.user_message.strip(),
        original_reply=req.original_reply.strip(),
        corrected_chakma=corrected,
        ccp=scripts["chakma"],
        ccp_bn=scripts["bangla"],
        ccp_roman=scripts["roman"],
        english_meaning=req.english_meaning.strip(),
    )
    db.add(row)
    await db.commit()

    entry = {
        "user_message": row.user_message,
        "original_reply": row.original_reply,
        "corrected_chakma": row.corrected_chakma,
        "ccp": row.ccp,
        "ccp_bn": row.ccp_bn,
        "ccp_roman": row.ccp_roman,
        "english_meaning": row.english_meaning,
    }
    rag.feedback.append(entry)
    return {"ok": True, "saved": entry, "total_feedback": len(rag.feedback)}
