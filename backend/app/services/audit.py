from __future__ import annotations
from typing import Any
from backend.app.models.schemas import now_iso
import json, sqlite3

class AuditTrail:
    def __init__(self, conn: sqlite3.Connection | None = None):
        self.conn = conn
        self.events: list[dict[str, Any]] = []

    def add(self, request_id: str, event_type: str, payload: dict[str, Any]) -> None:
        event = {"request_id": request_id, "event_type": event_type, "payload": payload, "created_at": now_iso()}
        self.events.append(event)
        if self.conn:
            self.conn.execute("insert into audit_events(request_id,event_type,payload,created_at) values(?,?,?,?)", (request_id, event_type, json.dumps(payload), event["created_at"]))
            self.conn.commit()

    def list(self, request_id: str | None = None) -> list[dict[str, Any]]:
        if request_id is None:
            return self.events
        return [e for e in self.events if e["request_id"] == request_id]

def load_audit(conn: sqlite3.Connection, request_id: str) -> list[dict[str, Any]]:
    rows = conn.execute("select request_id,event_type,payload,created_at from audit_events where request_id=? order by id", (request_id,)).fetchall()
    return [{"request_id": r["request_id"], "event_type": r["event_type"], "payload": json.loads(r["payload"]), "created_at": r["created_at"]} for r in rows]
