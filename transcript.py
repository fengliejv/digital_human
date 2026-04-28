import os
import shutil
import subprocess
import tempfile

import httpx
from faster_whisper import WhisperModel

from config import settings


async def download_video(url: str, dest_path: str) -> None:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as client:
        async with client.stream("GET", url) as res:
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
