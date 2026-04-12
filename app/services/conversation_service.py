import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, nulls_last, desc
from fastapi import HTTPException
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.models.npc import NPC
from app.core.storage import public_url


async def get_conversations(user_id: uuid.UUID, db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(nulls_last(desc(Conversation.last_message_at)))
    )
    conversations = result.scalars().all()

    output = []
    for conv in conversations:
        last_msg = None
        if conv.last_message_id:
            msg_result = await db.execute(
                select(Message).where(Message.id == conv.last_message_id)
            )
            last_msg = msg_result.scalar_one_or_none()

        target_info = await _get_target_info(conv.target_id, conv.target_type, db)
        output.append({"conversation": conv, "last_message": last_msg, "target": target_info})

    return output


async def get_messages(
    conversation_id: uuid.UUID,
    user_id: uuid.UUID,
    db: AsyncSession,
    limit: int = 50,
    before_id: Optional[uuid.UUID] = None,
) -> list[Message]:
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    conv = conv_result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    query = select(Message).where(Message.thread_id == conv.thread_id)
    if before_id:
        before_result = await db.execute(select(Message).where(Message.id == before_id))
        before_msg = before_result.scalar_one_or_none()
        if before_msg:
            query = query.where(Message.created_at < before_msg.created_at)

    query = query.order_by(desc(Message.created_at)).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def mark_conversation_read(
    conversation_id: uuid.UUID,
    user_id: uuid.UUID,
    db: AsyncSession,
) -> None:
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    conv = conv_result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv.unread_count = 0
    await db.execute(
        update(Message)
        .where(Message.thread_id == conv.thread_id, Message.is_read == False)
        .values(is_read=True)
    )
    await db.commit()


async def _get_target_info(
    target_id: uuid.UUID,
    target_type: str,
    db: AsyncSession,
) -> dict:
    if target_type == "user":
        result = await db.execute(select(User).where(User.id == target_id))
        target = result.scalar_one_or_none()
        if target:
            return {
                "id": target.id,
                "name": target.nickname,
                "avatar_url": public_url(target.avatar_key),
                "target_type": "user",
            }
    elif target_type == "npc":
        result = await db.execute(select(NPC).where(NPC.id == target_id))
        target = result.scalar_one_or_none()
        if target:
            return {
                "id": target.id,
                "name": target.name,
                "avatar_url": public_url(target.avatar_key),
                "target_type": "npc",
            }
    return {"id": target_id, "name": "Unknown", "avatar_url": None, "target_type": target_type}
