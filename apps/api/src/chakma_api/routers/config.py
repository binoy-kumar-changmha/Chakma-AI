from __future__ import annotations

from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends

from chakma_api.core.config import Settings, get_settings
from chakma_api.providers import available_providers

router = APIRouter()

OUTPUT_SCRIPTS = ["auto", "chakma", "bangla", "roman"]


async def _fetch_ollama_status(ollama_url: str, ollama_model: str) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{ollama_url.rstrip('/')}/api/tags")
            resp.raise_for_status()
            models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
            has_chakma = any(
                m == ollama_model or m.startswith(f"{ollama_model}:") for m in models
            )
            return {"running": True, "models": models, "has_chakma_model": has_chakma}
    except (httpx.HTTPError, ValueError):
        return {"running": False, "models": [], "has_chakma_model": False}


@router.get("/config")
async def get_config(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    ollama = await _fetch_ollama_status(settings.ollama_url, settings.ollama_model)
    return {
        "default_provider": settings.llm_provider,
        "providers": available_providers(settings),
        "output_scripts": OUTPUT_SCRIPTS,
        "ollama": ollama,
    }
