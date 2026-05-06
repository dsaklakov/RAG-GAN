from __future__ import annotations

import json, os, sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB = "sqlite:///./backend/data/awareness.db"


def db_path() -> str:
    url = os.getenv("DATABASE_URL", DEFAULT_DB)
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "", 1)
    return url


def connect(path: str | None = None) -> sqlite3.Connection:
    path = path or db_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection | None = None) -> None:
    own = conn is None
    conn = conn or connect()
    conn.executescript(
        """
        create table if not exists documents (
          id text primary key, payload text not null, uploaded_at text not null
        );
        create table if not exists source_atoms (
          id text primary key, document_id text not null, payload text not null, created_at text not null
        );
        create table if not exists requests (id text primary key, payload text not null, created_at text not null);
        create table if not exists artifacts (id text primary key, request_id text not null, payload text not null, created_at text not null);
        create table if not exists audit_events (id integer primary key autoincrement, request_id text not null, event_type text not null, payload text not null, created_at text not null);
        """
    )
    conn.commit()
    if own:
        conn.close()


def put_json(conn: sqlite3.Connection, table: str, id_: str, payload: dict[str, Any], time_field: str = "created_at", extra: dict[str, Any] | None = None) -> None:
    extra = extra or {}
    created = payload.get(time_field) or payload.get("created_at") or payload.get("uploaded_at")
    if table == "documents":
        conn.execute("insert or replace into documents(id,payload,uploaded_at) values(?,?,?)", (id_, json.dumps(payload), created))
    elif table == "source_atoms":
        conn.execute("insert or replace into source_atoms(id,document_id,payload,created_at) values(?,?,?,?)", (id_, extra["document_id"], json.dumps(payload), created))
    elif table == "requests":
        conn.execute("insert or replace into requests(id,payload,created_at) values(?,?,?)", (id_, json.dumps(payload), created))
    elif table == "artifacts":
        conn.execute("insert or replace into artifacts(id,request_id,payload,created_at) values(?,?,?,?)", (id_, extra["request_id"], json.dumps(payload), created))
    else:
        raise ValueError(table)
    conn.commit()


def list_json(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    return [json.loads(r["payload"]) for r in conn.execute(f"select payload from {table} order by rowid desc")]


def get_json(conn: sqlite3.Connection, table: str, id_: str) -> dict[str, Any] | None:
    row = conn.execute(f"select payload from {table} where id=?", (id_,)).fetchone()
    return json.loads(row["payload"]) if row else None
