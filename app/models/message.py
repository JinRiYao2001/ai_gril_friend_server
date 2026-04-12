import uuid
from typing import Optional
from sqlalchemy import String, Text, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from app.models.base import Base, TimestampMixin


class Message(Base, TimestampMixin):
    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_thread_id", "thread_id"),
        Index("ix_messages_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # Shared thread key — same for both parties in a user-user conversation
    thread_id: Mapped[str] = mapped_column(String(200), nullable=False)
    # None for system-generated messages
    sender_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    # user | npc | system
    sender_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # text | image | audio | system
    content_type: Mapped[str] = mapped_column(String(20), nullable=False, default="text")
    # Text content, or S3 key for image/audio
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Extensible: {filename, duration, width, height, friendship_id, event, ...}
    meta: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
