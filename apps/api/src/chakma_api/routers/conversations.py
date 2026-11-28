from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from chakma_api.db.models import Conversation, Message
from chakma_api.routers.deps import get_db
from chakma_api.schemas.conversations import (
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdate,
    MessageOut,
    TruncateRequest,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _parse_meta(meta_json: str | None) -> dict[str, Any] | None:
    if not meta_json:
        return None
    try:
        parsed = json.loads(meta_json)
        return parsed if isinstance(parsed, dict) else None
    except ValueError:
        return None


def _to_message_out(msg: Message) -> MessageOut:
    return MessageOut(
        id=msg.id,
        role=msg.role,
        content=msg.content,
        status=msg.status,
        error=msg.error,
        meta=_parse_meta(msg.meta_json),
        created_at=msg.created_at,
    )


@router.get("", response_model=list[ConversationSummary])
async def list_conversations(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ConversationSummary]:
    stmt = (
        select(
            Conversation,
            func.count(Message.id).label("message_count"),
        )
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc())
    )
    rows = (await db.execute(stmt)).all()
    return [
        ConversationSummary(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=int(count),
        )
        for conv, count in rows
    ]


@router.post("", response_model=ConversationDetail, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationDetail:
    now = datetime.now(UTC)
    conv = Conversation(title=payload.title.strip() or "New chat", created_at=now, updated_at=now)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return ConversationDetail(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[],
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationDetail:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    msgs = (
        await db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
    ).all()

    return ConversationDetail(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[_to_message_out(m) for m in msgs],
    )


@router.patch("/{conversation_id}", response_model=ConversationSummary)
async def rename_conversation(
    conversation_id: str,
    payload: ConversationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationSummary:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    conv.title = payload.title.strip()
    conv.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(conv)

    msg_count = await db.scalar(
        select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
    )
    return ConversationSummary(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=int(msg_count or 0),
    )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, bool]:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    await db.delete(conv)
    await db.commit()
    return {"ok": True}


@router.post("/{conversation_id}/truncate")
async def truncate_conversation(
    conversation_id: str,
    payload: TruncateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    msgs = (
        await db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
    ).all()

    idx = next((i for i, m in enumerate(msgs) if m.id == payload.from_message_id), -1)
    if idx == -1:
        return {"ok": True, "deleted": 0}

    ids_to_delete = [m.id for m in msgs[idx:]]
    await db.execute(delete(Message).where(Message.id.in_(ids_to_delete)))
    conv.updated_at = datetime.now(UTC)
    await db.commit()
    return {"ok": True, "deleted": len(ids_to_delete)}
