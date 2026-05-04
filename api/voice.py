from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional

from hifly_client import HiflyClient

router = APIRouter()


@router.post("/create")
async def create_voice(
    audio: UploadFile = File(..., description="音频文件"),
    title: str = Form("未命名", description="语音名称"),
    languages: Optional[str] = Form(None, description="语言代码，如 zh, en 等（可选）"),
):
    client = HiflyClient()
    try:
        content = await audio.read()
        ext = (audio.filename or "").rsplit(".", 1)[-1] if "." in (audio.filename or "") else "mp3"
        info = await client.create_upload_url(ext)
        await client.upload_file_binary(info["upload_url"], info["content_type"], content)
        return await client.voice_create(title=title, file_id=info["file_id"], languages=languages)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/create_by_url")
async def create_voice_by_url(
    title: str = Form("未命名"),
    audio_url: Optional[str] = Form(None),
    file_id: Optional[str] = Form(None),
    languages: Optional[str] = Form(None),
):
    """
    通过音频URL创建语音克隆
    - audio_url 和 file_id 二选一必填
    """
    if not audio_url and not file_id:
        raise HTTPException(status_code=400, detail="audio_url 和 file_id 二选一必填")

    client = HiflyClient()
    try:
        return await client.voice_create(title=title, file_id=file_id, audio_url=audio_url, languages=languages)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/task/{task_id}")
async def get_voice_task(task_id: str):
    client = HiflyClient()
    try:
        return await client.voice_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
