"""
开发环境 seed 脚本：确保 dev 用户存在并打印可用 token。

用法：
    python -m seeds.dev
"""
import asyncio

from app.database import AsyncSessionLocal
from app.services.auth_service import get_or_create_dev_user
from app.core.security import create_access_token
from datetime import timedelta


async def main() -> None:
    async with AsyncSessionLocal() as db:
        user = await get_or_create_dev_user(db)
        token = create_access_token(str(user.id), expires_delta=timedelta(days=365))

    print(f"Dev user  : {user.username} (id={user.id})")
    print(f"Bearer    : {token}")
    print()
    print("使用方式：")
    print(f'  curl -H "Authorization: Bearer {token}" http://localhost:8000/...')


if __name__ == "__main__":
    asyncio.run(main())
