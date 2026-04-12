import uuid
from typing import Optional
from datetime import datetime
from sqlalchemy import String, Text, DateTime, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from app.models.base import Base, TimestampMixin


class Friendship(Base, TimestampMixin):
    __tablename__ = "friendships"
    __table_args__ = (
        UniqueConstraint("user_id", "npc_id", name="uq_user_npc"),
        Index("ix_friendships_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    npc_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    # accepted | blocked (NPC-initiated pending 留给第二阶段)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="accepted")
    # 历史摘要：记录窗口外的对话压缩结果，每次压缩时更新
    history_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # 摘要覆盖到的最后一条消息时间，用来判断哪些消息还未被压缩
    summary_covers_through_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
