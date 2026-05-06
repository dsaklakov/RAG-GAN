from __future__ import annotations
import re
from backend.app.models.schemas import AwarenessState, CandidateClaim, CandidateStatus, SourceAtom, SupportLevel, VerifiedClaimAtom, VerificationStatus


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[\w']+", text.lower()) if len(t) > 3}

def verify_claims(candidates: list[CandidateClaim], atoms: list[SourceAtom], rt: AwarenessState) -> tuple[list[VerifiedClaimAtom], list[CandidateClaim]]:
    atom_map = {a.id: a for a in atoms}
    verified: list[VerifiedClaimAtom] = []
    rejected: list[CandidateClaim] = []
    forbidden_terms = [move.lower() for move in rt.forbidden_moves]
    for c in candidates:
        if not c.suggested_source_atom_ids:
            rejected.append(c.model_copy(update={"status": CandidateStatus.unsupported, "reason": "Candidate has no source_atom_id and cannot become a VerifiedClaimAtom."}))
            continue
        linked = [atom_map[sid] for sid in c.suggested_source_atom_ids if sid in atom_map]
        if not linked:
            rejected.append(c.model_copy(update={"status": CandidateStatus.unsupported, "reason": "Suggested source atoms were not retrieved under the current rt."}))
            continue
        bad = [a.id for a in linked if a.source_class not in rt.allowed_source_classes]
        if bad:
            rejected.append(c.model_copy(update={"status": CandidateStatus.outside_scope, "reason": f"Source class outside rt.allowed_source_classes for atoms: {bad}"}))
            continue
        if any(term.replace("invent ", "") in c.claim_text.lower() for term in forbidden_terms):
            rejected.append(c.model_copy(update={"status": CandidateStatus.outside_scope, "reason": "Claim appears to violate forbidden_moves."}))
            continue
        claim_tokens = tokens(c.claim_text)
        support_tokens = set().union(*(tokens(a.text) for a in linked)) if linked else set()
        overlap = len(claim_tokens & support_tokens) / max(len(claim_tokens), 1)
        if overlap < 0.35:
            rejected.append(c.model_copy(update={"status": CandidateStatus.unsupported, "reason": f"Insufficient lexical source support ({overlap:.2f})."}))
            continue
        level = SupportLevel.direct if overlap >= 0.6 else SupportLevel.indirect
        verified.append(VerifiedClaimAtom(claim_text=c.claim_text, source_atom_ids=[a.id for a in linked], rt_hash=rt.rt_hash, support_level=level, relevance_score=round(overlap, 4), verification_status=VerificationStatus.verified).with_hash())
    return verified, rejected
