import uuid
from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from app.schemas.message import MessageResponse


class ConversationTargetInfo(BaseModel):
    id: uuid.UUID
    name: str
    avatar_url: Optional[str] = None
    target_type: str  # user | npc


class ConversationResponse(BaseModel):
    id: uuid.UUID
    thread_id: str
    target: ConversationTargetInfo
    last_message: Optional[MessageResponse] = None
    unread_count: int
    last_message_at: Optional[datetime] = None
    created_at: datetime
