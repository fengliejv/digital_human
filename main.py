import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api import avatar, voice, video
from config import settings
import db
import ui

os.makedirs(settings.STORAGE_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="数字人 Web",
    description="数字人 Web 与 API 服务",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(ui.router, tags=["Web"])
app.include_router(avatar.router, prefix="/api/v1/avatar", tags=["数字人克隆"])
app.include_router(voice.router, prefix="/api/v1/voice", tags=["语音克隆"])
app.include_router(video.router, prefix="/api/v1/video", tags=["数字人创作"])


@app.get("/health")
async def health():
    return {"status": "ok"}
