import uuid
from datetime import datetime
from pydantic import BaseModel
from app.schemas.npc import NpcResponse


class FriendshipResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    npc_id: uuid.UUID
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FriendResponse(BaseModel):
    friendship_id: uuid.UUID
    npc: NpcResponse
    created_at: datetime
