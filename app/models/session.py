import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Conversation(Base):
    """用户与NPC之间的永久聊天频道（一对一，唯一）

    类似微信的聊天窗口：两人之间只有一条消息流，永远往里追加。
    summary 是对历史消息的摘要，用于 short-term memory。
    """

    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    npc_id: Mapped[str] = mapped_column(String(64), nullable=False)

    # 历史对话摘要，供 LLM 做 short-term memory 参考
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        # 每对 user-npc 只有一条聊天频道
        Index("ix_conversation_user_npc", "user_id", "npc_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<Conversation id={self.id} user={self.user_id} npc={self.npc_id}>"


class ChatMessage(Base):
    """聊天消息，属于某条对话频道，只增不减"""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # role: user / assistant
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # 附加元数据（情绪、好感度变化量等），JSON 字符串
    meta: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_message_conv_time", "conversation_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<ChatMessage id={self.id} role={self.role} conv={self.conversation_id}>"
