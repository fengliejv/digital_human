import json
import os
import sqlite3
import time
import uuid
from dataclasses import dataclass
from typing import Any, Optional

from config import settings


def _now_ts() -> int:
    return int(time.time())


def ensure_dirs() -> None:
    os.makedirs(settings.STORAGE_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(settings.SQLITE_PATH), exist_ok=True)


def connect() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(settings.SQLITE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_state (
              user_id TEXT PRIMARY KEY,
              created_at INTEGER NOT NULL,
              avatar_task_id TEXT,
              avatar_id TEXT,
              voice_task_id TEXT,
              voice_id TEXT,
              source_video_url TEXT,
              transcript_text TEXT,
              polished_text TEXT,
              final_text TEXT,
              video_task_id TEXT,
              local_video_path TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def ensure_user(user_id: str) -> None:
    conn = connect()
    try:
        row = conn.execute(
            "SELECT user_id FROM user_state WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if row:
            return
        conn.execute(
            "INSERT INTO user_state (user_id, created_at) VALUES (?, ?)",
            (user_id, _now_ts()),
        )
        conn.commit()
    finally:
        conn.close()


def new_user_id() -> str:
    return uuid.uuid4().hex


def get_state(user_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        row = conn.execute(
            "SELECT * FROM user_state WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return {}
        return dict(row)
    finally:
        conn.close()


def update_state(user_id: str, **fields: Any) -> None:
    if not fields:
        return
    keys = sorted(fields.keys())
    sets = ", ".join([f"{k} = ?" for k in keys])
    values = [fields[k] for k in keys]
    conn = connect()
    try:
        conn.execute(
            f"UPDATE user_state SET {sets} WHERE user_id = ?",
            (*values, user_id),
        )
        conn.commit()
    finally:
        conn.close()

