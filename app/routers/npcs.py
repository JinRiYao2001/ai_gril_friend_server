import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user_id
from app.schemas.npc import NpcResponse
from app.services import npc_service

router = APIRouter(prefix="/npcs", tags=["npcs"])


@router.get("/search", response_model=list[NpcResponse])
async def search_npcs(
    q: str = Query(..., min_length=1),
    _: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    npcs = await npc_service.search_npcs(q, db)
    return [
        NpcResponse(
            id=npc.id,
            name=npc.name,
            avatar_url=npc_service.get_avatar_url(npc),
            bio=npc.bio,
            created_at=npc.created_at,
        )
        for npc in npcs
    ]


@router.get("/{npc_id}", response_model=NpcResponse)
async def get_npc(
    npc_id: uuid.UUID,
    _: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    npc = await npc_service.get_npc(npc_id, db)
    return NpcResponse(
        id=npc.id,
        name=npc.name,
        avatar_url=npc_service.get_avatar_url(npc),
        bio=npc.bio,
        created_at=npc.created_at,
    )
