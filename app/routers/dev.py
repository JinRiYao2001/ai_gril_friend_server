"""
Dev-only 路由，仅在 DEV_MODE=true 时挂载。
生产环境中此文件永远不会被 import，路由不存在。
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.schemas.auth import TokenResponse
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["dev"])


@router.get(
    "/dev-token",
    response_model=TokenResponse,
    summary="获取开发用 token（仅 DEV_MODE=true 可用）",
)
async def dev_token(db: AsyncSession = Depends(get_db)):
    """幂等接口：自动创建 dev 用户（若不存在），返回长期 JWT。"""
    user = await auth_service.get_or_create_dev_user(db)
    from app.core.security import create_access_token
    from datetime import timedelta

    token = create_access_token(str(user.id), expires_delta=timedelta(days=365))
    return TokenResponse(access_token=token)
