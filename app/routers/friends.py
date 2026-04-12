import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user_id
from app.schemas.friendship import FriendshipResponse, FriendResponse
from app.schemas.npc import NpcResponse
from app.services import friend_service, npc_service

router = APIRouter(prefix="/friends", tags=["friends"])


@router.post("/{npc_id}", response_model=FriendshipResponse, status_code=201)
async def add_npc(
    npc_id: uuid.UUID,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    friendship = await friend_service.add_npc(current_user_id, npc_id, db)
    return FriendshipResponse.model_validate(friendship)


@router.get("", response_model=list[FriendResponse])
async def get_friends(
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    friends_data = await friend_service.get_npc_friends(current_user_id, db)
    return [
        FriendResponse(
            friendship_id=d["friendship"].id,
            npc=NpcResponse(
                id=d["npc"].id,
                name=d["npc"].name,
                avatar_url=npc_service.get_avatar_url(d["npc"]),
                bio=d["npc"].bio,
                created_at=d["npc"].created_at,
            ),
            created_at=d["friendship"].created_at,
        )
        for d in friends_data
    ]
