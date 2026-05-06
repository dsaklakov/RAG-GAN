from __future__ import annotations
from backend.app.models.schemas import ArtifactType, AwarenessState, CandidateClaim, ConfidenceLedger, PinnedOutputArtifact, SourceAtom, VerifiedClaimAtom

NO_ARTIFACT_BODY = "No source-backed artifact could be compiled."

def compile_artifact(request_id: str, rt: AwarenessState, ledger: ConfidenceLedger, verified: list[VerifiedClaimAtom], rejected: list[CandidateClaim], source_atoms: list[SourceAtom]) -> PinnedOutputArtifact:
    if not ledger.render_allowed or not verified:
        details = []
        if ledger.missing_evidence:
            details.append("Missing evidence: " + "; ".join(ledger.missing_evidence))
        if rejected:
            details.append("Rejected candidates: " + "; ".join(f"{c.claim_text} ({c.reason})" for c in rejected[:5]))
        body = NO_ARTIFACT_BODY + ("\n" + "\n".join(details) if details else "")
        return PinnedOutputArtifact(request_id=request_id, artifact_type=ArtifactType.NoArtifact, rt_hash=rt.rt_hash, body=body, included_claim_ids=[], rejected_claim_ids=[c.id for c in rejected], source_atom_ids=[], confidence_ledger_id=ledger.id, render_allowed=False).with_hash()
    atom_map = {a.id: a for a in source_atoms}
    bullets = []
    for vc in verified:
        source_refs = ", ".join(f"{atom_map[sid].document_filename or atom_map[sid].document_id}:{sid}" for sid in vc.source_atom_ids if sid in atom_map)
        bullets.append(f"- {vc.claim_text} [claim:{vc.id}; sources:{source_refs}]")
    body = "Pinned Output Artifact\n" + "\n".join(bullets)
    used_atoms = sorted({sid for vc in verified for sid in vc.source_atom_ids})
    return PinnedOutputArtifact(request_id=request_id, artifact_type=rt.output_type, rt_hash=rt.rt_hash, body=body, included_claim_ids=[v.id for v in verified], rejected_claim_ids=[c.id for c in rejected], source_atom_ids=used_atoms, confidence_ledger_id=ledger.id, render_allowed=True).with_hash()
