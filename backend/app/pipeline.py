from __future__ import annotations
import sqlite3
from backend.app.db import list_json, put_json
from backend.app.models.schemas import AskRequest, AskResponse, Document, Mode, SourceAtom, UserRequest
from backend.app.services.audit import AuditTrail
from backend.app.services.candidate_generator import generate_candidates
from backend.app.services.claim_verifier import verify_claims
from backend.app.services.confidence_ledger import build_ledger
from backend.app.services.artifact_compiler import compile_artifact
from backend.app.services.llm_provider import get_provider
from backend.app.services.retrieval import retrieve
from backend.app.services.rt_builder import build_rt
from backend.app.services.source_gate import allowed_documents
from backend.app.services.time_source import time_atom_for_query


def run_ask(conn: sqlite3.Connection, payload: AskRequest) -> AskResponse:
    docs = [Document.model_validate(d) for d in list_json(conn, "documents")]
    atoms = [SourceAtom.model_validate(a) for a in list_json(conn, "source_atoms")]
    selected = payload.selected_document_ids
    user_req = UserRequest(raw_text=payload.query, mode=payload.mode, attachments=selected, requested_output_type=None or "PinnedAnswer")
    audit = AuditTrail(conn)
    put_json(conn, "requests", user_req.id, user_req.model_dump())
    audit.add(user_req.id, "user_request_saved", user_req.model_dump())
    rt = build_rt(user_req, [d.id for d in docs])
    audit.add(user_req.id, "awareness_state_created", rt.model_dump())
    provider = get_provider()
    required_missing: list[str] = []
    if payload.mode == Mode.current_fact:
        atom = time_atom_for_query(payload.query)
        source_atoms = [atom] if atom else []
        if not atom:
            required_missing.append("Missing required source class: clock_api.")
        trace = [{"source_atom_id": atom.id, "source": "clock_api"}] if atom else []
    else:
        gated_docs = allowed_documents(rt, docs)
        audit.add(user_req.id, "source_gate_applied", {"allowed_document_ids": [d.id for d in gated_docs], "allowed_source_classes": [s.value for s in rt.allowed_source_classes]})
        source_atoms, trace = retrieve(payload.query, rt, gated_docs, atoms, provider)
    audit.add(user_req.id, "retrieval_trace", {"trace": trace, "source_atom_ids": [a.id for a in source_atoms]})
    candidates = generate_candidates(user_req, rt, source_atoms, provider, audit)
    verified, rejected = verify_claims(candidates, source_atoms, rt)
    audit.add(user_req.id, "claim_verification_completed", {"verified_claim_ids": [v.id for v in verified], "rejected_claims": [r.model_dump() for r in rejected]})
    ledger = build_ledger(user_req.id, rt, source_atoms, verified, rejected, required_missing)
    audit.add(user_req.id, "confidence_ledger_created", ledger.model_dump())
    artifact = compile_artifact(user_req.id, rt, ledger, verified, rejected, source_atoms)
    audit.add(user_req.id, "artifact_compiled", artifact.model_dump())
    put_json(conn, "artifacts", artifact.id, artifact.model_dump(), extra={"request_id": user_req.id})
    return AskResponse(request_id=user_req.id, rt=rt, artifact=artifact, confidence_ledger=ledger, verified_claims=verified, rejected_claims=rejected, source_atoms=source_atoms, audit_trace=audit.list(user_req.id))
