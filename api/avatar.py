import httpx
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional

from config import settings

router = APIRouter()


@router.post("/create_by_video")
async def create_avatar_by_video(
    video: UploadFile = File(..., description="视频文件"),
    title: str = Form("未命名", description="数字人名称"),
    aigc_flag: int = Form(0, description="AIGC水印: 0-跟随设置, 1-开启, 2-关闭"),
):
    """
    通过上传视频创建数字人
    - 支持 mp4、mov 格式
    - 使用 h264 编码
    - 500MB 以内
    - 分辨率范围 360p ~ 4K
    - 时长范围 5秒 ~ 30分钟
    """
    async with httpx.AsyncClient(timeout=300.0) as client:
        files = {"file": (video.filename, await video.read(), video.content_type)}
        data = {"title": title, "aigc_flag": aigc_flag}

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/create_by_video",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            files=files,
            data=data,
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
        return result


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

    async with httpx.AsyncClient(timeout=60.0) as client:
        payload = {"title": title, "aigc_flag": aigc_flag}
        if video_url:
            payload["video_url"] = video_url
        if file_id:
            payload["file_id"] = file_id

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/create_by_video",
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


@router.post("/create_by_image")
async def create_avatar_by_image(
    image: UploadFile = File(..., description="图片文件"),
    title: str = Form("未命名", description="数字人名称"),
    model: int = Form(2, description="模型类型: 1-视频2.0, 2-视频2.1"),
    aigc_flag: int = Form(0, description="AIGC水印: 0-跟随设置, 1-开启, 2-关闭"),
):
    """
    通过上传图片创建数字人
    - 此接口会产生积分消耗
    """
    async with httpx.AsyncClient(timeout=300.0) as client:
        files = {"file": (image.filename, await image.read(), image.content_type)}
        data = {"title": title, "model": model, "aigc_flag": aigc_flag}

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/create_by_image",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            files=files,
            data=data,
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
        return result


@router.post("/create_by_image_url")
async def create_avatar_by_image_url(
    title: str = Form("未命名"),
    image_url: Optional[str] = Form(None),
    file_id: Optional[str] = Form(None),
    model: int = Form(2),
    aigc_flag: int = Form(0),
):
    """
    通过图片URL创建数字人
    - image_url 和 file_id 二选一必填
    """
    if not image_url and not file_id:
        raise HTTPException(status_code=400, detail="image_url 和 file_id 二选一必填")

    async with httpx.AsyncClient(timeout=60.0) as client:
        payload = {"title": title, "model": model, "aigc_flag": aigc_flag}
        if image_url:
            payload["image_url"] = image_url
        if file_id:
            payload["file_id"] = file_id

        response = await client.post(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/create_by_image",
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
async def list_avatars(
    page: int = 1,
    page_size: int = 10,
):
    """获取数字人列表"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/list",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"page": page, "page_size": page_size},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "获取失败"))
        return result


@router.get("/detail/{avatar_id}")
async def get_avatar_detail(avatar_id: str):
    """获取数字人详情"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/detail",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"avatar_id": avatar_id},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "获取失败"))
        return result


@router.delete("/{avatar_id}")
async def delete_avatar(avatar_id: str):
    """删除数字人"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.delete(
            f"{settings.HIFLY_BASE_URL}/api/v2/hifly/avatar/delete",
            headers={"Authorization": f"Bearer {settings.HIFLY_API_KEY}"},
            params={"avatar_id": avatar_id},
        )

        result = response.json()
        if result.get("code", 0) != 0:
            raise HTTPException(status_code=400, detail=result.get("message", "删除失败"))
        return result
