"""麦达琳聊天验证接口。

POST /api/v1/chat/madalyn

轻量验证接口，不依赖 DB/记忆系统（madalyn 的记忆系统尚未实现），
直接调用 graph 验证对话流程：entry → intent → memory_retriever → evaluator → persona → response → updater
"""

import logging
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.npc.madalyn.graph import agent_graph

logger = logging.getLogger(__name__)
router = APIRouter()


class MadalynChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="用户发送的消息")
    heart_level: int = Field(default=5, ge=0, le=10, description="当前心动值 (0-10)")
    secret_revealed: bool = Field(default=False, description="是否已揭露魅魔身份")
    mood: str = Field(default="strict", description="当前情绪状态")


class MadalynChatResponse(BaseModel):
    reply: str = Field(..., description="麦达琳的回复")
    intent: str = Field(..., description="本轮识别的用户意图")
    heart_level: int = Field(..., description="当前心动值")
    mood: str = Field(..., description="当前情绪状态")
    secret_revealed: bool = Field(..., description="是否已揭露魅魔身份")


@router.post("", response_model=MadalynChatResponse)
async def chat_madalyn(body: MadalynChatRequest) -> MadalynChatResponse:
    """
    与麦达琳对话（验证接口）。

    直接调用 madalyn graph，跳过 DB 和记忆系统（尚未实现）。
    """
    initial_state = {
        "user_message": body.message,
        "current_heart_level": body.heart_level,
        "mood": body.mood,
        "shared_memories": [],
        "secret_revealed": body.secret_revealed,
        "last_interaction": datetime.now(),
        "intent": "",
        "retrieved_memories": [],
        "system_prompt": "",
        "response_text": "",
        "conversation_history": [],
    }

    result_state = await agent_graph.ainvoke(initial_state)

    return MadalynChatResponse(
        reply=result_state["response_text"],
        intent=result_state["intent"],
        heart_level=result_state["current_heart_level"],
        mood=result_state["mood"],
        secret_revealed=result_state["secret_revealed"],
    )
