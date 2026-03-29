from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Affection(Base):
    """用户与NPC的关系状态表（无外键，应用层管理）"""

    __tablename__ = "affections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    npc_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # 好感度：0~100，初始值 30
    score: Mapped[float] = mapped_column(Float, nullable=False, default=30.0)

    # 关系阶段：stranger / acquaintance / friend / close_friend / lover
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="stranger")

    # NPC当前情绪：neutral / happy / sad / excited / angry / shy
    npc_mood: Mapped[str] = mapped_column(String(32), nullable=False, default="neutral")

    # 关系备注（给 LLM 参考用的简短摘要）
    relationship_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (Index("ix_affection_user_npc", "user_id", "npc_id", unique=True),)

    def __repr__(self) -> str:
        return f"<Affection user={self.user_id} npc={self.npc_id} score={self.score} stage={self.stage}>"
