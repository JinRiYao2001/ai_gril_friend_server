"""好感度查询接口"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_dev_user_id, get_session
from app.models.affection import Affection
from app.npc.guyu.persona import NPC_ID

router = APIRouter()


@router.get("/{npc_id}")
async def get_affection(
    npc_id: str,
    user_id: str = Depends(get_dev_user_id),
    db: AsyncSession = Depends(get_session),
) -> dict:
    result = await db.execute(
        select(Affection).where(
            Affection.user_id == user_id,
            Affection.npc_id == npc_id,
        )
    )
    aff = result.scalar_one_or_none()
    if aff is None:
        raise HTTPException(status_code=404, detail="关系记录不存在")
    return {
        "user_id": aff.user_id,
        "npc_id": aff.npc_id,
        "score": aff.score,
        "stage": aff.stage,
        "npc_mood": aff.npc_mood,
        "relationship_summary": aff.relationship_summary,
        "updated_at": aff.updated_at.isoformat(),
    }
