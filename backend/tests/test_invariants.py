import sqlite3
from backend.app.db import init_db
from backend.app.models.schemas import (ArtifactType, AskRequest, AwarenessState, CandidateClaim, Mode, SourceAtom, SourceClass, ConfidenceLedger, VerifiedClaimAtom, SupportLevel, VerificationStatus)
from backend.app.pipeline import run_ask
from backend.app.services.artifact_compiler import compile_artifact
from backend.app.services.claim_verifier import verify_claims
from backend.app.services.ingestion import ingest_bytes


def memory_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn


def rt(request_id="req_test", allowed=None, output=ArtifactType.PinnedAnswer):
    return AwarenessState(request_id=request_id, task_summary="test", criterion="source-bound", allowed_source_classes=allowed or [SourceClass.uploaded_doc], forbidden_moves=["invent facts"], required_pins=["SourcePin", "RelevancePin", "ScopePin"], output_type=output, abstain_conditions=["no source found"], risk_level="low").with_hash()


def test_raw_llm_output_is_never_returned_as_final_answer():
    conn = memory_conn()
    ingest_bytes(conn, "note.txt", b"Bergen case 13014 POA was resent through eCourts.")
    res = run_ask(conn, AskRequest(query="What about POA Bergen eCourts?", mode=Mode.personal_memory))
    raw_events = [e for e in res.audit_trace if e["event_type"] == "candidate_generator_raw_json_non_renderable"]
    assert raw_events
    assert res.artifact.body != str(raw_events[0]["payload"])
    assert "candidate_claims" not in res.artifact.body


def test_no_source_atom_means_no_artifact():
    conn = memory_conn()
    res = run_ask(conn, AskRequest(query="What do docs say?", mode=Mode.personal_memory))
    assert res.artifact.artifact_type == ArtifactType.NoArtifact
    assert not res.artifact.render_allowed


def test_candidate_without_source_cannot_be_verified():
    state = rt()
    verified, rejected = verify_claims([CandidateClaim(request_id="r", claim_text="Unsupported claim")], [], state)
    assert verified == []
    assert rejected[0].status == "unsupported"


def test_outside_source_class_is_rejected():
    state = rt(allowed=[SourceClass.court_email])
    atom = SourceAtom(document_id="d", chunk_id="c", text="The POA was resent through eCourts.", source_class=SourceClass.uploaded_doc, source_hash="h")
    claim = CandidateClaim(request_id="r", claim_text="The POA was resent through eCourts.", suggested_source_atom_ids=[atom.id])
    verified, rejected = verify_claims([claim], [atom], state)
    assert verified == []
    assert rejected[0].status == "outside_scope"


def test_render_false_yields_structured_noartifact_message():
    state = rt()
    ledger = ConfidenceLedger(request_id="r", rt_hash=state.rt_hash, source_coverage={}, unsupported_claim_count=0, verified_claim_count=0, contradiction_count=0, outside_scope_count=0, missing_evidence=["No SourceAtom was retrieved"], risk_flags=["missing_evidence"], render_allowed=False)
    artifact = compile_artifact("r", state, ledger, [], [], [])
    assert artifact.artifact_type == ArtifactType.NoArtifact
    assert artifact.body.startswith("No source-backed artifact could be compiled")


def test_current_time_query_uses_time_source_pin():
    conn = memory_conn()
    res = run_ask(conn, AskRequest(query="What time is it in San Francisco?", mode=Mode.current_fact))
    assert "TimeSourcePin" in res.rt.required_pins
    assert all(a.source_class == SourceClass.clock_api for a in res.source_atoms)
    assert res.artifact.artifact_type != ArtifactType.NoArtifact


def test_current_time_without_timesourcepin_cannot_render():
    state = rt(allowed=[SourceClass.clock_api])
    state.required_pins = ["RelevancePin"]
    ledger = ConfidenceLedger(request_id="r", rt_hash=state.rt_hash, source_coverage={}, unsupported_claim_count=0, verified_claim_count=1, contradiction_count=0, outside_scope_count=0, missing_evidence=["Missing required source class: clock_api."], risk_flags=["missing_evidence"], render_allowed=False)
    artifact = compile_artifact("r", state, ledger, [], [], [])
    assert artifact.artifact_type == ArtifactType.NoArtifact


def test_legal_draft_cannot_include_unsupported_claims():
    state = rt(allowed=[SourceClass.court_email], output=ArtifactType.PinnedLegalDraft)
    rejected = [CandidateClaim(request_id="r", claim_text="File this tomorrow", reason="no authorization", suggested_source_atom_ids=[])]
    ledger = ConfidenceLedger(request_id="r", rt_hash=state.rt_hash, source_coverage={}, unsupported_claim_count=1, verified_claim_count=0, contradiction_count=0, outside_scope_count=0, missing_evidence=[], risk_flags=["unsupported_claims_present"], render_allowed=False)
    artifact = compile_artifact("r", state, ledger, [], rejected, [])
    assert "File this tomorrow [claim:" not in artifact.body
    assert artifact.artifact_type == ArtifactType.NoArtifact


def test_rejected_claims_appear_with_reasons():
    conn = memory_conn()
    res = run_ask(conn, AskRequest(query="What do docs say?", mode=Mode.personal_memory))
    assert any("rejected" in e["event_type"] or e["event_type"] == "claim_verification_completed" for e in res.audit_trace)
    assert res.confidence_ledger.missing_evidence


def test_artifact_hash_changes_if_body_changes():
    a = compile_artifact("r", rt(), ConfidenceLedger(request_id="r", rt_hash=rt().rt_hash, source_coverage={}, unsupported_claim_count=0, verified_claim_count=0, contradiction_count=0, outside_scope_count=0, missing_evidence=[], risk_flags=[], render_allowed=False), [], [], [])
    b = a.model_copy(update={"body": a.body + " changed"}).with_hash()
    assert a.artifact_hash != b.artifact_hash


def test_rt_hash_attached_to_verified_claim_and_artifact():
    state = rt()
    atom = SourceAtom(document_id="d", chunk_id="c", text="The source says alpha beta gamma delta.", source_class=SourceClass.uploaded_doc, source_hash="h")
    vc = VerifiedClaimAtom(claim_text="The source says alpha beta gamma delta.", source_atom_ids=[atom.id], rt_hash=state.rt_hash, support_level=SupportLevel.direct, verification_status=VerificationStatus.verified).with_hash()
    ledger = ConfidenceLedger(request_id="r", rt_hash=state.rt_hash, source_coverage={}, unsupported_claim_count=0, verified_claim_count=1, contradiction_count=0, outside_scope_count=0, missing_evidence=[], risk_flags=[], render_allowed=True)
    artifact = compile_artifact("r", state, ledger, [vc], [], [atom])
    assert vc.rt_hash == state.rt_hash
    assert artifact.rt_hash == state.rt_hash
