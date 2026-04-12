from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, users, friends, conversations, npcs
from app.routers import chat

app = FastAPI(title="AI Girlfriend Server", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(friends.router, prefix="/api/v1")
app.include_router(conversations.router, prefix="/api/v1")
app.include_router(npcs.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
