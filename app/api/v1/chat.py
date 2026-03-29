"""聊天接口。

POST /api/v1/chat

完整调用链：
  1. 准备上下文（DB：对话频道 + 好感度状态）
  2. 用户情绪检测（Phase 2: 返回 "neutral"）
  3. 调用 LangGraph agent
  4. 更新 NPC 情绪（Phase 2: no-op）
  5. 更新好感度（Phase 2: no-op）
  6. 持久化变更，返回响应
"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.npc.guyu.graph import agent_graph
from app.api.deps import get_dev_user_id, get_session
from app.engines.affection import update_affection
from app.engines.npc_mood import update_npc_mood
from app.engines.user_mood import detect_user_mood
from app.memory.summary import get_or_create_conversation
from app.models.affection import Affection
from app.npc.guyu.persona import NPC_ID
from app.schemas.chat import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)
router = APIRouter()


async def _get_or_init_affection(
    db: AsyncSession,
    user_id: str,
    npc_id: str,
) -> Affection:
    """读取好感度记录，不存在则以默认值创建（防止种子数据未运行时 500）。"""
    result = await db.execute(
        select(Affection).where(
            Affection.user_id == user_id,
            Affection.npc_id == npc_id,
        )
    )
    aff = result.scalar_one_or_none()
    if aff is None:
        aff = Affection(
            user_id=user_id,
            npc_id=npc_id,
            score=75.0,
            stage="close_friend",
            npc_mood="neutral",
        )
        db.add(aff)
        await db.flush()
    return aff


@router.post("", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    user_id: str = Depends(get_dev_user_id),
    db: AsyncSession = Depends(get_session),
) -> ChatResponse:
    """
    与顾鱼对话。

    完整 agent 调用链：
      场记 → 选景 → 导演 → 演员 → 制片 → 场务
    """
    # ── 1. 准备对话频道 + 好感度 ──────────────────────────────────────────
    conversation, affection = await _load_conversation_and_affection(
        db, user_id, NPC_ID
    )

    # ── 2. 检测用户情绪（Phase 2: 固定 neutral）────────────────────────
    user_mood = await detect_user_mood(body.message)

    # ── 3. 组装初始 state，调用 agent ──────────────────────────────────
    initial_state = {
        "user_id": user_id,
        "conversation_id": conversation.id,
        "user_message": body.message,
        "user_mood": user_mood,
        "npc_mood": affection.npc_mood,
        "affection_score": affection.score,
        "affection_stage": affection.stage,
        # 以下字段由各节点填充，初始给空值
        "working_memory": [],
        "conversation_summary": None,
        "user_memories": [],
        "npc_life_memories": [],
        "acting_instructions": "",
        "final_reply": "",
        "memory_candidates": [],
    }

    try:
        result_state = await agent_graph.ainvoke(initial_state)
    except Exception as e:
        logger.exception("agent 调用失败: %s", e)
        raise HTTPException(status_code=500, detail="Agent 内部错误，请稍后重试")

    final_reply: str = result_state["final_reply"]

    # ── 4. 更新 NPC 情绪（Phase 2: no-op，返回原值）──────────────────
    new_npc_mood = await update_npc_mood(
        user_message=body.message,
        npc_reply=final_reply,
        current_mood=affection.npc_mood,
        affection_stage=affection.stage,
    )

    # ── 5. 更新好感度（Phase 2: no-op，返回原值）─────────────────────
    new_score, new_stage = await update_affection(
        user_message=body.message,
        npc_reply=final_reply,
        current_score=affection.score,
        current_stage=affection.stage,
    )

    # ── 6. 持久化情绪 + 好感度变更（Phase 2 实际不变，写一次无害）──────
    if (
        new_npc_mood != affection.npc_mood
        or new_score != affection.score
        or new_stage != affection.stage
    ):
        affection.npc_mood = new_npc_mood
        affection.score = new_score
        affection.stage = new_stage
        # db.commit() 由 get_session 依赖在请求结束时自动触发

    return ChatResponse(
        reply=final_reply,
        npc_id=NPC_ID,
        conversation_id=conversation.id,
        npc_mood=new_npc_mood,
        affection_score=new_score,
        affection_stage=new_stage,
    )


async def _load_conversation_and_affection(
    db: AsyncSession,
    user_id: str,
    npc_id: str,
) -> tuple:
    """顺序获取对话频道和好感度记录（同一 session 不能并发操作）。"""
    conversation = await get_or_create_conversation(db, user_id, npc_id)
    affection = await _get_or_init_affection(db, user_id, npc_id)
    await db.flush()
    return conversation, affection
