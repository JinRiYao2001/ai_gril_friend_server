import uuid
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user_id
from app.schemas.user import UserResponse, UserUpdateRequest
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserResponse)
async def update_me(
    req: UserUpdateRequest,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    user = await user_service.update_user(current_user_id, req, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        nickname=user.nickname,
        avatar_url=user_service.get_avatar_url(user),
        bio=user.bio,
        created_at=user.created_at,
    )


@router.post("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    user = await user_service.upload_avatar(current_user_id, file, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        nickname=user.nickname,
        avatar_url=user_service.get_avatar_url(user),
        bio=user.bio,
        created_at=user.created_at,
    )
