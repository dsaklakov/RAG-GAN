from __future__ import annotations
from pydantic import BaseModel, ValidationError
from backend.app.models.schemas import AwarenessState, CandidateClaim, SourceAtom, UserRequest
from backend.app.services.audit import AuditTrail
from backend.app.services.llm_provider import LLMProvider

class CandidateGeneratorOutput(BaseModel):
    candidate_claims: list[dict]
    draft_fragments: list[str] = []
    missing_evidence_questions: list[str] = []

SCHEMA = {"type": "object", "required": ["candidate_claims"], "properties": {"candidate_claims": {"type": "array"}}}

def generate_candidates(req: UserRequest, rt: AwarenessState, atoms: list[SourceAtom], provider: LLMProvider, audit: AuditTrail) -> list[CandidateClaim]:
    prompt = "Generate candidate claims only. Raw model output is not renderable.\n"
    prompt += f"REQUEST: {req.raw_text}\nRT: {rt.model_dump_json()}\n"
    prompt += "\n".join(f"ATOM({a.id}): {a.text}" for a in atoms)
    raw = provider.generate_json(prompt, SCHEMA)
    audit.add(req.id, "candidate_generator_raw_json_non_renderable", raw)
    try:
        parsed = CandidateGeneratorOutput.model_validate(raw)
    except ValidationError as exc:
        audit.add(req.id, "candidate_schema_validation_failed", {"errors": exc.errors()})
        return []
    claims = []
    for item in parsed.candidate_claims:
        if not isinstance(item, dict) or not item.get("claim_text"):
            continue
        claims.append(CandidateClaim(request_id=req.id, claim_text=item["claim_text"], candidate_type=item.get("candidate_type", "factual"), reason=item.get("reason", ""), suggested_source_atom_ids=item.get("suggested_source_atom_ids", [])))
    audit.add(req.id, "candidate_claims_saved", {"claim_ids": [c.id for c in claims]})
    return claims
