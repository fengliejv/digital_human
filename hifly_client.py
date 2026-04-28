import os
from typing import Any, Optional

import httpx

from config import settings


class HiflyClient:
    def __init__(self) -> None:
        if not settings.HIFLY_API_KEY:
            raise RuntimeError("HIFLY_API_KEY 未配置")
        self._base_url = settings.HIFLY_BASE_URL.rstrip("/")
        self._headers = {"Authorization": f"Bearer {settings.HIFLY_API_KEY}"}

    async def create_upload_url(self, file_extension: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(
                f"{self._base_url}/api/v2/hifly/tool/create_upload_url",
                headers={**self._headers, "Content-Type": "application/json"},
                json={"file_extension": file_extension.lstrip(".")},
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "create_upload_url failed"))
            return data

    async def upload_file_binary(self, upload_url: str, content_type: str, data: bytes) -> None:
        async with httpx.AsyncClient(timeout=300.0) as client:
            res = await client.put(
                upload_url,
                headers={"Content-Type": content_type},
                content=data,
            )
            res.raise_for_status()

    async def avatar_create_by_video(
        self,
        *,
        title: str,
        file_id: Optional[str] = None,
        video_url: Optional[str] = None,
        aigc_flag: int = 0,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "aigc_flag": aigc_flag}
        if file_id:
            payload["file_id"] = file_id
        if video_url:
            payload["video_url"] = video_url
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(
                f"{self._base_url}/api/v2/hifly/avatar/create_by_video",
                headers={**self._headers, "Content-Type": "application/json"},
                json=payload,
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "avatar_create_by_video failed"))
            return data

    async def avatar_task(self, task_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.get(
                f"{self._base_url}/api/v2/hifly/avatar/task",
                headers=self._headers,
                params={"task_id": task_id},
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "avatar_task failed"))
            return data

    async def voice_create(
        self,
        *,
        title: str,
        voice_type: int = 8,
        file_id: Optional[str] = None,
        audio_url: Optional[str] = None,
        languages: Optional[str] = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "voice_type": voice_type}
        if file_id:
            payload["file_id"] = file_id
        if audio_url:
            payload["audio_url"] = audio_url
        if languages:
            payload["languages"] = languages
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(
                f"{self._base_url}/api/v2/hifly/voice/create",
                headers={**self._headers, "Content-Type": "application/json"},
                json=payload,
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "voice_create failed"))
            return data

    async def voice_task(self, task_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.get(
                f"{self._base_url}/api/v2/hifly/voice/task",
                headers=self._headers,
                params={"task_id": task_id},
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "voice_task failed"))
            return data

    async def video_create_by_tts(
        self,
        *,
        avatar: str,
        voice: str,
        text: str,
        title: str = "未命名",
        st_show: int = 1,
        aigc_flag: int = 0,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "avatar": avatar,
            "voice": voice,
            "text": text,
            "title": title,
            "st_show": st_show,
            "aigc_flag": aigc_flag,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(
                f"{self._base_url}/api/v2/hifly/video/create_by_tts",
                headers={**self._headers, "Content-Type": "application/json"},
                json=payload,
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "video_create_by_tts failed"))
            return data

    async def video_task(self, task_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.get(
                f"{self._base_url}/api/v2/hifly/video/task",
                headers=self._headers,
                params={"task_id": task_id},
            )
            data = res.json()
            if data.get("code", 0) != 0:
                raise RuntimeError(data.get("message", "video_task failed"))
            return data
