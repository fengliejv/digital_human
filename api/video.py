from fastapi import APIRouter, HTTPException
from typing import Any, Optional
from pydantic import BaseModel

from hifly_client import HiflyClient

router = APIRouter()


class VideoCreateByTTSRequest(BaseModel):
    avatar: str
    voice: str
    text: str
    title: str = "未命名"
    st_show: int = 1
    aigc_flag: int = 0


@router.post("/create_by_tts")
async def create_video_by_tts(request: VideoCreateByTTSRequest) -> dict[str, Any]:
    client = HiflyClient()
    try:
        return await client.video_create_by_tts(
            avatar=request.avatar,
            voice=request.voice,
            text=request.text,
            title=request.title,
            st_show=request.st_show,
            aigc_flag=request.aigc_flag,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/task/{task_id}")
async def get_video_task(task_id: str) -> dict[str, Any]:
    client = HiflyClient()
    try:
        return await client.video_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
