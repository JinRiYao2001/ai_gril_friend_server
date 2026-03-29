"""v1 路由汇总"""
from fastapi import APIRouter

from app.api.v1 import affection, chat, health, user

router = APIRouter(prefix="/api/v1")
router.include_router(health.router, tags=["health"])
router.include_router(user.router, prefix="/users", tags=["users"])
router.include_router(affection.router, prefix="/affection", tags=["affection"])
router.include_router(chat.router, prefix="/chat", tags=["chat"])
