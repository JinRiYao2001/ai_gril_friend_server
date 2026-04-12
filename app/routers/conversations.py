import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user_id
from app.schemas.conversation import ConversationResponse, ConversationTargetInfo
from app.schemas.message import MessageResponse
from app.services import conversation_service

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationResponse])
async def get_conversations(
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    data = await conversation_service.get_conversations(current_user_id, db)
    result = []
    for item in data:
        conv = item["conversation"]
        last_msg = item["last_message"]
        target = item["target"]
        result.append(
            ConversationResponse(
                id=conv.id,
                thread_id=conv.thread_id,
                target=ConversationTargetInfo(**target),
                last_message=MessageResponse(
                    id=last_msg.id,
                    thread_id=last_msg.thread_id,
                    sender_id=last_msg.sender_id,
                    sender_type=last_msg.sender_type,
                    content_type=last_msg.content_type,
                    content=last_msg.content,
                    meta=last_msg.meta,
                    is_read=last_msg.is_read,
                    created_at=last_msg.created_at,
                ) if last_msg else None,
                unread_count=conv.unread_count,
                last_message_at=conv.last_message_at,
                created_at=conv.created_at,
            )
        )
    return result


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: uuid.UUID,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, le=100),
    before_id: Optional[uuid.UUID] = Query(None),
):
    messages = await conversation_service.get_messages(
        conversation_id, current_user_id, db, limit, before_id
    )
    return [
        MessageResponse(
            id=m.id,
            thread_id=m.thread_id,
            sender_id=m.sender_id,
            sender_type=m.sender_type,
            content_type=m.content_type,
            content=m.content,
            meta=m.meta,
            is_read=m.is_read,
            created_at=m.created_at,
        )
        for m in messages
    ]


@router.patch("/{conversation_id}/read")
async def mark_read(
    conversation_id: uuid.UUID,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await conversation_service.mark_conversation_read(conversation_id, current_user_id, db)
    return {"message": "Marked as read"}
