from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router
from app.memory.long_term import ensure_collections


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── 启动时 ──────────────────────────────────
    await ensure_collections()
    yield
    # ── 关闭时（暂无需要清理的资源）────────────────


app = FastAPI(
    title="AI Girlfriend Server",
    description="AI女友养成社交App后端",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root() -> dict:
    return {"message": "AI Girlfriend Server is running"}
