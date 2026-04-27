import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import avatar, voice, video
from config import settings

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="数字人创作平台 API",
    description="基于飞影数字人API的后端服务，支持数字人克隆、语音克隆和视频创作",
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

app.include_router(avatar.router, prefix="/api/v1/avatar", tags=["数字人克隆"])
app.include_router(voice.router, prefix="/api/v1/voice", tags=["语音克隆"])
app.include_router(video.router, prefix="/api/v1/video", tags=["数字人创作"])


@app.get("/")
async def root():
    return {"message": "数字人创作平台 API", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok"}
