import os
from typing import Any, Optional

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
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


def _get_current_user(request: Request) -> Optional[dict[str, Any]]:
    session_id = request.cookies.get("dh_session")
    if not session_id:
        return None
    return db.get_user_by_session(session_id)


def _require_user_api(request: Request) -> dict[str, Any]:
    user = _get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="not authenticated")
    db.ensure_user(user["id"])
    return user

def _set_session_cookie(response: Response, session_id: str) -> None:
    response.set_cookie("dh_session", session_id, httponly=True, samesite="lax", max_age=7 * 24 * 3600)


@router.get("/", response_class=HTMLResponse)
async def index(request: Request, response: Response):
    user = _get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    db.ensure_user(user["id"])
    return templates.TemplateResponse("index.html", {"request": request, "username": user["username"]})


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    user = _get_current_user(request)
    if user:
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/login")
async def login_action(response: Response, username: str = Form(...), password: str = Form(...)):
    user_id = db.verify_login(username.strip(), password)
    if not user_id:
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    session_id = db.create_session(user_id)
    redirect = RedirectResponse(url="/", status_code=303)
    _set_session_cookie(redirect, session_id)
    return redirect


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    user = _get_current_user(request)
    if user:
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse("register.html", {"request": request})


@router.post("/register")
async def register_action(response: Response, username: str = Form(...), password: str = Form(...)):
    username = username.strip()
    if not username or len(username) > 32:
        raise HTTPException(status_code=400, detail="用户名不合法")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="密码至少 6 位")
    if db.get_user_by_username(username):
        raise HTTPException(status_code=400, detail="用户名已存在")
    user_id = db.create_user(username, password)
    session_id = db.create_session(user_id)
    redirect = RedirectResponse(url="/", status_code=303)
    _set_session_cookie(redirect, session_id)
    return redirect


@router.post("/logout")
async def logout_action(request: Request, response: Response):
    session_id = request.cookies.get("dh_session")
    if session_id:
        db.delete_session(session_id)
    response.delete_cookie("dh_session")
    return {"ok": True}


@router.get("/api/web/state")
async def state(request: Request, response: Response):
    user = _require_user_api(request)
    return db.get_state(user["id"])


@router.post("/api/web/avatar/upload")
async def upload_avatar_video(
    request: Request,
    response: Response,
    video: UploadFile = File(...),
    title: str = Form("未命名"),
    aigc_flag: int = Form(0),
):
    user = _require_user_api(request)
    content = await video.read()
    ext = os.path.splitext(video.filename or "")[1].lstrip(".") or "mp4"
    client = HiflyClient()
    try:
        info = await client.create_upload_url(ext)
        await client.upload_file_binary(info["upload_url"], info["content_type"], content)
        created = await client.avatar_create_by_video(title=title, file_id=info["file_id"], aigc_flag=aigc_flag)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user["id"], avatar_task_id=created["task_id"])
    return created


@router.get("/api/web/avatar/task/{task_id}")
async def avatar_task(request: Request, response: Response, task_id: str):
    user = _require_user_api(request)
    client = HiflyClient()
    try:
        data = await client.avatar_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    if data.get("status") == 3 and data.get("avatar"):
        db.update_state(user["id"], avatar_id=data["avatar"], avatar_task_id=task_id)
    return data


@router.post("/api/web/voice/upload")
async def upload_voice_audio(
    request: Request,
    response: Response,
    audio: UploadFile = File(...),
    title: str = Form("未命名"),
    languages: Optional[str] = Form(None),
):
    user = _require_user_api(request)
    content = await audio.read()
    ext = os.path.splitext(audio.filename or "")[1].lstrip(".") or "mp3"
    client = HiflyClient()
    try:
        info = await client.create_upload_url(ext)
        await client.upload_file_binary(info["upload_url"], info["content_type"], content)
        created = await client.voice_create(title=title, file_id=info["file_id"], languages=languages)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user["id"], voice_task_id=created["task_id"])
    return created


@router.get("/api/web/voice/task/{task_id}")
async def voice_task(request: Request, response: Response, task_id: str):
    user = _require_user_api(request)
    client = HiflyClient()
    try:
        data = await client.voice_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    if data.get("status") == 3 and data.get("voice"):
        db.update_state(user["id"], voice_id=data["voice"], voice_task_id=task_id)
    return data


@router.post("/api/web/transcript")
async def transcript_from_url(request: Request, response: Response, payload: dict[str, Any]):
    user = _require_user_api(request)
    url = (payload.get("video_url") or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="video_url required")

    user_dir = _user_storage_dir(user["id"])
    os.makedirs(user_dir, exist_ok=True)
    video_path = os.path.join(user_dir, "source.mp4")
    try:
        await download_video(url, video_path)
        text = extract_text_from_video(video_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user["id"], source_video_url=url, transcript_text=text, final_text=text)
    return {"text": text}


@router.post("/api/web/polish")
async def polish_text(request: Request, response: Response, payload: dict[str, Any]):
    user = _require_user_api(request)
    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text required")

    client = DashScopeClient()
    try:
        polished = await client.polish(text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user["id"], polished_text=polished)
    return {"text": polished}


@router.post("/api/web/video/create")
async def create_video(request: Request, response: Response, payload: dict[str, Any]):
    user = _require_user_api(request)
    state = db.get_state(user["id"])
    avatar_id = state.get("avatar_id")
    voice_id = state.get("voice_id")
    if not avatar_id or not voice_id:
        raise HTTPException(status_code=400, detail="avatar_id and voice_id required")

    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text required")

    title = (payload.get("title") or "未命名").strip()[:20] or "未命名"
    db.update_state(user["id"], final_text=text)

    client = HiflyClient()
    try:
        created = await client.video_create_by_tts(avatar=avatar_id, voice=voice_id, text=text, title=title)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.update_state(user["id"], video_task_id=created["task_id"])
    db.insert_video_record(
        user_id=user["id"],
        title=title,
        avatar_id=avatar_id,
        voice_id=voice_id,
        text=text,
        task_id=created["task_id"],
        status=1,
    )
    return created


@router.get("/api/web/video/task/{task_id}")
async def video_task(request: Request, response: Response, task_id: str):
    user = _require_user_api(request)
    client = HiflyClient()
    try:
        data = await client.video_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    status = data.get("status")
    if status in (3, 4):
        db.update_video_record_by_task(task_id, status=int(status))

    if data.get("status") == 3:
        remote_url = data.get("video_Url") or data.get("video_url") or data.get("videoUrl")
        if remote_url:
            user_dir = _user_storage_dir(user["id"])
            os.makedirs(user_dir, exist_ok=True)
            local_path = os.path.join(user_dir, "result.mp4")
            try:
                async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as http:
                    async with http.stream("GET", remote_url) as res:
                        res.raise_for_status()
                        with open(local_path, "wb") as f:
                            async for chunk in res.aiter_bytes():
                                f.write(chunk)
                db.update_state(user["id"], local_video_path=local_path, video_task_id=task_id)
                db.update_video_record_by_task(task_id, remote_url=remote_url, local_path=local_path, status=3)
            except Exception:
                pass
    return data


@router.get("/api/web/videos")
async def list_videos(request: Request):
    user = _require_user_api(request)
    return {"items": db.list_video_records(user["id"], limit=20)}


@router.get("/download/video")
async def download_created_video(request: Request, response: Response):
    user = _require_user_api(request)
    state = db.get_state(user["id"])
    path = state.get("local_video_path")
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="video not ready")
    return FileResponse(path, media_type="video/mp4", filename="digital_human.mp4")
