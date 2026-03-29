"""开发期种子数据：dev_user + 与顾鱼的初始关系。

Phase 2 初始状态：
  - 好感度 75，阶段 close_friend（拉满好感度，跳过好感度引擎，专注 Agent 核心）
  - NPC 情绪 neutral
"""
import asyncio

from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.affection import Affection
from app.models.user import User
from app.npc.guyu.persona import NPC_ID

# Phase 2: 固定为 close_friend，好感度引擎留到 Phase 3
INITIAL_AFFECTION_SCORE = 75.0
INITIAL_AFFECTION_STAGE = "close_friend"


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        # 1. dev_user
        result = await session.execute(select(User).where(User.id == settings.dev_user_id))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                id=settings.dev_user_id,
                username="dev_user",
                display_name="开发者",
            )
            session.add(user)
            print(f"[seed] 创建 dev_user: {settings.dev_user_id}")
        else:
            print("[seed] dev_user 已存在，跳过")

        # 2. 顾鱼初始好感度记录
        result = await session.execute(
            select(Affection).where(
                Affection.user_id == settings.dev_user_id,
                Affection.npc_id == NPC_ID,
            )
        )
        affection = result.scalar_one_or_none()
        if affection is None:
            affection = Affection(
                user_id=settings.dev_user_id,
                npc_id=NPC_ID,
                score=INITIAL_AFFECTION_SCORE,
                stage=INITIAL_AFFECTION_STAGE,
                npc_mood="neutral",
                relationship_summary=(
                    "两个人已经认识一段时间了，关系不错但还没到最亲密的阶段。"
                    "顾鱼对这个人有些了解，偶尔会主动聊几句。"
                ),
            )
            session.add(affection)
            print(
                f"[seed] 创建顾鱼好感度记录: user={settings.dev_user_id} "
                f"npc={NPC_ID} score={INITIAL_AFFECTION_SCORE} stage={INITIAL_AFFECTION_STAGE}"
            )
        else:
            print("[seed] 顾鱼好感度记录已存在，跳过")

        await session.commit()
        print("[seed] 完成")


if __name__ == "__main__":
    asyncio.run(seed())
