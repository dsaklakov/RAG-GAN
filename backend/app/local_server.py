from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from backend.app.db import connect, get_json, init_db, list_json
from backend.app.models.schemas import AskRequest
from backend.app.pipeline import run_ask
from backend.app.services.audit import load_audit
from backend.app.services.ingestion import ingest_bytes
from backend.app.static_demo import demo_html


def _json_bytes(payload: object) -> bytes:
    return json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")


def _parse_multipart(content_type: str, body: bytes) -> tuple[str, bytes, str | None]:
    marker = "boundary="
    if marker not in content_type:
        return "upload.txt", body, None
    boundary = ("--" + content_type.split(marker, 1)[1].split(";", 1)[0]).encode()
    filename = "upload.txt"
    source_class: str | None = None
    data = b""
    for part in body.split(boundary):
        part = part.strip(b"\r\n")
        if not part or part == b"--" or b"\r\n\r\n" not in part:
            continue
        raw_headers, payload = part.split(b"\r\n\r\n", 1)
        payload = payload.rstrip(b"\r\n-")
        headers = raw_headers.decode("utf-8", errors="replace")
        if 'name="source_class"' in headers:
            source_class = payload.decode("utf-8", errors="replace") or None
        if 'name="file"' in headers:
            if 'filename="' in headers:
                filename = headers.split('filename="', 1)[1].split('"', 1)[0] or filename
            data = payload
    return filename, data, source_class


class AwarenessHandler(BaseHTTPRequestHandler):
    server_version = "AwarenessRAGLocal/0.1"

    def _send(self, status: int, payload: object, content_type: str = "application/json") -> None:
        data = payload.encode("utf-8") if isinstance(payload, str) else _json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0") or "0")
        return self.rfile.read(length) if length else b""

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            with connect() as conn:
                init_db(conn)
                if path == "/":
                    self._send(200, demo_html(), "text/html")
                elif path == "/api/health":
                    self._send(200, {"status": "ok", "product": "Awareness RAG", "invariant": "Raw model output is non-renderable."})
                elif path == "/api/documents":
                    self._send(200, {"documents": list_json(conn, "documents")})
                elif path.startswith("/api/artifacts/"):
                    artifact = get_json(conn, "artifacts", path.rsplit("/", 1)[-1])
                    self._send(200 if artifact else 404, artifact or {"detail": "Artifact not found"})
                elif path.startswith("/api/audit/"):
                    request_id = path.rsplit("/", 1)[-1]
                    self._send(200, {"request_id": request_id, "audit_trace": load_audit(conn, request_id)})
                else:
                    self._send(404, {"detail": "Not found"})
        except Exception as exc:
            self._send(500, {"detail": str(exc)})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            body = self._read_body()
            with connect() as conn:
                init_db(conn)
                if path == "/api/ask":
                    payload = json.loads(body.decode("utf-8") or "{}")
                    self._send(200, run_ask(conn, AskRequest.model_validate(payload)).model_dump())
                elif path == "/api/documents/upload":
                    filename, data, source_class = _parse_multipart(self.headers.get("Content-Type", ""), body)
                    doc, atoms = ingest_bytes(conn, filename, data, source_class)
                    self._send(200, {"document": doc.model_dump(), "source_atoms": [a.model_dump() for a in atoms]})
                else:
                    self._send(404, {"detail": "Not found"})
        except Exception as exc:
            self._send(500, {"detail": str(exc)})


def serve(host: str = "0.0.0.0", port: int = 8000) -> None:
    init_db()
    server = ThreadingHTTPServer((host, port), AwarenessHandler)
    print(f"Awareness RAG demo running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    import os

    serve(port=int(os.getenv("PORT", "8000")))
