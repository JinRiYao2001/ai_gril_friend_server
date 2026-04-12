"""
通用 NPC 聊天接口

POST /api/v1/chat/npc/{npc_id}

流程：
1. 验证用户已添加该 NPC（friendship 存在）
2. 获取或创建 Conversation，取得 thread_id
3. 加载最近 WINDOW_SIZE 条消息（短期上下文）
4. 加载 Friendship.history_summary（窗口外历史摘要）
5. 从 Qdrant 检索相关长期记忆（user_id + npc_id 双重隔离）
6. 通过 agent_router 获取对应 agent，调用 invoke（线程池）
7. 将用户消息和 NPC 回复写入 DB，更新 Conversation
8. 后台任务：检查是否需要压缩历史 + 提取记忆
9. 返回 NPC 回复
"""

import uuid
import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.dependencies import get_db, get_current_user_id
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.friendship import Friendship
from app.models.user import User
from app.core.utils import make_thread_id
from npc.memory import npc_memory

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])

WINDOW_SIZE = 20


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    message_id: uuid.UUID
    content: str


async def _get_or_create_conversation(
    user_id: uuid.UUID,
    npc_id: uuid.UUID,
    db: AsyncSession,
) -> Conversation:
    result = await db.execute(
        select(Conversation).where(
            Conversation.user_id == user_id,
            Conversation.target_id == npc_id,
            Conversation.target_type == "npc",
        )
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        conv = Conversation(
            user_id=user_id,
            target_id=npc_id,
            target_type="npc",
            thread_id=make_thread_id(user_id, npc_id, "npc"),
        )
        db.add(conv)
        await db.flush()
    return conv


async def _load_short_term_history(thread_id: str, db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Message)
        .where(Message.thread_id == thread_id, Message.content_type == "text")
        .order_by(desc(Message.created_at))
        .limit(WINDOW_SIZE)
    )
    messages = list(reversed(result.scalars().all()))
    return [
        {"role": "user" if m.sender_type == "user" else "npc", "content": m.content or ""}
        for m in messages
    ]


async def _save_messages(
    thread_id: str,
    user_id: uuid.UUID,
    npc_id: uuid.UUID,
    user_content: str,
    npc_content: str,
    conv: Conversation,
    db: AsyncSession,
) -> Message:
    now = datetime.now(timezone.utc)

    user_msg = Message(
        thread_id=thread_id,
        sender_id=user_id,
        sender_type="user",
        content_type="text",
        content=user_content,
        is_read=True,
    )
    db.add(user_msg)
    await db.flush()

    npc_msg = Message(
        thread_id=thread_id,
        sender_id=npc_id,
        sender_type="npc",
        content_type="text",
        content=npc_content,
        is_read=False,
    )
    db.add(npc_msg)
    await db.flush()

    conv.last_message_id = npc_msg.id
    conv.last_message_at = now
    conv.unread_count = conv.unread_count + 1

    await db.commit()
    await db.refresh(npc_msg)
    return npc_msg


@router.post("/npc/{npc_id}", response_model=ChatResponse)
async def chat_with_npc(
    npc_id: uuid.UUID,
    body: ChatRequest,
    background_tasks: BackgroundTasks,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    # 1. 验证 friendship
    fs_result = await db.execute(
        select(Friendship).where(
            Friendship.user_id == current_user_id,
            Friendship.npc_id == npc_id,
            Friendship.status == "accepted",
        )
    )
    if not fs_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You haven't added this NPC yet",
        )

    # 2. 用户昵称
    user_result = await db.execute(select(User).where(User.id == current_user_id))
    user = user_result.scalar_one_or_none()
    user_name = user.nickname if user else "用户"

    # 3. 获取或创建 Conversation
    conv = await _get_or_create_conversation(current_user_id, npc_id, db)
    thread_id = conv.thread_id

    # 4. 短期上下文（最近 WINDOW_SIZE 条）
    short_term_history = await _load_short_term_history(thread_id, db)

    # 5. 历史摘要（Friendship 上，窗口外的压缩版）
    history_summary = await npc_memory.load_summary(current_user_id, npc_id, db) or ""

    # 6. 检索长期记忆（Qdrant，user_id + npc_id 双重过滤）
    retrieved_memories = await npc_memory.retrieve_memories(
        user_id=str(current_user_id),
        npc_id=str(npc_id),
        query=body.message,
        top_k=5,
    )

    # 7. 路由到对应 agent 并调用（graph.invoke 是同步的，放线程池）
    from npc.agent_router import get_agent
    agent = get_agent(str(npc_id))
    state = {
        "user_id": str(current_user_id),
        "npc_id": str(npc_id),
        "user_name": user_name,
        "user_message": body.message,
        "history_summary": history_summary,
        "short_term_history": short_term_history,
        "retrieved_memories": retrieved_memories,
    }
    result = await asyncio.get_event_loop().run_in_executor(None, agent.invoke, state)

    # 8. 写入消息记录
    npc_msg = await _save_messages(
        thread_id=thread_id,
        user_id=current_user_id,
        npc_id=npc_id,
        user_content=body.message,
        npc_content=result["response_text"],
        conv=conv,
        db=db,
    )

    # 9. 后台：检查是否需要压缩历史 + 提取记忆写入 Qdrant
    background_tasks.add_task(
        npc_memory.compress_if_needed,
        thread_id=thread_id,
        user_id=current_user_id,
        npc_id=npc_id,
        db=db,
    )

    return ChatResponse(message_id=npc_msg.id, content=result["response_text"])
