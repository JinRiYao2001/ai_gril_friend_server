import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.npc import NPC
from app.core.storage import public_url


async def get_npc(npc_id: uuid.UUID, db: AsyncSession) -> NPC:
    result = await db.execute(select(NPC).where(NPC.id == npc_id))
    npc = result.scalar_one_or_none()
    if not npc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NPC not found")
    return npc


async def search_npcs(query: str, db: AsyncSession) -> list[NPC]:
    result = await db.execute(
        select(NPC)
        .where(
            NPC.is_active == True,
            NPC.is_published == True,
            NPC.name.ilike(f"%{query}%"),
        )
        .limit(20)
    )
    return list(result.scalars().all())


def get_avatar_url(npc: NPC) -> Optional[str]:
    return public_url(npc.avatar_key) if npc.avatar_key else None
