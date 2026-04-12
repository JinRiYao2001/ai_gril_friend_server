import uuid
from typing import Annotated
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user_id
from app.schemas.user import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from app.services import auth_service, user_service
from app.core.security import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_scheme = HTTPBearer()


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    user = await auth_service.register(req, db)
    token, _ = create_access_token(str(user.id))
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    token = await auth_service.login(req, db)
    return TokenResponse(access_token=token)


@router.post("/logout")
async def logout(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
):
    await auth_service.logout(credentials.credentials)
    return {"message": "Logged out"}


@router.get("/me", response_model=UserResponse)
async def me(
    current_user_id: Annotated[uuid.UUID, Depends(get_current_user_id)],
    db: AsyncSession = Depends(get_db),
):
    user = await user_service.get_user(current_user_id, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        nickname=user.nickname,
        avatar_url=user_service.get_avatar_url(user),
        bio=user.bio,
        created_at=user.created_at,
    )
