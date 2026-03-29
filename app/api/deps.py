"""FastAPI 依赖项"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db():
        yield session


def get_dev_user_id() -> str:
    """开发期直接返回 dev_user，跳过认证"""
    return settings.dev_user_id
