from __future__ import annotations
from fastapi import APIRouter, File, Form, UploadFile
from backend.app.db import connect, init_db, list_json
from backend.app.services.ingestion import ingest_bytes

router = APIRouter(prefix="/api/documents", tags=["documents"])

@router.get("")
def list_documents():
    with connect() as conn:
        init_db(conn)
        return {"documents": list_json(conn, "documents")}

@router.post("/upload")
async def upload_document(file: UploadFile = File(...), source_class: str | None = Form(None)):
    data = await file.read()
    with connect() as conn:
        init_db(conn)
        doc, atoms = ingest_bytes(conn, file.filename or "upload.txt", data, source_class)
        return {"document": doc.model_dump(), "source_atoms": [a.model_dump() for a in atoms]}
