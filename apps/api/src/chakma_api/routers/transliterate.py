from __future__ import annotations

from fastapi import APIRouter

from chakma_api.schemas.chat import TransliterateRequest, TransliterateResponse
from chakma_api.services.transliterator import to_all_scripts

router = APIRouter()


@router.post("/transliterate", response_model=TransliterateResponse)
async def transliterate_endpoint(req: TransliterateRequest) -> dict[str, str]:
    return to_all_scripts(req.text)
