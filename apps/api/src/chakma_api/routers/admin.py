from __future__ import annotations

import asyncio
import subprocess
import sys
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from chakma_api.core.config import find_repo_root
from chakma_api.core.security import require_admin
from chakma_api.routers.deps import get_rag
from chakma_api.services.rag import RagIndex

router = APIRouter()


@router.post("/admin/rebuild-training", dependencies=[Depends(require_admin)])
async def rebuild_training_endpoint(
    rag: Annotated[RagIndex, Depends(get_rag)],
) -> dict[str, Any]:
    root = find_repo_root()
    script_path = root / "ml" / "scripts" / "prepare_training_data.py"
    proc = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        cwd=str(root),
    )
    await asyncio.to_thread(rag.reload)
    return {
        "ok": proc.returncode == 0,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
