from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


# ---------------------------------------------------------------------------
# 公开接口
# ---------------------------------------------------------------------------


async def register(db: AsyncSession, body: RegisterRequest) -> TokenResponse:
    await _check_username_available(db, body.username)
    user = await _create_user(db, body)
    await _post_register(user)
    return _build_token_response(user)


async def login(db: AsyncSession, body: LoginRequest) -> TokenResponse:
    user = await _authenticate(db, body.username, body.password)
    return _build_token_response(user)


async def get_or_create_dev_user(db: AsyncSession) -> User:
    """仅 DEV_MODE=true 时使用，幂等地返回 dev 用户。"""
    result = await db.execute(select(User).where(User.username == "dev"))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            username="dev",
            hashed_password=hash_password("devpassword123"),
            display_name="Dev User",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


# ---------------------------------------------------------------------------
# 内部实现
# ---------------------------------------------------------------------------


async def _check_username_available(db: AsyncSession, username: str) -> None:
    result = await db.execute(select(User).where(User.username == username))
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "Username already taken", "code": "USERNAME_TAKEN"},
        )


async def _create_user(db: AsyncSession, body: RegisterRequest) -> User:
    user = User(
        username=body.username,
        hashed_password=hash_password(body.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def _post_register(user: User) -> None:
    """注册后置 hook。
    当前为 no-op；接入邮箱验证时在此发送验证邮件，
    并将 User.is_verified 默认值改为 False。
    """
    pass


async def _authenticate(db: AsyncSession, username: str, password: str) -> User:
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Invalid credentials", "code": "INVALID_CREDENTIALS"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": "Account is inactive", "code": "ACCOUNT_INACTIVE"},
        )
    return user


def _build_token_response(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(str(user.id)))
