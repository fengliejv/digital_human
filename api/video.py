import httpx
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
from pydantic import BaseModel

from config import settings

router = APIRouter()


class VideoCreateRequest(BaseModel):
    avatar_id: str
    voice_id: str
    text: str
    title: str = "未命名"
    speed: float = 1.0
    pitch: float = 1.0
    background_music_id: Optional[str] = None
    background_music_volume: float = 0.3
    width: int = 1080
    height: int = 1920


@router.post("/create")
async def create_video(request: VideoCreateRequest):
    """
    创建数字人视频
    - avatar_id: 数字人ID
    - voice_id: 语音ID
    - text: 要合成的文本
    - speed: 语速 (0.5-2.0)
    - pitch: 音调 (0.5-2.0)
    """
    async with httpx.AsyncClient(timeout=60.0) as client:
        payload: dict = {
            "avatar_id": request.avatar_id,
            "voice_id": request.voice_id,
            "text": request.text,
            "title": request.title,
            "speed": request.speed,
            "pitch": request.pitch,
            "width": request.width,
            "height": request.height,
        }

        if request.background_music_id:
            payload["background_music_id"] = request.background_music_id
            payload["background_music_volume"] = request.background_music_volume

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/video/create",
            headers={
                "Authorization": f"Bearer {settings.HIFLY_API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
        return result


@router.post("/create_by_audio")
async def create_video_by_audio(
    avatar_id: str = Form(...),
    audio: UploadFile = File(...),
    title: str = Form("未命名"),
    background_music_id: Optional[str] = Form(None),
    background_music_volume: float = Form(0.3),
    width: int = Form(1080),
    height: int = Form(1920),
):
    """
    通过上传音频创建数字人视频
    - avatar_id: 数字人ID
    - audio: 音频文件
    """
    async with httpx.AsyncClient(timeout=300.0) as client:
        files = {"audio": (audio.filename, await audio.read(), audio.content_type)}
        data: dict = {
            "avatar_id": avatar_id,
            "title": title,
            "width": width,
            "height": height,
        }

        if background_music_id:
            data["background_music_id"] = background_music_id
            data["background_music_volume"] = background_music_volume

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/video/create_by_audio",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            files=files,
            data=data,
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
        return result


@router.get("/list")
async def list_videos(
    page: int = 1,
    page_size: int = 10,
):
    """获取视频列表"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/video/list",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"page": page, "page_size": page_size},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "获取失败"))
        return result


@router.get("/detail/{video_id}")
async def get_video_detail(video_id: str):
    """获取视频详情"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/video/detail",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"video_id": video_id},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "获取失败"))
        return result


@router.delete("/{video_id}")
async def delete_video(video_id: str):
    """删除视频"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.delete(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/video/delete",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"video_id": video_id},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "删除失败"))
        return result
