from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.db import init_db
from backend.app.routes.ask import router as ask_router
from backend.app.routes.documents import router as documents_router
from backend.app.static_demo import demo_page

app = FastAPI(title="Awareness RAG API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(documents_router)
app.include_router(ask_router)

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def root_demo():
    return demo_page()

@app.get("/api/health")
def health():
    return {"status": "ok", "product": "Awareness RAG", "invariant": "Raw model output is non-renderable."}
