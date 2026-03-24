import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_PATH = Path("app_state.db")


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS app_config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS run_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            query_text TEXT NOT NULL,
            transcript_json TEXT NOT NULL,
            final_answer TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stm_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            old_store_id TEXT,
            new_store_id TEXT,
            username TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS file_manifest (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            local_name TEXT NOT NULL,
            target_store TEXT NOT NULL,
            vector_store_id TEXT NOT NULL,
            openai_file_id TEXT NOT NULL,
            status TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def get_config(key: str, default: Optional[str] = None) -> Optional[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT value FROM app_config WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return row["value"] if row else default


def set_config(key: str, value: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO app_config(key, value, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET
          value = excluded.value,
          updated_at = excluded.updated_at
        """,
        (key, value, utcnow()),
    )
    conn.commit()
    conn.close()


def get_json_config(key: str, default: Any) -> Any:
    raw = get_config(key)
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def set_json_config(key: str, value: Any) -> None:
    set_config(key, json.dumps(value))


def add_user(username: str, password_hash: str) -> bool:
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users(username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, utcnow()),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_hash(username: str) -> Optional[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    return row["password_hash"] if row else None


def add_run_history(username: str, query_text: str, transcript: Dict[str, Any], final_answer: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO run_history(username, query_text, transcript_json, final_answer, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (username, query_text, json.dumps(transcript), final_answer, utcnow()),
    )
    conn.commit()
    conn.close()


def list_run_history(limit: int = 20) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM run_history ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def record_stm_reset(old_store_id: Optional[str], new_store_id: Optional[str], username: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO stm_resets(old_store_id, new_store_id, username, created_at) VALUES (?, ?, ?, ?)",
        (old_store_id, new_store_id, username, utcnow()),
    )
    conn.commit()
    conn.close()


def add_file_manifest(
    local_name: str,
    target_store: str,
    vector_store_id: str,
    openai_file_id: str,
    status: str,
    metadata: Dict[str, Any],
) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO file_manifest(local_name, target_store, vector_store_id, openai_file_id, status, metadata_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (local_name, target_store, vector_store_id, openai_file_id, status, json.dumps(metadata), utcnow()),
    )
    conn.commit()
    conn.close()
