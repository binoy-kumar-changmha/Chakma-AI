from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class HistoryTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[HistoryTurn] = Field(default_factory=list)
    provider: Literal["ollama", "gguf", "openai"] | None = None
    output_script: Literal["auto", "chakma", "bangla", "roman"] = "auto"
    conversation_id: str | None = None
    skip_save_user: bool = False


class ChatReply(BaseModel):
    primary: str


class ChatResponse(BaseModel):
    mode: str
    detected_script: str
    reply: ChatReply | None = None
    references: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None


class TransliterateRequest(BaseModel):
    text: str


class TransliterateResponse(BaseModel):
    detected_script: str
    chakma: str
    bangla: str
    roman: str


class FeedbackRequest(BaseModel):
    user_message: str
    original_reply: str = ""
    corrected_chakma: str
    english_meaning: str = ""
