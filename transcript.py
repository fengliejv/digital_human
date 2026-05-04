import asyncio
import os
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse

import httpx
from faster_whisper import WhisperModel
import yt_dlp

from config import settings


_URL_RE = re.compile(r"https?://[^\s`]+")


def _extract_url(raw: str) -> str:
    m = _URL_RE.search(raw)
    if not m:
        return ""
    url = m.group(0).strip().strip("，。；;,.!?)】》\"'")
    return url


def _is_douyin_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return "douyin.com" in host


def _download_with_ytdlp(url: str, dest_path: str) -> None:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        outtmpl = os.path.join(tmpdir, "video.%(ext)s")
        opts = {
            "outtmpl": outtmpl,
            "format": "mp4/bestvideo+bestaudio/best",
            "merge_output_format": "mp4",
            "quiet": True,
            "noprogress": True,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        cand = None
        for name in sorted(os.listdir(tmpdir)):
            p = os.path.join(tmpdir, name)
            if os.path.isfile(p) and name.lower().endswith((".mp4", ".mov", ".mkv", ".webm")):
                cand = p
                break
        if not cand:
            raise RuntimeError("下载视频失败")
        shutil.move(cand, dest_path)


async def download_video(url: str, dest_path: str) -> None:
    target_url = _extract_url(url) or url.strip()
    if not target_url:
        raise RuntimeError("未识别到有效链接")
    if _is_douyin_url(target_url):
        await asyncio.to_thread(_download_with_ytdlp, target_url, dest_path)
        return
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as client:
        async with client.stream("GET", target_url) as res:
            res.raise_for_status()
            with open(dest_path, "wb") as f:
                async for chunk in res.aiter_bytes():
                    f.write(chunk)


def extract_text_from_video(video_path: str) -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")

    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = os.path.join(tmpdir, "audio.wav")
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                video_path,
                "-ac",
                "1",
                "-ar",
                "16000",
                "-vn",
                wav_path,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )

        model = WhisperModel(settings.WHISPER_MODEL, device="cpu", compute_type="int8")
        segments, _info = model.transcribe(wav_path, language="zh")
        parts: list[str] = []
        for seg in segments:
            text = (seg.text or "").strip()
            if text:
                parts.append(text)
        return "\n".join(parts).strip()
