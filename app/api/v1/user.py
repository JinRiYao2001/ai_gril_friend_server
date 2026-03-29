"""用户查询接口（开发期只读 dev_user）"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_dev_user_id, get_session
from app.models.user import User

router = APIRouter()


@router.get("/me")
async def get_me(
    user_id: str = Depends(get_dev_user_id),
    db: AsyncSession = Depends(get_session),
) -> dict:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在，请先运行种子数据")
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "created_at": user.created_at.isoformat(),
    }
