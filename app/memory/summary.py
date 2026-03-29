"""Short-term Memory —— PostgreSQL 实现。

职责：
  1. get_or_create_conversation  查询或创建 user-npc 对话频道
  2. get_conversation_summary    读取对话摘要
  3. update_conversation_summary 更新对话摘要
  4. save_chat_message           持久化单条消息到 chat_messages
  5. get_recent_messages         从 PG 读取最近 N 条消息（兜底，Redis 不可用时用）

摘要更新策略（由 agent save_context 节点驱动）：
  每 SUMMARY_UPDATE_INTERVAL 轮对话触发一次，调用 LLM 压缩历史。
  Phase 2 先实现基础 CRUD，LLM 摘要压缩在 Step 3 的 save_context 节点中完成。
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import ChatMessage, Conversation

# 每隔多少轮触发一次摘要压缩（1轮 = user + assistant 各1条）
SUMMARY_UPDATE_INTERVAL = 40


async def get_or_create_conversation(
    db: AsyncSession,
    user_id: str,
    npc_id: str,
) -> Conversation:
    """
    按 (user_id, npc_id) 查找对话频道，不存在则创建。

    每对 user-npc 唯一一条频道，类似微信聊天窗口。
    """
    result = await db.execute(
        select(Conversation).where(
            Conversation.user_id == user_id,
            Conversation.npc_id == npc_id,
        )
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        conv = Conversation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            npc_id=npc_id,
            summary=None,
        )
        db.add(conv)
        await db.flush()  # 获取 id，不提交事务
    return conv


async def get_conversation_summary(
    db: AsyncSession,
    conversation_id: str,
) -> str | None:
    """读取对话摘要字段。"""
    result = await db.execute(
        select(Conversation.summary).where(Conversation.id == conversation_id)
    )
    return result.scalar_one_or_none()


async def update_conversation_summary(
    db: AsyncSession,
    conversation_id: str,
    summary: str,
) -> None:
    """覆盖更新对话摘要。"""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = result.scalar_one_or_none()
    if conv:
        conv.summary = summary


async def save_chat_message(
    db: AsyncSession,
    conversation_id: str,
    role: str,
    content: str,
    meta: str | None = None,
) -> ChatMessage:
    """
    持久化一条消息到 chat_messages 表。

    Args:
        db:              数据库 session
        conversation_id: 对话 ID
        role:            "user" 或 "assistant"
        content:         消息内容
        meta:            可选 JSON 字符串，存情绪/好感度变化等元数据

    Returns:
        已添加到 session 的 ChatMessage 对象（未提交）
    """
    msg = ChatMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        meta=meta,
    )
    db.add(msg)
    return msg


async def count_messages(
    db: AsyncSession,
    conversation_id: str,
) -> int:
    """统计某对话的消息总数，用于判断是否触发摘要压缩。"""
    result = await db.execute(
        select(func.count()).where(ChatMessage.conversation_id == conversation_id)
    )
    return result.scalar_one()


async def get_recent_messages(
    db: AsyncSession,
    conversation_id: str,
    limit: int = 20,
) -> list[ChatMessage]:
    """
    从 PG 读取最近 N 条消息（按时间升序）。
    正常情况下用 Redis working memory；此函数作为兜底备用。
    """
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    )
    msgs = result.scalars().all()
    return list(reversed(msgs))  # 返回升序
