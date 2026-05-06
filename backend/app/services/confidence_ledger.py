from __future__ import annotations
from backend.app.models.schemas import AwarenessState, CandidateClaim, CandidateStatus, ConfidenceLedger, SourceAtom, VerifiedClaimAtom


def build_ledger(request_id: str, rt: AwarenessState, source_atoms: list[SourceAtom], verified: list[VerifiedClaimAtom], rejected: list[CandidateClaim], required_source_missing: list[str] | None = None) -> ConfidenceLedger:
    required_source_missing = required_source_missing or []
    unsupported = sum(1 for c in rejected if c.status == CandidateStatus.unsupported)
    outside = sum(1 for c in rejected if c.status == CandidateStatus.outside_scope)
    contrad = sum(1 for c in rejected if c.status == CandidateStatus.contradicted)
    missing = []
    if not source_atoms:
        missing.append("No SourceAtom was retrieved inside the current AwarenessState source gate.")
    missing.extend(required_source_missing)
    risks = []
    if unsupported: risks.append("unsupported_claims_present")
    if outside: risks.append("outside_scope_claims_present")
    if contrad: risks.append("contradictions_present")
    if missing: risks.append("missing_evidence")
    pins_ok = bool(rt.required_pins) and "RelevancePin" in rt.required_pins
    render_allowed = pins_ok and bool(verified) and contrad == 0 and not required_source_missing
    return ConfidenceLedger(request_id=request_id, rt_hash=rt.rt_hash, source_coverage={"retrieved_atom_count": len(source_atoms), "source_classes": sorted({a.source_class.value for a in source_atoms}), "required_pins": rt.required_pins}, unsupported_claim_count=unsupported, verified_claim_count=len(verified), contradiction_count=contrad, outside_scope_count=outside, missing_evidence=missing, risk_flags=risks, render_allowed=render_allowed)
