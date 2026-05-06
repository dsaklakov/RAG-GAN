from __future__ import annotations
import hashlib, mimetypes, re, sqlite3
from pathlib import Path
from backend.app.db import put_json
from backend.app.models.schemas import AccessStatus, Document, SourceAtom, SourceClass, stable_hash


def infer_source_class(filename: str, requested: str | None = None) -> SourceClass:
    if requested:
        return SourceClass(requested)
    lower = filename.lower()
    if "court" in lower and "email" in lower: return SourceClass.court_email
    if "filing" in lower: return SourceClass.court_filing
    if "settlement" in lower: return SourceClass.settlement_document
    if "poa" in lower or "power" in lower: return SourceClass.poa
    if "payment" in lower or "bank" in lower: return SourceClass.payment_record
    if lower.endswith(".pdf"): return SourceClass.uploaded_pdf
    if lower.endswith((".png", ".jpg", ".jpeg")): return SourceClass.uploaded_image
    return SourceClass.uploaded_doc


def extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", ".csv", ".json", ""}:
        return data.decode("utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            import io
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return data.decode("utf-8", errors="replace")
    if suffix == ".docx":
        try:
            import docx
            import io
            doc = docx.Document(io.BytesIO(data))
            return "\n".join(p.text for p in doc.paragraphs)
        except Exception:
            return data.decode("utf-8", errors="replace")
    return data.decode("utf-8", errors="replace")


def chunk_text(text: str, max_chars: int = 900) -> list[tuple[str, int, int]]:
    lines = text.splitlines() or [text]
    chunks, buf, start = [], [], 1
    for idx, line in enumerate(lines, start=1):
        if sum(len(x) for x in buf) + len(line) > max_chars and buf:
            chunks.append(("\n".join(buf).strip(), start, idx - 1)); buf=[]; start=idx
        if line.strip(): buf.append(line)
    if buf: chunks.append(("\n".join(buf).strip(), start, start + len(buf) - 1))
    if not chunks and text.strip(): chunks.append((text.strip()[:max_chars], 1, 1))
    return chunks


def ingest_bytes(conn: sqlite3.Connection, filename: str, data: bytes, source_class: str | None = None, user_id: str = "local-user") -> tuple[Document, list[SourceAtom]]:
    text = extract_text(filename, data)
    sha = hashlib.sha256(data).hexdigest()
    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    doc = Document(filename=filename, mime_type=mime, source_class=infer_source_class(filename, source_class), access_status=AccessStatus.uploaded_by_user, sha256=sha, text=text, metadata={"bytes": len(data)}, user_id=user_id)
    put_json(conn, "documents", doc.id, doc.model_dump(), time_field="uploaded_at")
    atoms: list[SourceAtom] = []
    for i, (chunk, line_start, line_end) in enumerate(chunk_text(text), start=1):
        atom_hash = stable_hash({"document_id": doc.id, "chunk": chunk, "i": i})
        atom = SourceAtom(document_id=doc.id, chunk_id=f"{doc.id}:{i}", text=chunk, line_start=line_start, line_end=line_end, source_class=doc.source_class, source_hash=atom_hash, document_filename=filename)
        atoms.append(atom)
        put_json(conn, "source_atoms", atom.id, atom.model_dump(), extra={"document_id": doc.id})
    return doc, atoms
