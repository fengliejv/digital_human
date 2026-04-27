import httpx
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional

from config import settings

router = APIRouter()


@router.post("/create")
async def create_voice(
    audio: UploadFile = File(..., description="音频文件"),
    title: str = Form("未命名", description="语音名称"),
):
    """
    通过上传音频创建语音克隆
    - 支持 mp3、wav、m4a 等格式
    - 音频时长建议 10秒 ~ 5分钟
    """
    async with httpx.AsyncClient(timeout=300.0) as client:
        files = {"file": (audio.filename, await audio.read(), audio.content_type)}
        data = {"title": title}

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/voice/create",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            files=files,
            data=data,
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
        return result


@router.post("/create_by_url")
async def create_voice_by_url(
    title: str = Form("未命名"),
    audio_url: Optional[str] = Form(None),
    file_id: Optional[str] = Form(None),
):
    """
    通过音频URL创建语音克隆
    - audio_url 和 file_id 二选一必填
    """
    if not audio_url and not file_id:
        raise HTTPException(status_code=400, detail="audio_url 和 file_id 二选一必填")

    async with httpx.AsyncClient(timeout=60.0) as client:
        payload = {"title": title}
        if audio_url:
            payload["audio_url"] = audio_url
        if file_id:
            payload["file_id"] = file_id

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/voice/create",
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


@router.get("/list")
async def list_voices(
    page: int = 1,
    page_size: int = 10,
):
    """获取语音列表"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/voice/list",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"page": page, "page_size": page_size},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "获取失败"))
        return result


@router.get("/detail/{voice_id}")
async def get_voice_detail(voice_id: str):
    """获取语音详情"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/voice/detail",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"voice_id": voice_id},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "获取失败"))
        return result


@router.delete("/{voice_id}")
async def delete_voice(voice_id: str):
    """删除语音"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.delete(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/voice/delete",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"voice_id": voice_id},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "删除失败"))
        return result
