import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.friendship import Friendship
from app.models.npc import NPC
from app.models.conversation import Conversation
from app.core.utils import make_thread_id


async def add_npc(user_id: uuid.UUID, npc_id: uuid.UUID, db: AsyncSession) -> Friendship:
    # Verify NPC exists and is published
    result = await db.execute(
        select(NPC).where(NPC.id == npc_id, NPC.is_active == True, NPC.is_published == True)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NPC not found")

    # Check if already added
    result = await db.execute(
        select(Friendship).where(Friendship.user_id == user_id, Friendship.npc_id == npc_id)
    )
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="NPC already added")

    friendship = Friendship(user_id=user_id, npc_id=npc_id, status="accepted")
    db.add(friendship)
    await db.flush()

    # Create conversation entry
    thread_id = make_thread_id(user_id, npc_id, "npc")
    conv = Conversation(
        user_id=user_id,
        target_id=npc_id,
        target_type="npc",
        thread_id=thread_id,
    )
    db.add(conv)

    await db.commit()
    await db.refresh(friendship)
    return friendship


async def get_npc_friends(user_id: uuid.UUID, db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Friendship).where(
            Friendship.user_id == user_id,
            Friendship.status == "accepted",
        )
    )
    friendships = result.scalars().all()

    friends = []
    for f in friendships:
        npc_result = await db.execute(select(NPC).where(NPC.id == f.npc_id))
        npc = npc_result.scalar_one_or_none()
        if npc:
            friends.append({"friendship": f, "npc": npc})
    return friends
