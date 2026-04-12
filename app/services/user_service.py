import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from fastapi import HTTPException, UploadFile, status
from app.models.user import User
from app.core.storage import upload_file, public_url
from app.schemas.user import UserUpdateRequest


async def get_user(user_id: uuid.UUID, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


async def update_user(user_id: uuid.UUID, req: UserUpdateRequest, db: AsyncSession) -> User:
    user = await get_user(user_id, db)
    if req.nickname is not None:
        user.nickname = req.nickname
    if req.bio is not None:
        user.bio = req.bio
    await db.commit()
    await db.refresh(user)
    return user


async def upload_avatar(user_id: uuid.UUID, file: UploadFile, db: AsyncSession) -> User:
    user = await get_user(user_id, db)
    data = await file.read()
    content_type = file.content_type or "image/jpeg"
    ext = (content_type.split("/")[-1]).split("+")[0]
    key = f"avatars/users/{user_id}.{ext}"
    await upload_file(key, data, content_type)
    user.avatar_key = key
    await db.commit()
    await db.refresh(user)
    return user


async def search_users(query: str, db: AsyncSession) -> list[User]:
    result = await db.execute(
        select(User)
        .where(
            User.is_active == True,
            or_(
                User.nickname.ilike(f"%{query}%"),
                User.email.ilike(f"%{query}%"),
            ),
        )
        .limit(20)
    )
    return list(result.scalars().all())


def get_avatar_url(user: User) -> Optional[str]:
    return public_url(user.avatar_key) if user.avatar_key else None
