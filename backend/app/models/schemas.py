from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
import hashlib, json, uuid


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def stable_hash(value: Any) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()
    return hashlib.sha256(data).hexdigest()


class Mode(str, Enum):
    general = "general"
    legal = "legal"
    finance = "finance"
    research = "research"
    factcheck = "factcheck"
    current_fact = "current_fact"
    personal_memory = "personal_memory"


class ArtifactType(str, Enum):
    PinnedAnswer = "PinnedAnswer"
    PinnedFactcheck = "PinnedFactcheck"
    PinnedTimeline = "PinnedTimeline"
    PinnedLegalDraft = "PinnedLegalDraft"
    PinnedInvestmentMemo = "PinnedInvestmentMemo"
    PinnedResearchSummary = "PinnedResearchSummary"
    PinnedActionCommand = "PinnedActionCommand"
    NoArtifact = "NoArtifact"


class SourceClass(str, Enum):
    uploaded_pdf = "uploaded_pdf"
    uploaded_doc = "uploaded_doc"
    uploaded_image = "uploaded_image"
    court_email = "court_email"
    court_filing = "court_filing"
    settlement_document = "settlement_document"
    poa = "poa"
    payment_record = "payment_record"
    financial_statement = "financial_statement"
    web_source = "web_source"
    clock_api = "clock_api"
    unknown = "unknown"


class AccessStatus(str, Enum):
    user_owned = "user_owned"
    uploaded_by_user = "uploaded_by_user"
    public = "public"
    confidential_third_party = "confidential_third_party"
    privileged = "privileged"
    restricted = "restricted"
    unknown = "unknown"


class CandidateStatus(str, Enum):
    candidate = "candidate"
    verified = "verified"
    rejected = "rejected"
    unsupported = "unsupported"
    contradicted = "contradicted"
    outside_scope = "outside_scope"


class SupportLevel(str, Enum):
    direct = "direct"
    indirect = "indirect"
    weak = "weak"
    none = "none"


class VerificationStatus(str, Enum):
    verified = "verified"
    partially_verified = "partially_verified"
    unsupported = "unsupported"
    contradicted = "contradicted"


class UserRequest(BaseModel):
    id: str = Field(default_factory=lambda: new_id("req"))
    raw_text: str
    created_at: str = Field(default_factory=now_iso)
    user_id: str = "local-user"
    mode: Mode
    attachments: list[str] = []
    requested_output_type: ArtifactType = ArtifactType.PinnedAnswer


class AwarenessState(BaseModel):
    id: str = Field(default_factory=lambda: new_id("rt"))
    request_id: str
    task_summary: str
    criterion: str
    allowed_source_classes: list[SourceClass]
    allowed_documents: list[str] = []
    forbidden_moves: list[str]
    required_pins: list[str]
    output_type: ArtifactType
    abstain_conditions: list[str]
    risk_level: str
    created_at: str = Field(default_factory=now_iso)
    rt_hash: str = ""

    def with_hash(self) -> "AwarenessState":
        payload = self.model_dump(exclude={"rt_hash"})
        self.rt_hash = stable_hash(payload)
        return self


class Document(BaseModel):
    id: str = Field(default_factory=lambda: new_id("doc"))
    user_id: str = "local-user"
    filename: str
    mime_type: str = "text/plain"
    source_class: SourceClass = SourceClass.uploaded_doc
    access_status: AccessStatus = AccessStatus.uploaded_by_user
    uploaded_at: str = Field(default_factory=now_iso)
    sha256: str
    text: str
    metadata: dict[str, Any] = {}


class SourceAtom(BaseModel):
    id: str = Field(default_factory=lambda: new_id("atom"))
    document_id: str
    chunk_id: str
    text: str
    page: int | None = None
    line_start: int | None = None
    line_end: int | None = None
    source_class: SourceClass
    source_hash: str
    created_at: str = Field(default_factory=now_iso)
    score: float = 0.0
    document_filename: str | None = None


class CandidateClaim(BaseModel):
    id: str = Field(default_factory=lambda: new_id("claim"))
    request_id: str
    claim_text: str
    generated_from: str = "candidate_generator"
    candidate_type: str = "factual"
    status: CandidateStatus = CandidateStatus.candidate
    reason: str = ""
    suggested_source_atom_ids: list[str] = []


class VerifiedClaimAtom(BaseModel):
    id: str = Field(default_factory=lambda: new_id("vclaim"))
    claim_text: str
    source_atom_ids: list[str]
    rt_hash: str
    support_level: SupportLevel
    relevance_score: float = 0.0
    verification_status: VerificationStatus
    claim_hash: str = ""

    def with_hash(self) -> "VerifiedClaimAtom":
        self.claim_hash = stable_hash({"claim_text": self.claim_text, "source_atom_ids": self.source_atom_ids, "rt_hash": self.rt_hash})
        return self


class ConfidenceLedger(BaseModel):
    id: str = Field(default_factory=lambda: new_id("ledger"))
    request_id: str
    rt_hash: str
    source_coverage: dict[str, Any]
    unsupported_claim_count: int
    verified_claim_count: int
    contradiction_count: int
    outside_scope_count: int
    missing_evidence: list[str]
    risk_flags: list[str]
    render_allowed: bool
    created_at: str = Field(default_factory=now_iso)


class PinnedOutputArtifact(BaseModel):
    id: str = Field(default_factory=lambda: new_id("artifact"))
    request_id: str
    artifact_type: ArtifactType
    rt_hash: str
    body: str
    included_claim_ids: list[str]
    rejected_claim_ids: list[str]
    source_atom_ids: list[str]
    confidence_ledger_id: str
    artifact_hash: str = ""
    render_allowed: bool
    created_at: str = Field(default_factory=now_iso)

    def with_hash(self) -> "PinnedOutputArtifact":
        self.artifact_hash = stable_hash({"body": self.body, "claim_ids": self.included_claim_ids, "rt_hash": self.rt_hash})
        return self


class AskRequest(BaseModel):
    query: str
    mode: Mode = Mode.personal_memory
    selected_document_ids: list[str] = []


class AskResponse(BaseModel):
    request_id: str
    rt: AwarenessState
    artifact: PinnedOutputArtifact
    confidence_ledger: ConfidenceLedger
    verified_claims: list[VerifiedClaimAtom]
    rejected_claims: list[CandidateClaim]
    source_atoms: list[SourceAtom]
    audit_trace: list[dict[str, Any]]
