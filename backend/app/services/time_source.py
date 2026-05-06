from __future__ import annotations
from datetime import datetime
from zoneinfo import ZoneInfo
from backend.app.models.schemas import SourceAtom, SourceClass, stable_hash


def time_atom_for_query(query: str) -> SourceAtom | None:
    zone = "America/Los_Angeles" if "san francisco" in query.lower() or "california" in query.lower() else "UTC"
    try:
        now = datetime.now(ZoneInfo(zone))
    except Exception:
        return None
    text = f"The deterministic clock source reports {now.strftime('%Y-%m-%d %H:%M:%S %Z')} for {zone}."
    return SourceAtom(document_id="clock_api", chunk_id="clock_api:now", text=text, source_class=SourceClass.clock_api, source_hash=stable_hash({"zone": zone, "minute": now.strftime('%Y-%m-%d %H:%M')}), document_filename="clock_api")
