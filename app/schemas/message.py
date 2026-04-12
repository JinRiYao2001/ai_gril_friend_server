import uuid
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class MessageResponse(BaseModel):
    id: uuid.UUID
    thread_id: str
    sender_id: Optional[uuid.UUID] = None
    sender_type: str
    content_type: str
    content: Optional[str] = None
    meta: Optional[dict] = None
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}
