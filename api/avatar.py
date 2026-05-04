from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional

from hifly_client import HiflyClient

router = APIRouter()


@router.post("/create_by_video")
async def create_avatar_by_video(
    video: UploadFile = File(..., description="视频文件"),
    title: str = Form("未命名", description="数字人名称"),
    aigc_flag: int = Form(0, description="AIGC水印: 0-跟随设置, 1-开启, 2-关闭"),
):
    client = HiflyClient()
    try:
        content = await video.read()
        ext = (video.filename or "").rsplit(".", 1)[-1] if "." in (video.filename or "") else "mp4"
        info = await client.create_upload_url(ext)
        await client.upload_file_binary(info["upload_url"], info["content_type"], content)
        result = await client.avatar_create_by_video(title=title, file_id=info["file_id"], aigc_flag=aigc_flag)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/create_by_video_url")
async def create_avatar_by_video_url(
    title: str = Form("未命名"),
    video_url: Optional[str] = Form(None),
    file_id: Optional[str] = Form(None),
    aigc_flag: int = Form(0),
):
    """
    通过视频URL创建数字人
    - video_url 和 file_id 二选一必填
    """
    if not video_url and not file_id:
        raise HTTPException(status_code=400, detail="video_url 和 file_id 二选一必填")

    client = HiflyClient()
    try:
        return await client.avatar_create_by_video(
            title=title,
            file_id=file_id,
            video_url=video_url,
            aigc_flag=aigc_flag,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/task/{task_id}")
async def get_avatar_task(task_id: str):
    client = HiflyClient()
    try:
        return await client.avatar_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
