"""
Chakma AI — FastAPI backend serving the React + Vite frontend & Ollama/OpenAI RAG API.

Run locally:
    .venv/bin/uvicorn chakma_ai.app:app --reload --port 8000
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from chakma_ai.engine import ChakmaEngine
from chakma_ai.transliterator import to_all_scripts

ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIST = ROOT / "frontend" / "dist"
FRONTEND_ASSETS = FRONTEND_DIST / "assets"

app = FastAPI(title="Chakma AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = ChakmaEngine()

if FRONTEND_ASSETS.is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS)), name="assets")


class ChatRequest(BaseModel):
    message: str
    mode: str = "ollama"
    output_script: str = "auto"
    history: list[dict[str, str]] = []
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "chakma-ai"
    api_base: str = ""
    api_key: str = ""
    api_model: str = ""


class TransliterateRequest(BaseModel):
    text: str


class FeedbackRequest(BaseModel):
    user_message: str
    original_reply: str = ""
    corrected_chakma: str
    english_meaning: str = ""


@app.get("/api/stats")
def api_stats() -> dict[str, Any]:
    train_file = ROOT / "data" / "training" / "train.jsonl"
    train_count = 0
    if train_file.exists():
        with train_file.open("r", encoding="utf-8") as f:
            train_count = sum(1 for _ in f)
    return {
        "corpus_rows": len(engine.rows),
        "custom_feedback": len(engine.feedback),
        "train_samples": train_count,
    }


@app.get("/api/ollama-status")
def api_ollama_status(url: str = "http://localhost:11434") -> dict[str, Any]:
    try:
        resp = requests.get(f"{url.rstrip('/')}/api/tags", timeout=2)
        resp.raise_for_status()
        models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
        has_chakma = any(m == "chakma-ai" or m.startswith("chakma-ai:") for m in models)
        return {"running": True, "models": models, "has_chakma_model": has_chakma}
    except Exception:
        return {"running": False, "models": [], "has_chakma_model": False}


@app.post("/api/chat")
def api_chat(req: ChatRequest) -> dict[str, Any]:
    effective_mode = req.mode
    if os.getenv("CHAKMA_DEFAULT_MODE") == "gguf" and req.mode == "ollama":
        effective_mode = "gguf"
    return engine.chat(
        message=req.message,
        mode=effective_mode,
        output_script=req.output_script,
        history=req.history,
        ollama_url=req.ollama_url,
        ollama_model=req.ollama_model,
        api_base=req.api_base,
        api_key=req.api_key,
        api_model=req.api_model,
    )


@app.post("/api/transliterate")
def api_transliterate(req: TransliterateRequest) -> dict[str, str]:
    return to_all_scripts(req.text)


@app.get("/api/dataset")
def api_dataset(q: str = "", limit: int = 30, offset: int = 0) -> dict[str, Any]:
    clamped_limit = max(1, min(limit, 100))
    return engine.search_dataset(query=q, limit=clamped_limit, offset=max(offset, 0))


@app.post("/api/feedback")
def api_feedback(req: FeedbackRequest) -> dict[str, Any]:
    saved = engine.save_feedback(
        user_message=req.user_message,
        original_reply=req.original_reply,
        corrected_chakma=req.corrected_chakma,
        english_meaning=req.english_meaning,
    )
    return {"ok": True, "saved": saved, "total_feedback": len(engine.feedback)}


@app.post("/api/rebuild-training")
def api_rebuild_training() -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepare_training_data.py")],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    engine.reload()
    return {
        "ok": proc.returncode == 0,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


@app.get("/", response_model=None)
def index() -> FileResponse | HTMLResponse:
    index_file = FRONTEND_DIST / "index.html"
    if index_file.is_file():
        return FileResponse(str(index_file))
    return HTMLResponse(
        "<!doctype html><html><body style='background:#212121;color:#ececec;font-family:sans-serif;padding:2rem'>"
        "Frontend not built yet. Run <code>cd frontend && npm install && npm run build</code>."
        "</body></html>",
        status_code=200,
    )
