import os
import base64
import hashlib
import secrets
import sqlite3
import time
import uuid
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
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
              id TEXT PRIMARY KEY,
              username TEXT NOT NULL UNIQUE,
              password_salt TEXT NOT NULL,
              password_hash TEXT NOT NULL,
              created_at INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
              session_id TEXT PRIMARY KEY,
              user_id TEXT NOT NULL,
              created_at INTEGER NOT NULL,
              expires_at INTEGER NOT NULL,
              FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS video_records (
              id TEXT PRIMARY KEY,
              user_id TEXT NOT NULL,
              created_at INTEGER NOT NULL,
              title TEXT,
              avatar_id TEXT,
              voice_id TEXT,
              text TEXT,
              task_id TEXT,
              status INTEGER NOT NULL,
              remote_url TEXT,
              local_path TEXT,
              FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_video_records_user ON video_records(user_id, created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_video_records_task ON video_records(task_id)")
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


def _hash_password(password: str, salt_b64: str) -> str:
    salt = base64.b64decode(salt_b64.encode("utf-8"))
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return base64.b64encode(dk).decode("utf-8")


def create_user(username: str, password: str) -> str:
    user_id = new_user_id()
    salt = secrets.token_bytes(16)
    salt_b64 = base64.b64encode(salt).decode("utf-8")
    pwd_hash = _hash_password(password, salt_b64)
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO users (id, username, password_salt, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, salt_b64, pwd_hash, _now_ts()),
        )
        conn.commit()
    finally:
        conn.close()
    ensure_user(user_id)
    return user_id


def get_user_by_username(username: str) -> Optional[dict[str, Any]]:
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_user_by_id(user_id: str) -> Optional[dict[str, Any]]:
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def verify_login(username: str, password: str) -> Optional[str]:
    user = get_user_by_username(username)
    if not user:
        return None
    expected = user["password_hash"]
    actual = _hash_password(password, user["password_salt"])
    if secrets.compare_digest(expected, actual):
        return user["id"]
    return None


def create_session(user_id: str, ttl_seconds: int = 7 * 24 * 3600) -> str:
    session_id = secrets.token_urlsafe(32)
    now = _now_ts()
    expires_at = now + ttl_seconds
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO sessions (session_id, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (session_id, user_id, now, expires_at),
        )
        conn.commit()
    finally:
        conn.close()
    return session_id


def delete_session(session_id: str) -> None:
    conn = connect()
    try:
        conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        conn.commit()
    finally:
        conn.close()


def get_user_by_session(session_id: str) -> Optional[dict[str, Any]]:
    now = _now_ts()
    conn = connect()
    try:
        row = conn.execute(
            """
            SELECT u.* FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.session_id = ? AND s.expires_at > ?
            """,
            (session_id, now),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def insert_video_record(
    *,
    user_id: str,
    title: str,
    avatar_id: str,
    voice_id: str,
    text: str,
    task_id: str,
    status: int = 1,
) -> str:
    rec_id = uuid.uuid4().hex
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO video_records
            (id, user_id, created_at, title, avatar_id, voice_id, text, task_id, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (rec_id, user_id, _now_ts(), title, avatar_id, voice_id, text, task_id, status),
        )
        conn.commit()
    finally:
        conn.close()
    return rec_id


def update_video_record_by_task(task_id: str, **fields: Any) -> None:
    if not fields:
        return
    keys = sorted(fields.keys())
    sets = ", ".join([f"{k} = ?" for k in keys])
    values = [fields[k] for k in keys]
    conn = connect()
    try:
        conn.execute(
            f"UPDATE video_records SET {sets} WHERE task_id = ?",
            (*values, task_id),
        )
        conn.commit()
    finally:
        conn.close()


def list_video_records(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM video_records WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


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
