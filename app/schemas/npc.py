import uuid
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class NpcResponse(BaseModel):
    id: uuid.UUID
    name: str
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
