from __future__ import annotations
from fastapi import APIRouter, HTTPException
from backend.app.db import connect, get_json, init_db
from backend.app.models.schemas import AskRequest
from backend.app.pipeline import run_ask
from backend.app.services.audit import load_audit

router = APIRouter(tags=["ask"])

@router.post("/api/ask")
def ask(payload: AskRequest):
    with connect() as conn:
        init_db(conn)
        return run_ask(conn, payload).model_dump()

@router.get("/api/artifacts/{artifact_id}")
def get_artifact(artifact_id: str):
    with connect() as conn:
        init_db(conn)
        artifact = get_json(conn, "artifacts", artifact_id)
        if not artifact:
            raise HTTPException(status_code=404, detail="Artifact not found")
        return artifact

@router.get("/api/audit/{request_id}")
def get_audit(request_id: str):
    with connect() as conn:
        init_db(conn)
        return {"request_id": request_id, "audit_trace": load_audit(conn, request_id)}
