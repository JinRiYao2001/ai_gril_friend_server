from fastapi import FastAPI

from app.config import settings
from app.routers import auth

app = FastAPI(title="AI GirlFriend Server", version="0.1.0")

app.include_router(auth.router)

if settings.dev_mode:
    from app.routers import dev

    app.include_router(dev.router)
