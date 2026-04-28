import os
from typing import Any, Optional

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

import db
from config import settings
from dashscope_client import DashScopeClient
from hifly_client import HiflyClient
from transcript import download_video, extract_text_from_video


router = APIRouter()
templates = Jinja2Templates(directory="templates")


def _user_storage_dir(user_id: str) -> str:
    return os.path.join(settings.STORAGE_DIR, "users", user_id)


def _ensure_user(request: Request, response: Response) -> str:
    user_id = request.cookies.get("dh_user_id")
    if not user_id:
        user_id = db.new_user_id()
        response.set_cookie("dh_user_id", user_id, httponly=True, samesite="lax")
    db.ensure_user(user_id)
    return user_id


@router.get("/", response_class=HTMLResponse)
async def index(request: Request, response: Response):
    user_id = _ensure_user(request, response)
    return templates.TemplateResponse("index.html", {"request": request, "user_id": user_id})


@router.get("/api/web/state")
async def state(request: Request, response: Response):
    user_id = _ensure_user(request, response)
    return db.get_state(user_id)


@router.post("/api/web/avatar/upload")
async def upload_avatar_video(
    request: Request,
    response: Response,
    video: UploadFile = File(...),
    title: str = Form("未命名"),
    aigc_flag: int = Form(0),
):
    user_id = _ensure_user(request, response)
    content = await video.read()
    ext = os.path.splitext(video.filename or "")[1].lstrip(".") or "mp4"
    client = HiflyClient()
    try:
        info = await client.create_upload_url(ext)
        await client.upload_file_binary(info["upload_url"], info["content_type"], content)
        created = await client.avatar_create_by_video(title=title, file_id=info["file_id"], aigc_flag=aigc_flag)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user_id, avatar_task_id=created["task_id"])
    return created


@router.get("/api/web/avatar/task/{task_id}")
async def avatar_task(request: Request, response: Response, task_id: str):
    user_id = _ensure_user(request, response)
    client = HiflyClient()
    try:
        data = await client.avatar_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    if data.get("status") == 3 and data.get("avatar"):
        db.update_state(user_id, avatar_id=data["avatar"], avatar_task_id=task_id)
    return data


@router.post("/api/web/voice/upload")
async def upload_voice_audio(
    request: Request,
    response: Response,
    audio: UploadFile = File(...),
    title: str = Form("未命名"),
    languages: Optional[str] = Form(None),
):
    user_id = _ensure_user(request, response)
    content = await audio.read()
    ext = os.path.splitext(audio.filename or "")[1].lstrip(".") or "mp3"
    client = HiflyClient()
    try:
        info = await client.create_upload_url(ext)
        await client.upload_file_binary(info["upload_url"], info["content_type"], content)
        created = await client.voice_create(title=title, file_id=info["file_id"], languages=languages)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user_id, voice_task_id=created["task_id"])
    return created


@router.get("/api/web/voice/task/{task_id}")
async def voice_task(request: Request, response: Response, task_id: str):
    user_id = _ensure_user(request, response)
    client = HiflyClient()
    try:
        data = await client.voice_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    if data.get("status") == 3 and data.get("voice"):
        db.update_state(user_id, voice_id=data["voice"], voice_task_id=task_id)
    return data


@router.post("/api/web/transcript")
async def transcript_from_url(request: Request, response: Response, payload: dict[str, Any]):
    user_id = _ensure_user(request, response)
    url = (payload.get("video_url") or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="video_url required")

    user_dir = _user_storage_dir(user_id)
    os.makedirs(user_dir, exist_ok=True)
    video_path = os.path.join(user_dir, "source.mp4")
    try:
        await download_video(url, video_path)
        text = extract_text_from_video(video_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user_id, source_video_url=url, transcript_text=text, final_text=text)
    return {"text": text}


@router.post("/api/web/polish")
async def polish_text(request: Request, response: Response, payload: dict[str, Any]):
    user_id = _ensure_user(request, response)
    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text required")

    client = DashScopeClient()
    try:
        polished = await client.polish(text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user_id, polished_text=polished)
    return {"text": polished}


@router.post("/api/web/video/create")
async def create_video(request: Request, response: Response, payload: dict[str, Any]):
    user_id = _ensure_user(request, response)
    state = db.get_state(user_id)
    avatar_id = state.get("avatar_id")
    voice_id = state.get("voice_id")
    if not avatar_id or not voice_id:
        raise HTTPException(status_code=400, detail="avatar_id and voice_id required")

    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text required")

    title = (payload.get("title") or "未命名").strip()[:20] or "未命名"
    db.update_state(user_id, final_text=text)

    client = HiflyClient()
    try:
        created = await client.video_create_by_tts(avatar=avatar_id, voice=voice_id, text=text, title=title)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user_id, video_task_id=created["task_id"])
    return created


@router.get("/api/web/video/task/{task_id}")
async def video_task(request: Request, response: Response, task_id: str):
    user_id = _ensure_user(request, response)
    client = HiflyClient()
    try:
        data = await client.video_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    if data.get("status") == 3:
        remote_url = data.get("video_Url") or data.get("video_url") or data.get("videoUrl")
        if remote_url:
            user_dir = _user_storage_dir(user_id)
            os.makedirs(user_dir, exist_ok=True)
            local_path = os.path.join(user_dir, "result.mp4")
            try:
                async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as http:
                    async with http.stream("GET", remote_url) as res:
                        res.raise_for_status()
                        with open(local_path, "wb") as f:
                            async for chunk in res.aiter_bytes():
                                f.write(chunk)
                db.update_state(user_id, local_video_path=local_path, video_task_id=task_id)
            except Exception:
                pass
    return data


@router.get("/download/video")
async def download_created_video(request: Request, response: Response):
    user_id = _ensure_user(request, response)
    state = db.get_state(user_id)
    path = state.get("local_video_path")
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="video not ready")
    return FileResponse(path, media_type="video/mp4", filename="digital_human.mp4")

