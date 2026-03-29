"""聊天接口的请求/响应 schema。"""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="用户发送的消息")


class ChatResponse(BaseModel):
    reply: str = Field(..., description="顾鱼的回复")
    npc_id: str = Field(..., description="NPC 标识")
    conversation_id: str = Field(..., description="对话频道 ID")
    npc_mood: str = Field(..., description="本轮对话结束后顾鱼的情绪状态")
    affection_score: float = Field(..., description="当前好感度数值")
    affection_stage: str = Field(..., description="当前好感度阶段")
