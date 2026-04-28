from typing import Any

import httpx

from config import settings


class DashScopeClient:
    def __init__(self) -> None:
        if not settings.DASHSCOPE_API_KEY:
            raise RuntimeError("DASHSCOPE_API_KEY 未配置")
        self._base_url = settings.DASHSCOPE_BASE_URL.rstrip("/")
        self._headers = {"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"}

    async def polish(self, text: str) -> str:
        payload: dict[str, Any] = {
            "model": settings.DASHSCOPE_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "你是专业中文编辑。请在不改变主题、不添加虚构事实的前提下，提升表达清晰度与流畅度，保持原意，输出改写后的文本即可。",
                },
                {"role": "user", "content": text},
            ],
            "temperature": 0.7,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(
                f"{self._base_url}/chat/completions",
                headers={**self._headers, "Content-Type": "application/json"},
                json=payload,
            )
            res.raise_for_status()
            data = res.json()
            return (data["choices"][0]["message"]["content"] or "").strip()
