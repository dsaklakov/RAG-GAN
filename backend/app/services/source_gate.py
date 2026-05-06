from __future__ import annotations
from backend.app.models.schemas import AccessStatus, AwarenessState, Document

BLOCKED = {AccessStatus.restricted, AccessStatus.unknown}

def allowed_documents(rt: AwarenessState, docs: list[Document]) -> list[Document]:
    out = []
    allowed_ids = set(rt.allowed_documents)
    for doc in docs:
        if allowed_ids and doc.id not in allowed_ids:
            continue
        if doc.source_class not in rt.allowed_source_classes:
            continue
        if doc.access_status in BLOCKED:
            continue
        out.append(doc)
    return out
